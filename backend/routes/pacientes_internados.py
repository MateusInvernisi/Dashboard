from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from ..db_connection import get_db
from ..utils.common import canonicalize_setor
from ..collections import col
from ..schemas import InternadosQuery

# Mantém o mesmo prefixo (suas rotas ficam sob /kpi/...)
router = APIRouter(prefix="/kpi", tags=["pacientes"])

ERRORS = {
    404: {
        "description": "Setor não encontrado",
        "content": {
            "application/json": {
                "example": {
                    "detail": {
                        "erro": "Setor 'CTI-X' não encontrado.",
                        "tente_um_dos": ["CTI-ADULTO", "CTI-PEDIATRICO"],
                    }
                }
            }
        },
    }
}

@router.get("/pacientes/internados_ids", responses=ERRORS)
def listar_ids_internados(
    q: InternadosQuery = Depends(),
    campo: str = Query(
        "id_internacao",
        regex="^(id_internacao|id_paciente)$",
        description="Qual campo retornar: id_internacao (padrão) ou id_paciente",
    ),
    db: Database = Depends(get_db),
):
    """
    Retorna **apenas IDs** das internações abertas no setor.
    Por padrão retorna id_internacao. Para retornar id_paciente use ?campo=id_paciente.
    """
    setor_canonico = canonicalize_setor(db, q.setor)

    col_estadas = col(db, "ESTADAS_SETOR")
    col_intern = col(db, "INTERNACOES")

    pipeline = [
        # Estadas abertas no setor (sem 'fim')
        {
            "$match": {
                "id_setor": setor_canonico,
                "$or": [{"fim": {"$exists": False}}, {"fim": None}, {"fim": ""}],
            }
        },
        # Join com internações
        {
            "$lookup": {
                "from": col_intern,
                "localField": "id_internacao",
                "foreignField": "id_internacao",
                "as": "int",
            }
        },
        {"$unwind": "$int"},
        # Internações sem alta
        {
            "$match": {
                "$or": [
                    {"int.alta_ts": {"$exists": False}},
                    {"int.alta_ts": None},
                    {"int.alta_ts": ""},
                ]
            }
        },
        # Agrupa por id_internacao e pega o id_paciente
        {
            "$group": {
                "_id": "$id_internacao",
                "id_paciente": {"$first": "$int.id_paciente"},
            }
        },
        {"$project": {"_id": 0, "id_internacao": "$_id", "id_paciente": 1}},
        {"$project": {campo: 1}},
        {"$sort": {campo: 1}},
        {"$limit": q.limit},
    ]

    docs = list(db[col_estadas].aggregate(pipeline))
    ids = [d.get(campo) for d in docs if d.get(campo)]
    return {"ids": ids}


@router.get("/pacientes/internados", responses=ERRORS)
def listar_internados(
    q: InternadosQuery = Depends(),
    db: Database = Depends(get_db),
):
    """
    Retorna apenas os IDs das internações abertas no setor.
    Exemplo:
    { "pacientes": ["E-000123", "E-000124", ...] }
    """
    setor_canonico = canonicalize_setor(db, q.setor)

    col_estadas = col(db, "ESTADAS_SETOR")
    col_intern = col(db, "INTERNACOES")

    pipeline = [
        # Estadas abertas (sem fim)
        {
            "$match": {
                "id_setor": setor_canonico,
                "$or": [
                    {"fim": {"$exists": False}},
                    {"fim": None},
                    {"fim": ""},
                ],
            }
        },
        # Join com internações
        {
            "$lookup": {
                "from": col_intern,
                "localField": "id_internacao",
                "foreignField": "id_internacao",
                "as": "int",
            }
        },
        {"$unwind": "$int"},
        # Internações ainda sem alta
        {
            "$match": {
                "$or": [
                    {"int.alta_ts": {"$exists": False}},
                    {"int.alta_ts": None},
                    {"int.alta_ts": ""},
                ]
            }
        },
        # Agrupa por id_internacao
        {
            "$group": {
                "_id": "$id_internacao",
            }
        },
        {"$project": {"_id": 0, "id_internacao": "$_id"}},
        {"$sort": {"id_internacao": 1}},
        {"$limit": q.limit},
    ]

    docs = list(db[col_estadas].aggregate(pipeline))
    ids = [d["id_internacao"] for d in docs if "id_internacao" in d]
    return {"pacientes": ids}