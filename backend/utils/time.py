# backend/utils/time.py
from __future__ import annotations
from datetime import datetime, timezone
from typing import Iterable, Optional

# ---------- Helpers de timezone ----------

def ensure_utc(dt: Optional[datetime | str]) -> Optional[datetime]:
    """
    Converte datetime/str em datetime UTC *aware*.
    - str em ISO: aceita sufixo 'Z' e '+00:00'
    - datetime naive: assume UTC
    - datetime aware: converte para UTC
    Retorna None se não conseguir converter.
    """
    if dt is None:
        return None

    if isinstance(dt, str):
        s = dt.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(s)
        except Exception:
            return None
        dt = parsed

    if isinstance(dt, datetime):
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    return None

# ---------- Estatística simples ----------

def p90(arr: Iterable[float]) -> float:
    data = sorted(float(x) for x in arr if x is not None)
    if not data:
        return 0.0
    k = 0.9 * (len(data) - 1)
    f = int(k)
    c = min(f + 1, len(data) - 1)
    if f == c:
        return round(data[f], 2)
    return round(data[f] + (k - f) * (data[c] - data[f]), 2)

# ---------- Diferenças de tempo ----------

def diferenca_dias(a, b) -> float:
    """
    Retorna (b - a) em dias. Aceita datetime/string/None.
    Converte tudo para UTC aware. Se algum for None → 0.0.
    """
    a_utc = ensure_utc(a)
    b_utc = ensure_utc(b)
    if a_utc is None or b_utc is None:
        return 0.0
    return (b_utc - a_utc).total_seconds() / 86400.0

def diferenca_horas(a, b) -> float:
    """
    Retorna (b - a) em horas. Aceita datetime/string/None.
    Converte tudo para UTC aware. Se algum for None → 0.0.
    """
    a_utc = ensure_utc(a)
    b_utc = ensure_utc(b)
    if a_utc is None or b_utc is None:
        return 0.0
    return (b_utc - a_utc).total_seconds() / 3600.0

# ---------- Formatação ----------

def data_iso_utc(dt) -> str:
    """
    Converte para ISO 8601 UTC (com timezone).
    Se não der para converter, retorna string vazia.
    """
    dtu = ensure_utc(dt)
    return dtu.isoformat() if dtu else ""
