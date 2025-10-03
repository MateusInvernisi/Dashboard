# backend/routes/health.py
from fastapi import APIRouter
from ..db_connection import get_db
from ..config import API_VERSION
from ..schemas import HealthResponse

router = APIRouter(tags=["health"])

@router.get("/health", response_model=HealthResponse)
def health():
    try:
        db = get_db()
        _ = db.list_collection_names()
        return {"status": "ok", "db": "up", "version": API_VERSION}
    except Exception as e:
        return {"status": "error", "db": "down", "detail": str(e), "version": API_VERSION}
