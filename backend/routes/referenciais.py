# backend/routes/referenciais.py
from fastapi import APIRouter, Depends
from pymongo.database import Database
from ..db_connection import get_db
from ..utils.common import setores_list
from ..schemas import SetoresResponse

router = APIRouter(prefix="/kpi", tags=["referenciais"])

@router.get("/setores", response_model=SetoresResponse)
def listar_setores(db: Database = Depends(get_db)):
    return {"setores": setores_list(db)}
