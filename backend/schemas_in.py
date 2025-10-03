# backend/schemas_in.py
from __future__ import annotations
from datetime import date, datetime, timezone, timedelta
from typing import Optional
from pydantic import BaseModel, Field, validator

_DATE_RE = r"^\d{4}-\d{2}-\d{2}$"

def _to_utc_day(d: date, end_exclusive: bool = False) -> datetime:
    base = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
    return base + (timedelta(days=1) if end_exclusive else timedelta())

class PeriodoQuery(BaseModel):
    """
    Par de datas no formato YYYY-MM-DD. Garante inicio <= fim.
    Fornece utilitário as_utc_range() para converter a intervalo UTC [inicio, fim).
    """
    inicio: str = Field(..., pattern=_DATE_RE, description="Data inicial (YYYY-MM-DD)")
    fim: str = Field(..., pattern=_DATE_RE, description="Data final (YYYY-MM-DD)")

    @validator("fim")
    def _valida_ordem(cls, v, values):
        try:
            ini = date.fromisoformat(values["inicio"])
            fim = date.fromisoformat(v)
        except Exception:
            return v
        if ini > fim:
            raise ValueError("inicio não pode ser maior que fim")
        return v

    def as_utc_range(self) -> tuple[datetime, datetime]:
        ini_d = date.fromisoformat(self.inicio)
        fim_d = date.fromisoformat(self.fim)
        return _to_utc_day(ini_d, False), _to_utc_day(fim_d, True)

    class Config:
        schema_extra = {
            "example": {"inicio": "2025-08-01", "fim": "2025-09-01"}
        }

class GestaoQuery(PeriodoQuery):
    setor: str = Field(..., description="ID ou nome do setor (ex.: 'CTI-ADULTO' ou 'CTI Adulto')")
    persistir: bool = Field(True, description="Se true, persiste em kpi_cti_gestao")

    class Config:
        schema_extra = {
            "example": {
                "setor": "CTI-ADULTO",
                "inicio": "2025-08-01",
                "fim": "2025-09-01",
                "persistir": True
            }
        }

class InternadosQuery(BaseModel):
    setor: str = Field(..., description="ID do setor (ex.: CTI-ADULTO)")
    limit: int = Field(50, ge=1, le=500, description="Máximo de pacientes a retornar")

    class Config:
        schema_extra = {"example": {"setor": "CTI-ADULTO", "limit": 25}}
