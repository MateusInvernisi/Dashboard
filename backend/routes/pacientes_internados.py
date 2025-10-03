# backend/routes/pacientes_internados.py
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from ..db_connection import get_db
from ..utils.common import canonicalize_setor
from ..collections import col
from ..schemas import PacientesInternadosResponse
from ..schemas_in import InternadosQuery

router = APIRouter(prefix="/kpi", tags=["paciente"])

ERRORS = {
    404: {
        "description": "Setor não encontrado",
        "content": {"application/json": {
            "example": {"detail": {"erro": "Setor 'CTI-X' não encontrado.", "tente_um_dos": ["CTI-ADULTO","CTI-PEDIATRICO"]}}
        }},
    }
}

@router.get("/pacientes/internados_ids", responses=ERRORS)
def listar_ids_internados(
    q: InternadosQuery = Depends(),
    campo: str = Query(
        "id_internacao",  # se quiser default = id do paciente, troque aqui para "id_paciente"
        regex="^(id_internacao|id_paciente)$",
        description="Qual campo retornar: id_internacao (padrão) ou id_paciente"
    ),
    db: Database = Depends(get_db),
):
    """
    Retorna **apenas IDs** das internações abertas no setor.
    Por padrão retorna id_internacao. Para retornar id_paciente use ?campo=id_paciente.
    """
    setor_canonico = canonicalize_setor(db, q.setor)

    col_estadas = col(db, "ESTADAS_SETOR")
    col_intern  = col(db, "INTERNACOES")

    pipeline = [
        # Estadas abertas no setor
        {"$match": {
            "id_setor": setor_canonico,
            "$or": [{"fim": {"$exists": False}}, {"fim": None}, {"fim": ""}],
        }},
        # Join com internacoes
        {"$lookup": {
            "from": col_intern,
            "localField": "id_internacao",
            "foreignField": "id_internacao",
            "as": "int"
        }},
        {"$unwind": "$int"},
        # Internacoes sem alta
        {"$match": {
            "$or": [{"int.alta_ts": {"$exists": False}}, {"int.alta_ts": None}, {"int.alta_ts": ""}],
        }},
        # Agrupa por id_internacao (vira _id) e pega o id_paciente
        {"$group": {
            "_id": "$id_internacao",
            "id_paciente": {"$first": "$int.id_paciente"},
        }},
        # 🔧 mapeia _id -> id_internacao para voltar a ter o campo
        {"$project": {"_id": 0, "id_internacao": "$_id", "id_paciente": 1}},
        # Mantém só o campo solicitado
        {"$project": {campo: 1}},
        {"$sort": {campo: 1}},
        {"$limit": q.limit},
    ]

    docs = list(db[col_estadas].aggregate(pipeline))
    ids = [d.get(campo) for d in docs if d.get(campo)]
    return {"ids": ids}
