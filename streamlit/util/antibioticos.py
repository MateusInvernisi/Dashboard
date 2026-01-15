from collections import defaultdict
from datetime import datetime, timezone, timedelta

def _coerce_dt(v):
    if v is None: return None
    if isinstance(v, datetime):
        return v.astimezone(timezone.utc)
    s = str(v).replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s).astimezone(timezone.utc)
    except Exception:
        return None

def calcular_concomitancias(linhas: list[dict]) -> dict:
    """
    Retorna {"top_combinacoes":[{"combo":[...], "dias": float}, ...]}
    Soma tempo por conjunto ATIVO de antibióticos (N>=2), em DIAS.
    """
    norm = []
    for lin in (linhas or []):
        ab = (lin.get("antibiotico") or "").strip()
        for p in (lin.get("periodos") or []):
            ini = _coerce_dt(p.get("inicio"))
            fim = _coerce_dt(p.get("fim"))
            if ini and (fim is None or fim > ini):
                norm.append({"ab": ab, "ini": ini, "fim": fim})

    if not norm:
        return {"top_combinacoes": []}

    now_utc = datetime.now(timezone.utc)
    eventos = []
    for r in norm:
        eventos.append(("ini", r["ini"], r["ab"]))
        eventos.append(("fim", r["fim"] or now_utc, r["ab"]))
    eventos.sort(key=lambda x: (x[1], 0 if x[0] == "fim" else 1))

    ativos = set()
    por_combo_secs = defaultdict(float)
    cortes = sorted(set(t for _, t, _ in eventos))

    for i in range(len(cortes) - 1):
        t0, t1 = cortes[i], cortes[i + 1]
        for tipo, ts, ab in [e for e in eventos if e[1] == t0]:
            if tipo == "ini": ativos.add(ab)
            else:             ativos.discard(ab)
        if len(ativos) >= 2:
            chave = tuple(sorted(a for a in ativos if a))
            por_combo_secs[chave] += (t1 - t0).total_seconds()

    out = [{"combo": list(k), "dias": round(v / 86400.0, 2)}
           for k, v in por_combo_secs.items() if len(k) >= 2 and v > 0]
    out.sort(key=lambda x: x["dias"], reverse=True)
    return {"top_combinacoes": out}

def calcular_concomitancias_por_dia(linhas: list[dict]) -> dict:
    """
    Conta DIAS por combinação (N>=2) que ocorreu em algum momento do dia.
    Retorna {"top_combinacoes":[{"combo":[...], "dias": int}, ...]}
    """
    norm = []
    now_utc = datetime.now(timezone.utc)
    for lin in (linhas or []):
        ab = (lin.get("antibiotico") or "").strip()
        for p in (lin.get("periodos") or []):
            ini = _coerce_dt(p.get("inicio"))
            fim = _coerce_dt(p.get("fim")) or now_utc
            if ini and fim and fim > ini:
                norm.append({"ab": ab, "ini": ini, "fim": fim})
    if not norm:
        return {"top_combinacoes": []}

    d0 = min(r["ini"].date() for r in norm)
    d1 = max(r["fim"].date() for r in norm)
    dias_por_combo = defaultdict(set)

    dia = d0
    one = timedelta(days=1)
    while dia <= d1:
        start = datetime(dia.year, dia.month, dia.day, tzinfo=timezone.utc)
        end   = start + one
        eventos = [(start, "EDGE"), (end, "EDGE")]
        for r in norm:
            s = max(r["ini"], start)
            e = min(r["fim"], end)
            if e > s:
                eventos.append((s, ("INI", r["ab"])))
                eventos.append((e, ("FIM", r["ab"])))
        if len(eventos) == 2:
            dia += one
            continue
        eventos.sort(key=lambda x: (x[0], 0 if (isinstance(x[1], tuple) and x[1][0]=="FIM") else 1))
        ativos, combos_do_dia = set(), set()
        for ts, info in eventos:
            if info == "EDGE": continue
            tipo, ab = info
            if tipo == "INI": ativos.add(ab)
            else:             ativos.discard(ab)
            if len(ativos) >= 2:
                combos_do_dia.add(tuple(sorted(ativos)))
        if combos_do_dia:
            max_k = max(len(c) for c in combos_do_dia)
            for combo in [c for c in combos_do_dia if len(c) == max_k]:
                dias_por_combo[combo].add(dia)
        dia += one

    out = [{"combo": list(combo), "dias": len(dias)}
           for combo, dias in dias_por_combo.items()
           if len(combo) >= 2 and len(dias) > 0]
    out.sort(key=lambda x: x["dias"], reverse=True)
    return {"top_combinacoes": out}
