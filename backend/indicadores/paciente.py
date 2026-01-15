from __future__ import annotations
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, DefaultDict, Optional, Tuple
from collections import defaultdict
from itertools import combinations
import re

from ..db_connection import get_db
from ..utils.time import diferenca_dias, diferenca_horas, data_iso_utc
from ..utils.common import resolve_col, coerce_dt  


# ==================================================
# Helpers específicos deste módulo (mínimos/locais)
# ==================================================
def _canonicalize_device(s: Optional[str]) -> str:
    if not s:
        return "NAO_ESPECIFICADO"
    t = (s or "").strip().lower()
    t = re.sub(r"\s+", " ", t)

    MAP = {
        # CVC
        "cvc": "CVC",
        "cateter venoso central": "CVC",
        "catéter venoso central": "CVC",

        # Foley (SVD)
        "foley": "FOLEY",
        "svd": "FOLEY",
        "sonda vesical de demora": "FOLEY",
        "sonda vesical": "FOLEY",

        # Linha arterial
        "art": "ART_LINE",
        "art_line": "ART_LINE",
        "art.": "ART_LINE",
        "arterial": "ART_LINE",
        "arterial line": "ART_LINE",
        "linha arterial": "ART_LINE",

        # Nutrição / drenagem
        "sonda nasoenteral": "SNE",
        "sonda nasoenterica": "SNE",
        "sne": "SNE",
        "sonda nasogastrica": "SNG",
        "sonda nasogástrica": "SNG",
        "sng": "SNG",

        "dreno torax": "DRENO_TORAX",
        "dreno tórax": "DRENO_TORAX",
        "dreno torácico": "DRENO_TORAX",

        "penrose": "PENROSE",
        "pensore": "PENROSE",
    }
    return MAP.get(t, t.upper())


def _escolhe_regra_catalogo(cat: Dict[str, Any], sexo: Optional[str]) -> Tuple[Optional[float], Optional[float], Optional[str]]:
    ref_rules: List[Dict[str, Any]] = cat.get("ref_rules") or []
    ref_text: Optional[str] = cat.get("ref_text")
    if sexo:
        for r in ref_rules:
            cond = (r.get("cond") or {})
            if cond.get("sexo") == sexo:
                return r.get("min"), r.get("max"), ref_text
    for r in ref_rules:
        cond = (r.get("cond") or {})
        if "sexo" not in cond:
            return r.get("min"), r.get("max"), ref_text
    return None, None, ref_text


def _flag_from_numeric(valor: Any, ref_min: Optional[float], ref_max: Optional[float]) -> str:
    if valor is None:
        return ""
    try:
        v = float(valor)
    except Exception:
        return ""
    if ref_min is not None and v < ref_min:
        return "↓"
    if ref_max is not None and v > ref_max:
        return "↑"
    return ""


def _trend(prev: Any, cur: Any) -> Tuple[str, Optional[float]]:  # ↑/↓/→ e delta
    try:
        p = None if prev is None else float(prev)
        c = None if cur is None else float(cur)
    except Exception:
        return "→", None
    if p is None or c is None:
        return "→", None
    if c > p:
        return "↑", c - p
    if c < p:
        return "↓", c - p
    return "→", 0.0


# ============================
# Função principal (paciente)
# ============================
def build_kpi_paciente(id_internacao: str, id_setor: str | None = None) -> Dict[str, Any]:
    db = get_db()
    now_utc = datetime.now(timezone.utc)

    # -------- Internação básica  --------
    COL_INT = resolve_col(db, ["cti.internacoes", "internacoes"])
    it = db[COL_INT].find_one({"id_internacao": id_internacao})
    if not it:
        return {"error": "internação não encontrada"}

    adm_ts = coerce_dt(it.get("admissao_ts"))
    alta_ts = coerce_dt(it.get("alta_ts"))

    if alta_ts:
        tempo_total_internacao_d = diferenca_dias(adm_ts, alta_ts)
        status = it.get("desfecho", "alta")
    else:
        tempo_total_internacao_d = diferenca_dias(adm_ts, now_utc)
        status = "internado"

    # Sexo e nome do paciente (usados em várias partes)
    COL_PAC = resolve_col(db, ["cti.pacientes", "pacientes"])
    sexo: Optional[str] = None
    nome_paciente: Optional[str] = None
    data_nasc_fmt: str = "" 
    try:
        pac = db[COL_PAC].find_one({"id_paciente": it["id_paciente"]})
        if pac:
            nome_paciente = pac.get("nome")
            dt_nasc = pac.get("data_nascimento")
            if dt_nasc:
                try:
                    if isinstance(dt_nasc, datetime):
                        data_nasc_fmt = dt_nasc.strftime("%d/%m/%Y")
                    else:
                        data_nasc_fmt = datetime.fromisoformat(str(dt_nasc).replace("Z", "+00:00")).strftime("%d/%m/%Y")
                except Exception:
                    data_nasc_fmt = str(dt_nasc)
            s = (pac.get("sexo") or "").upper()
            if s in ("M", "F"):
                sexo = s
    except Exception:
        pass

    # ----------------------
    # Ventilação e reintubação 48h
    # ----------------------
    COL_VENT = resolve_col(db, ["cti.ventilacao", "ventilacao"])
    vent = db[COL_VENT].find_one({"id_internacao": id_internacao}) or {}
    periodos_raw: List[Dict[str, Any]] = vent.get("periodos", []) or []

    total_secs = 0.0
    intubado_agora = False
    tempo_episodio_atual_d: Optional[float] = None
    episodios: List[Dict[str, Any]] = []
    periodos_serializados: List[Dict[str, Any]] = []

    for p in periodos_raw:
        ini = coerce_dt(p.get("inicio"))
        fim = coerce_dt(p.get("fim"))
        end_ts = fim or now_utc
        if not ini:
            continue

        dur_d = max(0.0, (end_ts - ini).total_seconds() / 86400.0)
        total_secs += (end_ts - ini).total_seconds()

        episodios.append({
            "inicio": data_iso_utc(ini),
            "fim": data_iso_utc(fim) if fim else None,
            "dias": round(dur_d, 2),
        })

        periodos_serializados.append({
            "tipo": "ventilacao",
            "inicio": data_iso_utc(ini),
            "fim": data_iso_utc(fim) if fim else None,
            "fonte_fim": p.get("fonte_fim", "")
        })

        if fim is None:
            intubado_agora = True
            tempo_episodio_atual_d = round(dur_d, 2)

    tempo_total_vent_d = total_secs / 86400.0 if episodios else 0.0

    # Pontos de evento
    intubacoes = sorted([coerce_dt(t) for t in vent.get("intubacoes_ts", []) if t])
    extubacoes = sorted([coerce_dt(t) for t in vent.get("extubacoes_ts", []) if t])
    t_first_int_h = diferenca_horas(adm_ts, intubacoes[0]) if intubacoes else None

    # Reintubações (48h após uma extubação)
    reintubacoes: List[Dict[str, Any]] = []
    reint_flag = False
    for e in extubacoes:
        prox = next((i for i in intubacoes if i and i > e), None)
        if prox:
            horas = diferenca_horas(e, prox)
            dentro = horas is not None and horas <= 48.0
            reintubacoes.append({
                "extubacao_ts": data_iso_utc(e),
                "reintubacao_ts": data_iso_utc(prox),
                "horas_ate_reintubacao": round(horas, 2) if horas is not None else None,
                "dentro_48h": bool(dentro),
            })
            if dentro:
                reint_flag = True

    # Estatísticas de episódios
    if episodios:
        _durs = [ep["dias"] for ep in episodios]
        epi_stats = {
            "duracao_media_d": round(sum(_durs) / len(_durs), 2),
            "duracao_max_d": round(max(_durs), 2),
            "duracao_min_d": round(min(_durs), 2),
        }
    else:
        epi_stats = {"duracao_media_d": 0.0, "duracao_max_d": 0.0, "duracao_min_d": 0.0}

    # Somas por janelas (7/14/28) e VFD-28
    def _sum_overlap_days(periods: List[Dict[str, Any]], start: datetime, end: datetime) -> float:
        acc = 0.0
        for p in periods:
            ini = coerce_dt(p.get("inicio"))
            fim = coerce_dt(p.get("fim")) or now_utc
            if not ini:
                continue
            a = max(start, ini)
            b = min(end, fim)
            if b > a:
                acc += (b - a).total_seconds() / 86400.0
        return round(acc, 2)

    win_end = now_utc
    dias_vent_7d  = _sum_overlap_days(periodos_raw, now_utc - timedelta(days=7),  win_end)
    dias_vent_14d = _sum_overlap_days(periodos_raw, now_utc - timedelta(days=14), win_end)
    dias_vent_28d = _sum_overlap_days(periodos_raw, now_utc - timedelta(days=28), win_end)
    vfd_28 = max(0.0, round(28.0 - dias_vent_28d, 2))

    # -------- Dispositivos (coleção resolvida) --------
    COL_DISP = resolve_col(db, ["cti.dispositivo_uso", "dispositivo_uso"])
    disp_docs = list(db[COL_DISP].find(
        {"id_internacao": id_internacao},
        {"_id": 0, "tipo": 1, "inicio": 1, "fim": 1}
    ))

    por_tipo_map: DefaultDict[str, Dict[str, Any]] = defaultdict(lambda: {
        "tipo": None,
        "em_uso_agora": False,
        "dias_total": 0.0,
        "dias_encerrados": 0.0,
        "dias_em_uso_agora": 0.0,
        "episodios": []
    })

    def _dias(a: Optional[datetime], b: Optional[datetime]) -> float:
        if not a or not b:
            return 0.0
        return max(0.0, (b - a).total_seconds() / 86400.0)

    for d in disp_docs:
        tipo_norm = _canonicalize_device(d.get("tipo"))
        ini = coerce_dt(d.get("inicio"))
        fim = coerce_dt(d.get("fim"))
        if not ini:
            continue

        fim_plot = fim or now_utc
        dias = _dias(ini, fim_plot)

        bucket = por_tipo_map[tipo_norm]
        bucket["tipo"] = tipo_norm
        bucket["episodios"].append({
            "inicio": data_iso_utc(ini),
            "fim": data_iso_utc(fim) if fim else None,
            "dias": round(dias, 2)
        })
        bucket["dias_total"] += dias
        if fim:
            bucket["dias_encerrados"] += dias
        else:
            bucket["dias_em_uso_agora"] += dias
            bucket["em_uso_agora"] = True

    # Retrocompatível: separa nos quatro buckets clássicos
    disp = {"cvc": [], "foley": [], "art_line": [], "outros": []}
    for tipo, info in por_tipo_map.items():
        target = "outros"
        if tipo == "CVC":
            target = "cvc"
        elif tipo == "FOLEY":
            target = "foley"
        elif tipo == "ART_LINE":
            target = "art_line"

        for ep in info["episodios"]:
            disp[target].append({
                "inicio": ep["inicio"],
                "fim": ep["fim"],
                "fonte_fim": "",
                "tipo_raw": tipo
            })

    em_uso_dias_total = sum(x["dias_em_uso_agora"] for x in por_tipo_map.values())
    encerrados_dias_total = sum(x["dias_encerrados"] for x in por_tipo_map.values())

    dispositivos_kpi = {
        "pizza": {
            "em_uso_dias": round(em_uso_dias_total, 2),
            "encerrados_dias": round(encerrados_dias_total, 2)
        },
        "por_tipo": [
            {
                "tipo": k,
                "em_uso_agora": v["em_uso_agora"],
                "dias_total": round(v["dias_total"], 2),
                "dias_encerrados": round(v["dias_encerrados"], 2),
                "dias_em_uso_agora": round(v["dias_em_uso_agora"], 2),
                "episodios": v["episodios"]
            }
            for k, v in sorted(por_tipo_map.items(), key=lambda kv: -kv[1]["dias_total"])
        ]
    }

    # -------- Antibióticos --------
    COL_AB_USO = resolve_col(db, ["cti.antibioticos_uso", "antibioticos_uso"])
    COL_AB_PER = resolve_col(db, ["cti.antibiotico_periodos", "antibiotico_periodos"])

    ab_docs = list(db[COL_AB_USO].find(
        {"id_internacao": id_internacao},
        {"_id": 1, "antibiotico": 1, "dot_dias": 1}
    ))
    ab_ids = [x["_id"] for x in ab_docs]

    per_cur = list(db[COL_AB_PER].find(
        {"id_ab_uso": {"$in": [x["_id"] for x in ab_docs]}},
        {"_id": 0, "id_ab_uso": 1, "inicio": 1, "fim": 1}
    ))

    per_map = {}
    for p in per_cur:
        ab_id = str(p["id_ab_uso"])
        per_map.setdefault(ab_id, []).append({
            "inicio": data_iso_utc(coerce_dt(p.get("inicio"))) if p.get("inicio") else None,
            "fim": data_iso_utc(coerce_dt(p.get("fim"))) if p.get("fim") else None
        })

    # períodos brutos por uso de ATB
    per_map_raw: Dict[str, List[Dict[str, datetime]]] = {}
    if ab_ids:
        for p in db[COL_AB_PER].find({"id_ab_uso": {"$in": ab_ids}}):
            ini = coerce_dt(p.get("inicio"))
            fim = coerce_dt(p.get("fim")) or now_utc
            if ini:
                per_map_raw.setdefault(str(p["id_ab_uso"]), []).append({"inicio": ini, "fim": fim})

    for k in per_map_raw:
        per_map_raw[k].sort(key=lambda x: x["inicio"])

    dot_por_ab = []
    linhas = []

    for d in ab_docs:
        nome = d.get("antibiotico", "desconhecido")
        ab_id = str(d["_id"])
        periodos_raw_ab = per_map_raw.get(ab_id, [])
        dot_calc = 0.0
        for p in periodos_raw_ab:
            ini = p.get("inicio")
            fim = p.get("fim") or now_utc
            if ini:
                dot_calc += (fim - ini).total_seconds() / 86400.0
        dot_dias = round(d.get("dot_dias", dot_calc), 2)
        dot_por_ab.append({"antibiotico": nome, "dot_dias": dot_dias})

        periods = []
        for p in periodos_raw_ab:
            ini = p["inicio"]
            fim = p.get("fim")
            periods.append({
                "inicio": ini.date().isoformat() if ini else None,
                "fim": fim.date().isoformat() if fim else None
            })
        linhas.append({"antibiotico": nome, "periodos": periods})

    AB_CLASS = {
        "meropenem": "carbapenem",
        "ceftriaxona": "cefalosporina_3G",
        "vancomicina": "glicopeptideo",
        "clindamicina": "lincosamida",
        "azitromicina": "macrolideo",
        "amikacina": "aminoglicosideo",
        "cefepime": "cefalosporina_4G",
        "colistina": "polimixina",
        "piperacilina-tazobactam": "penicilina+inibidor",
    }

    def _daterange_inclusive(d0: datetime, d1: datetime):
        cur = d0.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        end = d1.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        while cur.date() <= end.date():
            yield cur.date()
            cur += timedelta(days=1)

    days_map: Dict[datetime.date, set] = defaultdict(set)
    days_by_ab: Dict[str, set] = defaultdict(set)

    first_ab_ts: Optional[datetime] = None
    last_ab_ts: Optional[datetime] = None

    for d in ab_docs:
        ab = (d["antibiotico"] or "").lower()
        for p in per_map_raw.get(str(d["_id"]), []):
            ini = p.get("inicio")
            fim = p.get("fim") or now_utc
            if not ini:
                continue
            if first_ab_ts is None or ini < first_ab_ts:
                first_ab_ts = ini
            if last_ab_ts is None or fim > last_ab_ts:
                last_ab_ts = fim
            for day in _daterange_inclusive(ini, fim):
                days_map[day].add(ab)
                days_by_ab[ab].add(day)

    dot_total = sum(len(s) for s in days_by_ab.values())
    lot_dias = len(days_map)
    dias_combo = sum(1 for s in days_map.values() if len(s) >= 2)
    max_concom = max((len(s) for s in days_map.values()), default=0)

    tempo_ate_primeiro_ab_h = diferenca_horas(adm_ts, first_ab_ts) if first_ab_ts else None
    dias_desde_ultimo_ab = diferenca_dias(last_ab_ts, now_utc) if last_ab_ts else None

    pair_count: Dict[Tuple[str, str], int] = defaultdict(int)
    for s in days_map.values():
        if len(s) >= 2:
            for a, b in combinations(sorted(s), 2):
                pair_count[(a, b)] += 1
    top_combos = [
        {"par": [a, b], "dias": c}
        for (a, b), c in sorted(pair_count.items(), key=lambda x: x[1], reverse=True)[:5]
    ]

    dot_por_classe: Dict[str, int] = defaultdict(int)
    for ab, dias in days_by_ab.items():
        classe = AB_CLASS.get(ab.lower(), "outros")
        dot_por_classe[classe] += len(dias)
    por_classe = [{"classe": k, "dot_dias": v} for k, v in sorted(dot_por_classe.items(), key=lambda x: -x[1])]

    start30 = (now_utc - timedelta(days=29)).date()
    cal_30d = []
    for i in range(30):
        d0 = start30 + timedelta(days=i)
        cal_30d.append({
            "data": d0.isoformat(),
            "antibioticos": sorted(list(days_map.get(d0, set())))
        })

    antibioticos_kpi = {
        "resumo": {
            "dot_total_dias": int(sum(len(s) for s in days_by_ab.values())),
            "lot_dias": int(len(days_map)),
            "dias_com_2oumais": int(sum(1 for s in days_map.values() if len(s) >= 2)),
            "max_concomitantes": int(max((len(s) for s in days_map.values()), default=0)),
            "first_ab_ts": data_iso_utc(first_ab_ts) if first_ab_ts else None,
            "last_ab_ts": data_iso_utc(last_ab_ts) if last_ab_ts else None,
            "tempo_ate_primeiro_ab_h": round(tempo_ate_primeiro_ab_h, 2) if tempo_ate_primeiro_ab_h else None,
            "dias_desde_ultimo_ab": int(dias_desde_ultimo_ab) if dias_desde_ultimo_ab else None,
        },
        "por_antibiotico_dot": [
            {"antibiotico": ab, "dot_dias": int(len(dias))}
            for ab, dias in sorted(days_by_ab.items(), key=lambda x: -len(x[1]))
        ],
        "por_classe": por_classe,
        "concomitancia": {
            "dias_combo": int(dias_combo),
            "max_concomitantes": int(max_concom),
            "top_combinacoes": top_combos
        },
        "calendario_30d": cal_30d
    }

    # -------- Labs --------
    COL_LABS = resolve_col(db, ["cti.lab_results", "lab_results", "labs"])
    COL_CAT  = resolve_col(db, ["cti.lab_exam_catalog", "lab_exam_catalog"])

    code_to_series_key: Dict[str, str] = {}
    ultimos: Dict[str, Any] = {}

    pipeline_ultimos = [
        {"$match": {"id_internacao": id_internacao}},
        {"$sort": {"exam_code": 1, "ts": -1}},
        {"$group": {
            "_id": "$exam_code",
            "docs": {"$push": {"ts": "$ts", "valor": "$valor", "unit_override": "$unit_override",
                               "ref_min": "$ref_min", "ref_max": "$ref_max", "ref_txt": "$ref_txt"}}
        }},
        {"$project": {
            "_id": 0,
            "exam_code": "$_id",
            "ultimo": {"$arrayElemAt": ["$docs", 0]},
            "penultimo": {"$arrayElemAt": ["$docs", 1]}
        }},
        {"$lookup": {
            "from": COL_CAT,
            "localField": "exam_code",
            "foreignField": "_id",
            "as": "cat"
        }},
        {"$unwind": {"path": "$cat", "preserveNullAndEmptyArrays": True}},
        {"$addFields": {
            "unidade": {"$ifNull": ["$ultimo.unit_override", "$cat.default_unit"]},
            "name": "$cat.name",
            "tipo": "$cat.tipo",
            "ref_rules": "$cat.ref_rules",
            "ref_text": "$cat.ref_text"
        }}
    ]
    ultimos_docs = list(db[COL_LABS].aggregate(pipeline_ultimos))

    for doc in ultimos_docs:
        code = (doc.get("exam_code") or "").lower()
        nome_cat = (doc.get("name") or "").strip()
        series_key = (nome_cat or code).strip().lower()
        code_to_series_key[code] = series_key
        cat = doc.get("cat") or {}

        u = doc.get("ultimo") or {}
        u_ts = coerce_dt(u.get("ts"))
        u_val = u.get("valor")
        u_unit = doc.get("unidade") or ""

        ref_min = u.get("ref_min")
        ref_max = u.get("ref_max")
        ref_txt = u.get("ref_txt")
        if ref_min is None and ref_max is None and (ref_txt is None or ref_txt == ""):
            ref_min, ref_max, ref_txt = _escolhe_regra_catalogo(cat, sexo)

        flag = _flag_from_numeric(u_val, ref_min, ref_max)

        p = doc.get("penultimo") or {}
        p_ts = coerce_dt(p.get("ts"))
        p_val = p.get("valor")
        seta, delta = _trend(p_val, u_val)

        ultimos[series_key] = {
            "valor": u_val,
            "unidade": u_unit,
            "flag": flag,
            "data": data_iso_utc(u_ts) if u_ts else None,
            "ref": {"min": ref_min, "max": ref_max, "texto": ref_txt},
            "comparacao": {
                "penultimo_valor": p_val,
                "penultimo_data": data_iso_utc(p_ts) if p_ts else None,
                "trend": seta,
                "delta": delta
            }
        }

    # Séries temporais (ordenado)
    pipeline_series = [
        {"$match": {"id_internacao": id_internacao}},
        {"$addFields": {"ts_date": {"$toDate": "$ts"}}},
        {"$sort": {"exam_code": 1, "ts_date": 1}},
        {"$lookup": {
            "from": COL_CAT,
            "localField": "exam_code",
            "foreignField": "_id",
            "as": "cat"
        }},
        {"$unwind": {"path": "$cat", "preserveNullAndEmptyArrays": True}},
        {"$project": {
            "_id": 0,
            "exam_code": 1,
            "nome": {"$ifNull": ["$cat.name", "$exam_code"]},
            "tipo": "$cat.tipo",
            "ts": "$ts_date",
            "valor": 1,
            "unidade": {"$ifNull": ["$unit_override", "$cat.default_unit"]},
            "ref_min": "$ref_min",
            "ref_max": "$ref_max",
            "ref_txt": "$ref_txt",
            "ref_rules": "$cat.ref_rules"
        }}
    ]
    docs = list(db[COL_LABS].aggregate(pipeline_series))

    series_all: DefaultDict[str, List[Dict[str, Any]]] = defaultdict(list)
    meta_exames: Dict[str, Dict[str, Any]] = {}

    for d in docs:
        code = (d.get("exam_code") or "").lower()
        nome = (d.get("nome") or code).strip()
        key = nome.lower()

        series_all[key].append({
            "ts": data_iso_utc(coerce_dt(d.get("ts"))),
            "valor": d.get("valor"),
            "unidade": d.get("unidade"),
            "ref_min": d.get("ref_min"),
            "ref_max": d.get("ref_max"),
            "ref_txt": d.get("ref_txt"),
            "exam_code": code,
            "nome": nome,
        })

        if key not in meta_exames:
            meta_exames[key] = {"key": key, "nome": nome, "unidade": d.get("unidade")}

    series_all_ultimos7 = {k: (v[-7:] if len(v) > 7 else v) for k, v in series_all.items()}

    if "glicemia" not in series_all and "glicose (jejum)" in series_all:
        series_all["glicemia"] = series_all["glicose (jejum)"]
        series_all_ultimos7["glicemia"] = series_all_ultimos7.get("glicose (jejum)", [])

    exames = [
        {
            "key": k,
            "nome": meta_exames[k]["nome"],
            "unidade": meta_exames[k]["unidade"],
            "n": len(series_all_ultimos7.get(k, []))
        }
        for k in sorted(meta_exames.keys(), key=lambda x: meta_exames[x]["nome"].lower())
    ]
    series7 = {k: (v[-7:] if len(v) > 7 else v) for k, v in series_all.items()}

    # Exames do dia (UTC)
    today_start = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    pipeline_dodia = [
        {"$match": {"id_internacao": id_internacao}},
        {"$addFields": {"ts_date": {"$toDate": "$ts"}}},
        {"$match": {"ts_date": {"$gte": today_start, "$lt": today_end}}},
        {"$lookup": {
            "from": COL_CAT,
            "localField": "exam_code",
            "foreignField": "_id",
            "as": "cat"
        }},
        {"$unwind": {"path": "$cat", "preserveNullAndEmptyArrays": True}},
        {"$addFields": {
            "unidade": {"$ifNull": ["$unit_override", "$cat.default_unit"]}
        }},
        {"$project": {
            "_id": 0,
            "exam_code": 1,
            "nome": "$cat.name",
            "tipo": "$cat.tipo",
            "ts": "$ts_date",
            "valor": 1,
            "resultado": 1,
            "unidade": 1,
            "ref_min_result": "$ref_min",
            "ref_max_result": "$ref_max",
            "ref_txt_result": "$ref_txt",
            "cat": "$cat"
        }}
    ]
    do_dia_docs = list(db[COL_LABS].aggregate(pipeline_dodia))

    do_dia: List[Dict[str, Any]] = []
    for d in do_dia_docs:
        ref_min = d.get("ref_min_result")
        ref_max = d.get("ref_max_result")
        ref_txt = d.get("ref_txt_result")
        if ref_min is None and ref_max is None and (ref_txt is None or ref_txt == ""):
            rmin, rmax, rtxt = _escolhe_regra_catalogo(d.get("cat") or {}, sexo)
        else:
            rmin, rmax, rtxt = ref_min, ref_max, ref_txt

        do_dia.append({
            "exam_code": d["exam_code"],
            "nome": d.get("nome"),
            "tipo": d.get("tipo"),
            "data": data_iso_utc(coerce_dt(d.get("ts"))),
            "valor": d.get("valor"),
            "resultado": d.get("resultado"),
            "unidade": d.get("unidade"),
            "flag": _flag_from_numeric(d.get("valor"), rmin, rmax),
            "ref": {"min": rmin, "max": rmax, "texto": rtxt}
        })

    # id_setor
    COL_EST = resolve_col(db, ["cti.estadas_setor", "estadas_setor"])
    if id_setor:
        est_setor = db[COL_EST].find_one({"id_internacao": id_internacao, "id_setor": id_setor})
        id_setor_out = id_setor if est_setor else ""
    else:
        id_setor_out = ""

    # -------- Resposta final --------
    return {
        "id_internacao": id_internacao,
        "id_setor": id_setor_out,
        "id_paciente": it["id_paciente"],
        "paciente_info": {"nome": nome_paciente or "", "sexo": sexo or "", "data_nascimento": data_nasc_fmt},
        "admissao_ts": data_iso_utc(adm_ts),
        "alta_ts": data_iso_utc(alta_ts) if alta_ts else None,
        "status": status,
        "tempo_total_internacao_d": round(tempo_total_internacao_d, 2),

        "ventilacao": {
            "intubado_agora": intubado_agora,
            "tempo_total_d": round(tempo_total_vent_d, 2),
            "tempo_episodio_atual_d": tempo_episodio_atual_d,
            "tempo_ate_primeira_intubacao_h": round(t_first_int_h, 2) if t_first_int_h is not None else None,
            "episodios_count": len(episodios),
            "episodios": episodios,                    # barras/timeline
            "episodios_stats": epi_stats,              # média/máx/mín (dias)
            "janela": {
                "dias_vent_7d": dias_vent_7d,
                "dias_vent_14d": dias_vent_14d,
                "dias_vent_28d": dias_vent_28d,
                "vfd_28": vfd_28
            },
            "reintubacao_48h_flag": reint_flag,
            "reintubacoes": reintubacoes,              # tabela de falhas de extubação
            "periodos": periodos_serializados,         
            "extubacoes": [{"ts": data_iso_utc(t)} for t in extubacoes]
        },

        "dispositivos": disp,               
        "dispositivos_kpi": dispositivos_kpi,  

        "antibioticos": {
            "dot_por_antibiotico": dot_por_ab,
            "linhas_do_tempo": linhas
        },
        "antibioticos_kpi": antibioticos_kpi,

        "labs": {
            "ultimos": ultimos,
            "do_dia": do_dia,
            "exames": exames,                       
            "series7": dict(series_all_ultimos7),   
            "series": {                            
                "series_all": dict(series_all),
                "series_ultimos7": dict(series_all_ultimos7),
            },
        }
    }
