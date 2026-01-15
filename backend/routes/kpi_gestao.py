import traceback
from fastapi import APIRouter, HTTPException, Depends
from pymongo.database import Database
from ..db_connection import get_db
from ..indicadores.gestao import build_kpi_cti_gestao
from ..utils.common import canonicalize_setor
from ..collections import col
from ..config import API_VERSION
from ..schemas import GestaoQuery, GestaoKPIResponse

router = APIRouter(prefix="/kpi", tags=["gestao"])

ERRORS = {
    400: {
        "description": "Parâmetros inválidos",
        "content": {"application/json": {
            "example": {"detail": "inicio não pode ser maior que fim"}
        }},
    },
    404: {
        "description": "Setor não encontrado",
        "content": {"application/json": {
            "example": {"detail": {"erro": "Setor 'CTI-X' não encontrado.", "tente_um_dos": ["CTI-ADULTO","CTI-PEDIATRICO"]}}
        }},
    },
    500: {
        "description": "Erro interno no cálculo",
        "content": {"application/json": {
            "example": {"detail": "Falha ao calcular KPIs para setor 'CTI-ADULTO' entre 2025-08-01 e 2025-09-01: <detalhe>"}
        }},
    },
}
@router.get("/gestao", response_model=GestaoKPIResponse, responses=ERRORS)
def kpi_gestao(
    q: GestaoQuery = Depends(),
    db: Database = Depends(get_db),
):
    ini_dt, fim_dt = q.as_utc_range()
    setor_canonico = canonicalize_setor(db, q.setor)

    try:
        doc = build_kpi_cti_gestao(setor_canonico, ini_dt, fim_dt)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Falha ao calcular KPIs para setor '{setor_canonico}' entre {q.inicio} e {q.fim}: {e}"
        )

    if q.persistir:
        col_kpi = col(db, "KPI_GESTAO")
        filtro = {"id_setor": doc["id_setor"], "periodo.inicio": doc["periodo"]["inicio"], "periodo.fim": doc["periodo"]["fim"]}
        meta = {"versao": API_VERSION, "gerado_em": doc["periodo"]["fim"], "status_calculo": "ok"}
        payload = {**doc, **meta}
        db[col_kpi].update_one(filtro, {"$set": payload}, upsert=True)

    return doc