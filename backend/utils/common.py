from datetime import datetime, timezone, date, timedelta
from typing import List, Dict, Tuple, Any
import unicodedata
from fastapi import HTTPException
from pymongo.database import Database

# ---------------- Datas ----------------
def parse_date_yyyy_mm_dd(s: str) -> date:
    try:
        return date.fromisoformat(s)
    except Exception:
        raise HTTPException(400, f"Data inválida: {s}. Use YYYY-MM-DD.")

def to_utc_day(d: date, end_exclusive: bool = False) -> datetime:
    base = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
    return base + (timedelta(days=1) if end_exclusive else timedelta())

# ---------------- Normalização de Setor ----------------
_HYPHENS = {"\u2010", "\u2011", "\u2012", "\u2013", "\u2014", "\u2212"}

def _norm_basic(s: str) -> str:
    if s is None:
        return ""
    s = unicodedata.normalize("NFKC", s).replace("\u00A0", " ")
    for h in _HYPHENS:
        s = s.replace(h, "-")
    return " ".join(s.strip().split())

def norm_code(s: str) -> str:
    s = _norm_basic(s).replace(" ", "-")
    return s.upper()

def norm_name(s: str) -> str:
    return _norm_basic(s)

def setores_list(db: Database) -> List[Dict[str, str]]:
    nomes_cols = set(db.list_collection_names())
    for col in ("cti.setores", "setores"):
        if col in nomes_cols:
            docs = list(db[col].find({}, {"_id": 0, "id_setor": 1, "nome": 1}))
            out, seen = [], set()
            for d in docs:
                raw = norm_code(d.get("id_setor") or "")
                if not raw or raw in seen:
                    continue
                nome = norm_name(d.get("nome") or raw.replace("-", " ").title())
                out.append({"id_setor": raw, "nome": nome})
                seen.add(raw)
            if out:
                return out

    # fallback por outras coleções
    candidatos = set()
    for col in (
        "cti.estadas_setor", "estadas_setor",
        "cti.paciente_dia_setor", "paciente_dia_setor",
        "cti.kpi_cti_gestao", "kpi_cti_gestao",
    ):
        if col in nomes_cols:
            try:
                for c in db[col].distinct("id_setor"):
                    c = norm_code(c or "")
                    if c:
                        candidatos.add(c)
            except Exception:
                pass
    return [{"id_setor": s, "nome": s.replace("-", " ").title()} for s in sorted(candidatos)]

def _build_resolvers(db: Database) -> Tuple[Dict[str, str], Dict[str, str]]:
    from unicodedata import normalize
    def strip_accents(x: str) -> str:
        x = normalize("NFKD", x)
        return "".join(ch for ch in x if unicodedata.category(ch) != "Mn")
    sts = setores_list(db)
    by_code, by_name = {}, {}
    for s in sts:
        code = norm_code(s["id_setor"])
        name = norm_name(s.get("nome") or code.replace("-", " ").title())
        by_code[code] = code
        by_code[code.replace("-", " ")] = code
        by_code[code.replace("-", "")] = code
        by_name[strip_accents(name).lower()] = code
    return by_code, by_name

def canonicalize_setor(db: Database, setor_input: str) -> str:
    s_in_raw = setor_input or ""
    s_in = norm_code(s_in_raw)
    by_code, by_name = _build_resolvers(db)
    if s_in in by_code:
        return by_code[s_in]
    for alt in (s_in.replace("-", " "), s_in.replace("-", "")):
        if alt in by_code:
            return by_code[alt]
    from unicodedata import normalize
    def strip_accents(x: str) -> str:
        x = normalize("NFKD", x)
        return "".join(ch for ch in x if unicodedata.category(ch) != "Mn")
    name_key = strip_accents(norm_name(s_in_raw)).lower()
    if name_key in by_name:
        return by_name[name_key]
    sugestoes = sorted(set(by_code.values()))[:12]
    raise HTTPException(404, detail={"erro": f"Setor '{setor_input}' não encontrado.", "tente_um_dos": sugestoes})

# ---------------- Mongo helpers ----------------
def resolve_col(db: Database, candidates: List[str]) -> str:
    names = set(db.list_collection_names())
    for c in candidates:
        if c in names:
            return c
    return candidates[0]

def coerce_dt(v):
    """Converte str/datetime para datetime *aware* UTC; None -> None."""
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.astimezone(timezone.utc) if v.tzinfo else v.replace(tzinfo=timezone.utc)
    try:
        if isinstance(v, str):
            v = v.replace("Z", "+00:00").strip()
        dt = datetime.fromisoformat(v)
        return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None

def overlap_seconds(a_start: datetime, a_end: datetime | None,
                    b_start: datetime, b_end: datetime) -> float:
    """Segundos de sobreposição entre [a_start, a_end] (a_end pode ser None) e [b_start, b_end)."""
    a0 = coerce_dt(a_start)
    a1 = coerce_dt(a_end) if a_end else None
    b0 = coerce_dt(b_start)
    b1 = coerce_dt(b_end)
    if not a0 or not b0 or not b1:
        return 0.0
    if a1 is None:
        a1 = datetime.now(timezone.utc)
    ini = max(a0, b0)
    fim = min(a1, b1)
    secs = (fim - ini).total_seconds()
    return secs if secs > 0 else 0.0

def normaliza_destino(s: dict[str, Any]) -> str:
    # Esta função parece ser menos usada, mas vamos corrigir mesmo assim.
    # A lógica granular é mais importante.
    dest = (s.get("destino_alta") or "").lower().strip()
    desf = (s.get("desfecho") or "alta").lower().strip()

    if "obito" in desf or "óbito" in desf:
        return "obito"
    if "domicilio" in dest or "domicílio" in dest:
        return "domicilio"
    if "transfer" in desf or "transfer" in dest:
        if "outro hospital" in dest:
             return "transferencia_outro_hospital"
        return "transferencia" # Categoria genérica
    
    # Se chegou até aqui e não é óbito, provavelmente é uma alta interna
    return "enfermaria" # Ou "alta_interna"

def classifica_destino_granular(s: dict[str, Any]) -> str:
    dest_txt = (s.get("destino_alta") or "").lower()
    desfecho = (s.get("desfecho") or "").lower()

    # 1. Checar Óbito primeiro
    if "obito" in desfecho or "óbito" in desfecho:
        return "obito"

    # 2. Checar Transferências
    if ("transfer" in desfecho) or ("transfer" in dest_txt):
        if any(k in dest_txt for k in ["cti", "uti", "u.t.i", "intensiva", "terapia intensiva"]):
            return "transferencia_cti"
        if any(k in dest_txt for k in ["outro hospital", "outro hosp", "hospital "]):
             # Você mencionou "transferencia_outro_hospital"
            return "transferencia_outro_hospital"
        return "transferencia_outro_setor"

    # 3. Checar Domicílio (Alta para casa)
    if "domicilio" in dest_txt or "domicílio" in dest_txt:
        return "domicilio"
        
    # 4. Checar Alta para Enfermaria (padrão)
    if "enfermaria" in dest_txt:
        return "enfermaria"

    # 5. Se o desfecho for 'alta' mas o destino não foi especificado,
    # assumimos enfermaria como padrão.
    if "alta" in desfecho:
        return "enfermaria"

    # 6. Fallback final
    return "outros" # Evite usar "enfermaria" como fallback genérico