# -*- coding: utf-8 -*-
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from ..db_connection import get_db
from ..schemas_gestao import KpiGestaoResponseV2
from ..schemas_in import PeriodoQuery
from ..utils.common import canonicalize_setor
from ..indicadores.gestao import build_kpi_cti_gestao

router = APIRouter(prefix="/kpi", tags=["gestao"])

@router.get("/gestao", response_model=KpiGestaoResponseV2)
def kpi_gestao(
    setor: str = Query(..., description="ID do setor (ex.: CTI-ADULTO)"),
    inicio: str = Query(..., description="AAAA-MM-DD (inclusivo)"),
    fim: str = Query(..., description="AAAA-MM-DD (inclusivo)"),
    persistir: bool = Query(True, description="Se true, persiste snapshot"),
    db: Database = Depends(get_db),
):
    # valida setor de forma canônica (opcional: use a sua função de ref)
    setor_canon = canonicalize_setor(db, setor)

    # transforma período em UTC [ini, fim+1d)
    try:
        ini = datetime.fromisoformat(inicio).replace(tzinfo=timezone.utc)
        fim_dia = datetime.fromisoformat(fim).replace(tzinfo=timezone.utc) + timedelta(days=1)
    except Exception:
        raise HTTPException(400, detail="Datas inválidas. Use AAAA-MM-DD.")

    data = build_kpi_cti_gestao(setor_canon, ini, fim_dia)

    # persistência opcional do snapshot
    if persistir:
        try:
            col = db["kpi_cti_gestao"]
            doc = dict(data)
            doc["_periodo_inicio"] = ini
            doc["_periodo_fim_exclusivo"] = fim_dia
            doc["_created_at"] = datetime.now(timezone.utc)
            col.insert_one(doc)
        except Exception:
            # não derruba a rota por falha de persistência
            pass

    return data
