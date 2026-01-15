from datetime import datetime, timezone
from statistics import median
from typing import Dict, Any, List, Tuple, Set

from ..db_connection import get_db
from ..utils.time import p90, diferenca_dias, diferenca_horas, data_iso_utc
from ..utils.common import (resolve_col, coerce_dt, overlap_seconds, normaliza_destino, classifica_destino_granular)

# ========== Utilidades locais ==========
def _stats(arr: List[float]) -> Tuple[float, float, float]:
    if not arr: return (0.0, 0.0, 0.0)
    return (round(sum(arr)/len(arr),2), round(median(arr),2), round(p90(arr),2))

def _ratio(num: float, den: float, ndigits: int = 4) -> float:
    return round((num/den) if den else 0.0, ndigits)

# ========== Coorte por presença no setor ==========
def build_kpi_cti_gestao(id_setor: str, inicio_inclusivo: datetime, fim_exclusivo: datetime) -> Dict[str, Any]:
    db = get_db()

    # Coleções
    COL_INT    = resolve_col(db, ["cti.internacoes", "internacoes"])
    COL_EST    = resolve_col(db, ["cti.estadas_setor", "estadas_setor"])
    COL_PD     = resolve_col(db, ["cti.paciente_dia_setor", "paciente_dia_setor"])
    COL_VENT   = resolve_col(db, ["cti.ventilacao", "ventilacao"])
    COL_AB_USO = resolve_col(db, ["cti.antibioticos_uso", "antibioticos_uso"])
    COL_AB_PER = resolve_col(db, ["cti.antibiotico_periodos", "antibiotico_periodos"])

    now_utc = datetime.now(timezone.utc)

    # ----------------------
    # Coorte por presença
    # ----------------------
    estadas = list(db[COL_EST].find({
        "id_setor": id_setor,
        "inicio": {"$lt": fim_exclusivo},
        "$or": [{"fim": {"$gte": inicio_inclusivo}}, {"fim": None}, {"fim": {"$exists": False}}],
    }, {"_id": 0, "id_internacao": 1, "inicio": 1, "fim": 1}))

    coorte_ids: Set[str] = set([e["id_internacao"] for e in estadas if e.get("id_internacao")])

    secs_no_setor: Dict[str, float] = {}
    ancora_map: Dict[str, datetime] = {}
    intervalos_setor_por_iid: Dict[str, List[Tuple[datetime, datetime]]] = {}

    for e in estadas:
        iid = e.get("id_internacao")
        if not iid: continue
        sec = overlap_seconds(e.get("inicio"), e.get("fim"), inicio_inclusivo, fim_exclusivo)
        if sec > 0:
            secs_no_setor[iid] = secs_no_setor.get(iid, 0.0) + sec
            ini_raw = coerce_dt(e.get("inicio"))
            fim_raw = coerce_dt(e.get("fim")) if e.get("fim") else now_utc
            if ini_raw:
                ini_e = max(ini_raw, inicio_inclusivo)
                fim_e = min(fim_raw, fim_exclusivo)
                if ini_e < fim_e:
                    intervalos_setor_por_iid.setdefault(iid, []).append((ini_e, fim_e))
                    if (iid not in ancora_map) or (ini_e < ancora_map[iid]):
                        ancora_map[iid] = ini_e

    los_periodo_d: List[float] = [s / 86400.0 for s in secs_no_setor.values()]
    los_media, los_mediana, los_p90 = _stats(los_periodo_d)
    pacientes_no_periodo = len(secs_no_setor)

    # ----------------------
    # Altas no período (mortalidade, readmissão, destino)
    # ----------------------
    saidas = list(db[COL_INT].aggregate([
        {"$match": {"alta_ts": {"$gte": inicio_inclusivo, "$lt": fim_exclusivo}}},
        {"$lookup": {
            "from": COL_EST,
            "let": {"internacao_id": "$id_internacao"},
            "pipeline": [
                {"$match": {"$expr": {"$and": [
                    {"$eq": ["$id_internacao", "$$internacao_id"]},
                    {"$eq": ["$id_setor", id_setor]}
                ]}}}
            ],
            "as": "passou_setor"
        }},
        {"$match": {"passou_setor": {"$ne": []}}},
        {"$project": {"_id": 0, "id_internacao": 1, "id_paciente": 1,
                      "admissao_ts": 1, "alta_ts": 1, "desfecho": 1, "destino_alta": 1}}
    ]))
    for s in saidas:
        s["admissao_ts"] = coerce_dt(s.get("admissao_ts"))
        s["alta_ts"] = coerce_dt(s.get("alta_ts"))

    quantidade_saidas = len(saidas)
    los_alta_list = [diferenca_dias(s["admissao_ts"], s["alta_ts"])
                     for s in saidas if s.get("admissao_ts") and s.get("alta_ts")]
    los_alta_media, los_alta_mediana, los_alta_p90 = _stats(los_alta_list)

    obitos = sum(1 for s in saidas if (s.get("desfecho") or "").lower() == "obito")
    mortalidade_taxa = _ratio(obitos, quantidade_saidas, 4)

    # Readmissão 48h
    readm_result = list(db[COL_INT].aggregate([
        {"$match": {"alta_ts": {"$gte": inicio_inclusivo, "$lt": fim_exclusivo}, "desfecho": "alta"}},
        {"$lookup": {
            "from": COL_EST,
            "let": {"internacao_id": "$id_internacao"},
            "pipeline": [
                {"$match": {"$expr": {"$and": [
                    {"$eq": ["$id_internacao", "$$internacao_id"]},
                    {"$eq": ["$id_setor", id_setor]}
                ]}}}
            ],
            "as": "passou_setor"
        }},
        {"$match": {"passou_setor": {"$ne": []}}},
        {"$lookup": {
            "from": COL_INT,
            "let": {"idpac": "$id_paciente", "alta": "$alta_ts"},
            "pipeline": [
                {"$match": {"$expr": {"$and": [
                    {"$eq": ["$id_paciente", "$$idpac"]},
                    {"$gt": ["$admissao_ts", "$$alta"]}
                ]}}}, {"$sort": {"admissao_ts": 1}}, {"$limit": 1}
            ],
            "as": "prox_int"
        }},
        {"$unwind": {"path": "$prox_int", "preserveNullAndEmptyArrays": True}},
        {"$lookup": {
            "from": COL_EST,
            "let": {"next_id": "$prox_int.id_internacao"},
            "pipeline": [
                {"$match": {"$expr": {"$and": [
                    {"$eq": ["$id_internacao", "$$next_id"]},
                    {"$regexMatch": {"input": "$id_setor", "regex": "^CTI", "options": "i"}}
                ]}}}
            ],
            "as": "prox_passou_cti"
        }},
        {"$addFields": {
            "horas": {"$cond": [
                {"$and": [{"$ne": ["$prox_int", None]}, {"$gt": [{"$size": "$prox_passou_cti"}, 0]}]},
                {"$divide": [{"$subtract": ["$prox_int.admissao_ts", "$alta_ts"]}, 1000*3600]},
                None
            ]}
        }},
        {"$group": {"_id": None,
            "altas_utilizadas": {"$sum": 1},
            "readmissoes": {"$sum": {"$cond": [
                {"$and": [{"$ne": ["$horas", None]}, {"$lte": ["$horas", 48]}]}, 1, 0
            ]}}
        }}
    ]))
    if readm_result:
        altas_utilizadas = int(readm_result[0].get("altas_utilizadas", 0) or 0)
        readmissoes = int(readm_result[0].get("readmissoes", 0) or 0)
    else:
        altas_utilizadas = readmissoes = 0
    readmissao_taxa = _ratio(readmissoes, altas_utilizadas, 4)

    # Destino 
    destino_counts: Dict[str, int] = {}
    for s in saidas:
        dest = normaliza_destino(s)
        destino_counts[dest] = destino_counts.get(dest, 0) + 1
    total_dest = sum(destino_counts.values()) or 1
    destino_alta = [{"destino": d, "quantidade": q, "percentual": _ratio(q, total_dest, 4)}
                    for d, q in destino_counts.items()]

    destino2_counts: Dict[str, int] = {}
    for s in saidas:
        cat = classifica_destino_granular(s)
        destino2_counts[cat] = destino2_counts.get(cat, 0) + 1
    total_dest2 = sum(destino2_counts.values()) or 1
    destino_alta_granular = [{"destino": d, "quantidade": q, "percentual": _ratio(q, total_dest2, 4)}
                              for d, q in destino2_counts.items()]
    destino_alta_granular.sort(key=lambda x: x["quantidade"], reverse=True)

    # ----------------------
    # Ventilação e reintubação 48h
    # ----------------------
    vent_tot_d: List[float] = []
    qtd_ventilados = 0
    qtd_intubados = 0
    reint = 0
    total_ext = 0
    tt_int_h: List[float] = []
    qtd_zero_h = 0

    def _ts_in_intervals(ts: datetime, intervals: List[Tuple[datetime, datetime]]) -> bool:
        return any(a <= ts < b for a, b in intervals)

    if coorte_ids:
        vents = list(db[COL_VENT].find(
            {"id_internacao": {"$in": list(coorte_ids)}},
            {"_id": 0, "id_internacao": 1, "intubacoes_ts": 1, "extubacoes_ts": 1, "periodos": 1}
        ))
        for v in vents:
            iid = v.get("id_internacao")
            intu = sorted([coerce_dt(x) for x in (v.get("intubacoes_ts") or []) if coerce_dt(x)])
            ext  = sorted([coerce_dt(x) for x in (v.get("extubacoes_ts") or []) if coerce_dt(x)])
            per  = v.get("periodos", []) or []

            intervalos = intervalos_setor_por_iid.get(iid, [])
            if intervalos:
                anchor = max(ancora_map.get(iid, inicio_inclusivo), inicio_inclusivo)
                ja_int = any(((coerce_dt(p.get("inicio")) or anchor) <= anchor <
                             (coerce_dt(p.get("fim")) if p.get("fim") else now_utc)) for p in per)
                if ja_int:
                    tt_int_h.append(0.0); qtd_intubados += 1; qtd_zero_h += 1
                else:
                    candidatos = []
                    for p in per:
                        ini_p = coerce_dt(p.get("inicio"))
                        fim_p = coerce_dt(p.get("fim")) if p.get("fim") else now_utc
                        if not ini_p or not fim_p: continue
                        if ini_p >= anchor and any(max(ini_p, a) < min(fim_p, b) for a, b in intervalos):
                            candidatos.append(ini_p)
                    if (not candidatos) and intu:
                        cand = [t for t in intu if t and t >= anchor and _ts_in_intervals(t, intervalos)]
                        candidatos = [min(cand)] if cand else []
                    if candidatos:
                        tt_int_h.append(diferenca_horas(anchor, min(candidatos))); qtd_intubados += 1

            total_secs = 0.0
            for p in per:
                ini_p = coerce_dt(p.get("inicio"))
                fim_p = coerce_dt(p.get("fim")) if p.get("fim") else now_utc
                if not ini_p: continue
                for a, b in intervalos:
                    total_secs += overlap_seconds(ini_p, fim_p, a, b)
            if total_secs > 0:
                qtd_ventilados += 1
                vent_tot_d.append(total_secs / 86400.0)

            total_ext += sum(1 for e in ext if e and _ts_in_intervals(e, intervalos))
            for e in ext:
                if not e or not _ts_in_intervals(e, intervalos): continue
                cand = [i for i in intu if i and i > e and _ts_in_intervals(i, intervalos)]
                prox = min(cand) if cand else None
                if prox and diferenca_horas(e, prox) <= 48.0:
                    reint += 1

    mean_h, med_h, p90_h = _stats(tt_int_h)
    mean_v, med_v, p90_v = _stats(vent_tot_d)
    reint_taxa = _ratio(reint, total_ext, 4)

    # ----------------------
    # Paciente-dia & dispositivos 
    # ----------------------
    pd_result = list(db[COL_PD].aggregate([
        {"$match": {"id_setor": id_setor, "data": {"$gte": inicio_inclusivo, "$lt": fim_exclusivo}}},
        {"$group": {
            "_id": None,
            "patient_days": {"$sum": 1},
            "cvc_days": {"$sum": {"$cond": [{"$eq": ["$cvc", True]}, 1, 0]}},
            "foley_days": {"$sum": {"$cond": [{"$eq": ["$foley", True]}, 1, 0]}},
            "art_days": {"$sum": {"$cond": [{"$eq": ["$art_line", True]}, 1, 0]}},
            "sne_days": {"$sum": {"$cond": [{"$eq": ["$sne", True]}, 1, 0]}},
            "sng_days": {"$sum": {"$cond": [{"$eq": ["$sng", True]}, 1, 0]}},
            "dreno_days": {"$sum": {"$cond": [{"$eq": ["$dreno_torax", True]}, 1, 0]}},
            "penrose_days": {"$sum": {"$cond": [{"$eq": ["$penrose", True]}, 1, 0]}},

            "all_ids": {"$addToSet": "$id_internacao"},
            "vent_ids_raw": {"$addToSet": {"$cond": [{"$eq": ["$ventilado", True]}, "$id_internacao", None]}},
            "cvc_ids_raw": {"$addToSet": {"$cond": [{"$eq": ["$cvc", True]}, "$id_internacao", None]}},
            "foley_ids_raw": {"$addToSet": {"$cond": [{"$eq": ["$foley", True]}, "$id_internacao", None]}},
            "art_ids_raw": {"$addToSet": {"$cond": [{"$eq": ["$art_line", True]}, "$id_internacao", None]}}
        }},
        {"$project": {
            "_id": 0,
            "patient_days": 1, "cvc_days": 1, "foley_days": 1, "art_days": 1,
            "all_ids": 1, "sne_days": 1, "sng_days": 1, "dreno_days": 1, "penrose_days": 1,
            "vent_ids": {"$setDifference": ["$vent_ids_raw", [None]]},
            "cvc_ids": {"$setDifference": ["$cvc_ids_raw", [None]]},
            "foley_ids": {"$setDifference": ["$foley_ids_raw", [None]]},
            "art_ids": {"$setDifference": ["$art_ids_raw", [None]]}
        }}
    ]))
    if pd_result:
        pd = pd_result[0]
        patient_days = int(pd.get("patient_days", 0) or 0)
        cvc_days     = int(pd.get("cvc_days", 0) or 0)
        foley_days   = int(pd.get("foley_days", 0) or 0)
        art_days     = int(pd.get("art_days", 0) or 0)
        sne_days     = int(pd.get("sne_days", 0) or 0)
        sng_days     = int(pd.get("sng_days", 0) or 0)
        dreno_days   = int(pd.get("dreno_days", 0) or 0)
        penrose_days = int(pd.get("penrose_days", 0) or 0)

        total_pac_list = pd.get("all_ids", []) or []
        vent_ids = pd.get("vent_ids", []) or []
        cvc_ids  = pd.get("cvc_ids", []) or []
        foley_ids= pd.get("foley_ids", []) or []
        art_ids  = pd.get("art_ids", []) or []

        total_pac = len(total_pac_list)
        prop_vent = _ratio(len(vent_ids), total_pac, 4)
        pc_cvc    = _ratio(len(cvc_ids),  total_pac, 4)
        pc_foley  = _ratio(len(foley_ids),total_pac, 4)
        pc_art    = _ratio(len(art_ids),  total_pac, 4)
    else:
        patient_days = cvc_days = foley_days = art_days = sne_days = sng_days = dreno_days = penrose_days = 0
        total_pac_list = vent_ids = cvc_ids = foley_ids = art_ids = []
        total_pac = 0
        prop_vent = pc_cvc = pc_foley = pc_art = 0.0

    # ----------------------
    # Antibióticos (DOT no período, apenas coorte)
    # ----------------------
    dot_por_antibiotico: List[Dict[str, Any]] = []
    ranking: List[Dict[str, Any]] = []

    if coorte_ids:
        ab_usos = list(db[COL_AB_USO].find(
            {"id_internacao": {"$in": list(coorte_ids)}},
            {"_id": 1, "id_internacao": 1, "antibiotico": 1}
        ))
        by_ab_id = {str(x["_id"]): x for x in ab_usos}
        ab_ids = list(by_ab_id.keys())

        if ab_ids:
            per_cur = db[COL_AB_PER].find(
                {"id_ab_uso": {"$in": [by_ab_id[k]["_id"] for k in ab_ids]}},
                {"_id": 0, "id_ab_uso": 1, "inicio": 1, "fim": 1}
            )
            dot_map: Dict[str, float] = {}
            exp_map: Dict[str, Set[str]] = {}

            for p in per_cur:
                ab_id = str(p["id_ab_uso"])
                base = by_ab_id.get(ab_id)
                if not base: continue
                ab_name = base.get("antibiotico") or "desconhecido"
                iid = base.get("id_internacao")
                secs = overlap_seconds(p.get("inicio"), p.get("fim"), inicio_inclusivo, fim_exclusivo)
                if secs <= 0: continue
                dias = secs / 86400.0
                dot_map[ab_name] = dot_map.get(ab_name, 0.0) + dias
                if ab_name not in exp_map: exp_map[ab_name] = set()
                if iid: exp_map[ab_name].add(iid)

            items = [{"antibiotico": k, "dot_total_d": round(v, 2),
                      "pacientes_expostos": len(exp_map.get(k, set()))}
                     for k, v in dot_map.items()]
            items.sort(key=lambda x: x["dot_total_d"], reverse=True)
            ranking = items
            dot_por_antibiotico = [{"antibiotico": x["antibiotico"],
                                    "dot_total_d": x["dot_total_d"]} for x in items]

    # ----------------------
    # Documento final
    # ----------------------
    return {
        "periodo": {"inicio": data_iso_utc(inicio_inclusivo), "fim": data_iso_utc(fim_exclusivo)},
        "id_setor": id_setor,
        "contagem_internacoes": pacientes_no_periodo,  # compat com response_model atual

        "coorte": {"criterio": "presenca_no_setor", "pacientes_no_periodo": pacientes_no_periodo},

        "geral": {
            "los_periodo_setor": {"media_d": los_media, "mediana_d": los_mediana, "p90_d": los_p90,
                                  "pacientes_no_periodo": pacientes_no_periodo},
            "los_por_alta_no_periodo": {"media_d": los_alta_media, "mediana_d": los_alta_mediana,
                                        "p90_d": los_alta_p90, "quantidade_saidas": quantidade_saidas},
            "mortalidade": {"obitos": obitos, "saidas": quantidade_saidas, "taxa": mortalidade_taxa},
            "readmissao_48h": {"readmissoes": readmissoes, "altas": altas_utilizadas, "taxa": readmissao_taxa},
            "reintubacao_48h": {"reintubacoes": reint, "extubacoes": total_ext, "taxa": reint_taxa},
            "destino_alta": destino_alta,
            "destino_alta_granular": destino_alta_granular,
        },

        "antibioticos": {"ranking": ranking, "dot_por_antibiotico": dot_por_antibiotico},

        "dispositivos": {
            "tempo_ate_intubacao_h": {"media_h": mean_h, "mediana_h": med_h, "p90_h": p90_h,
                                      "quantidade_intubados": qtd_intubados, "quantidade_zero_h": qtd_zero_h},
            "tempo_ventilacao_no_periodo": {"media_d": mean_v, "mediana_d": med_v, "p90_d": p90_v,
                                            "quantidade_ventilados": qtd_ventilados},
            "proporcao_pacientes_ventilados": {
                "pacientes_ventilados": len(vent_ids) if pd_result else 0,
                "total_pacientes": len(total_pac_list) if pd_result else 0,
                "percentual": prop_vent if pd_result else 0.0
            },
            "utilizacao_cvc": {"cvc_days": cvc_days, "patient_days": patient_days,
                               "percentual": _ratio(cvc_days, patient_days, 4)},
            "pacientes_com_cvc": {"pacientes": len(cvc_ids) if pd_result else 0,
                                  "total_pacientes": len(total_pac_list) if pd_result else 0,
                                  "percentual": _ratio(len(cvc_ids) if pd_result else 0,
                                                       len(total_pac_list) if pd_result else 0, 4)},
            "utilizacao_foley": {"foley_days": foley_days, "patient_days": patient_days,
                                 "percentual": _ratio(foley_days, patient_days, 4)},
            "pacientes_com_foley": {"pacientes": len(foley_ids) if pd_result else 0,
                                    "total_pacientes": len(total_pac_list) if pd_result else 0,
                                    "percentual": _ratio(len(foley_ids) if pd_result else 0,
                                                         len(total_pac_list) if pd_result else 0, 4)},
            "utilizacao_art_line": {"art_line_days": art_days, "patient_days": patient_days,
                                    "percentual": _ratio(art_days, patient_days, 4)},
            "pacientes_com_art_line": {"pacientes": len(art_ids) if pd_result else 0,
                                       "total_pacientes": len(total_pac_list) if pd_result else 0,
                                       "percentual": _ratio(len(art_ids) if pd_result else 0,
                                                            len(total_pac_list) if pd_result else 0, 4)},
            "utilizacao_sne": {
                "sne_days": sne_days,
                "patient_days": patient_days,
                "percentual": _ratio(sne_days, patient_days, 4),
            },
            "utilizacao_sng": {
                "sng_days": sng_days,
                "patient_days": patient_days,
                "percentual": _ratio(sng_days, patient_days, 4),
            },
            "utilizacao_dreno": {
                "dreno_days": dreno_days,
                "patient_days": patient_days,
                "percentual": _ratio(dreno_days, patient_days, 4),
            },
            "utilizacao_penrose": {
                "penrose_days": penrose_days,
                "patient_days": patient_days,
                "percentual": _ratio(penrose_days, patient_days, 4),
            },
        }
    }
