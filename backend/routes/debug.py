# backend/routes/debug.py
from typing import List, Dict, Any
from fastapi import APIRouter, Query, Depends
from pymongo.database import Database

from ..db_connection import get_db
from ..utils.common import canonicalize_setor, resolve_col

router = APIRouter(prefix="/debug", tags=["debug"])

@router.get("/internados_check")
def internados_check(
    setor: str = Query(..., description="ID do setor, ex.: CTI-ADULTO"),
    limit: int = Query(10, ge=1, le=200),
    db: Database = Depends(get_db),
):
    setor_canonico = canonicalize_setor(db, setor)
    col_estadas = resolve_col(db, ["cti.estadas_setor", "estadas_setor"])
    col_intern  = resolve_col(db, ["cti.internacoes", "internacoes"])

    q_estadas_abertas = {
        "id_setor": setor_canonico,
        "$or": [{"fim": {"$exists": False}}, {"fim": None}, {"fim": ""}],
    }
    count_abertas = db[col_estadas].count_documents(q_estadas_abertas)
    amostra_estadas = list(db[col_estadas].find(q_estadas_abertas, {"_id": 0, "id_internacao": 1, "fim": 1}).limit(limit))

    pipeline = [
        {"$match": q_estadas_abertas},
        {"$lookup": {"from": col_intern, "localField": "id_internacao", "foreignField": "id_internacao", "as": "int"}},
        {"$unwind": "$int"},
        {"$match": {"$or": [{"int.alta_ts": {"$exists": False}}, {"int.alta_ts": None}, {"int.alta_ts": ""}]}},
        {"$project": {
            "_id": 0,
            "id_internacao": 1,
            "id_paciente": "$int.id_paciente",
            "admissao_ts": "$int.admissao_ts",
            "alta_ts": "$int.alta_ts",
        }},
        {"$limit": limit},
    ]
    amostra_join = list(db[col_estadas].aggregate(pipeline))
    count_final = len(list(db[col_estadas].aggregate(pipeline[:-1])))

    return {
        "setor_input": setor,
        "setor_canonico": setor_canonico,
        "col_estadas": col_estadas,
        "col_intern": col_intern,
        "count_estadas_abertas": count_abertas,
        "amostra_estadas_abertas": amostra_estadas,
        "count_final": count_final,
        "amostra_join": amostra_join,
    }
# backend/routes/debug.py
from typing import List, Dict, Any
from fastapi import APIRouter, Query, Depends
from pymongo.database import Database

from ..db_connection import get_db
from ..utils.common import canonicalize_setor, resolve_col

router = APIRouter(prefix="/debug", tags=["debug"])

@router.get("/internados_check")
def internados_check(
    setor: str = Query(..., description="ID do setor, ex.: CTI-ADULTO"),
    limit: int = Query(10, ge=1, le=200),
    db: Database = Depends(get_db),
):
    setor_canonico = canonicalize_setor(db, setor)
    col_estadas = resolve_col(db, ["cti.estadas_setor", "estadas_setor"])
    col_intern  = resolve_col(db, ["cti.internacoes", "internacoes"])

    q_estadas_abertas = {
        "id_setor": setor_canonico,
        "$or": [{"fim": {"$exists": False}}, {"fim": None}, {"fim": ""}],
    }
    count_abertas = db[col_estadas].count_documents(q_estadas_abertas)
    amostra_estadas = list(db[col_estadas].find(q_estadas_abertas, {"_id": 0, "id_internacao": 1, "fim": 1}).limit(limit))

    pipeline = [
        {"$match": q_estadas_abertas},
        {"$lookup": {"from": col_intern, "localField": "id_internacao", "foreignField": "id_internacao", "as": "int"}},
        {"$unwind": "$int"},
        {"$match": {"$or": [{"int.alta_ts": {"$exists": False}}, {"int.alta_ts": None}, {"int.alta_ts": ""}]}},
        {"$project": {
            "_id": 0,
            "id_internacao": 1,
            "id_paciente": "$int.id_paciente",
            "admissao_ts": "$int.admissao_ts",
            "alta_ts": "$int.alta_ts",
        }},
        {"$limit": limit},
    ]
    amostra_join = list(db[col_estadas].aggregate(pipeline))
    count_final = len(list(db[col_estadas].aggregate(pipeline[:-1])))

    return {
        "setor_input": setor,
        "setor_canonico": setor_canonico,
        "col_estadas": col_estadas,
        "col_intern": col_intern,
        "count_estadas_abertas": count_abertas,
        "amostra_estadas_abertas": amostra_estadas,
        "count_final": count_final,
        "amostra_join": amostra_join,
    }
