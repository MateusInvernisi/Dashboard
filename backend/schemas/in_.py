# backend/schemas/in_.py
from __future__ import annotations
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, model_validator
from pydantic.config import ConfigDict 

_DATE_RE = r"^\d{4}-\d{2}-\d{2}$"

class PeriodoQuery(BaseModel):
    """
    Par de datas no formato YYYY-MM-DD. Garante inicio <= fim.
    Fornece utilitário as_utc_range() para converter a intervalo UTC [inicio, fim).
    """
    inicio: str = Field(..., pattern=_DATE_RE, description="YYYY-MM-DD (início inclusivo)")
    fim: str = Field(..., pattern=_DATE_RE, description="YYYY-MM-DD (fim exclusivo)")

    
    @model_validator(mode="after")
    def _ordem_ok(self):
        if self.inicio and self.fim and self.inicio > self.fim:
            raise ValueError("inicio não pode ser maior que fim")
        return self

    def as_utc_range(self):
        y1, m1, d1 = [int(x) for x in self.inicio.split("-")]
        y2, m2, d2 = [int(x) for x in self.fim.split("-")]
        ini = datetime(y1, m1, d1, tzinfo=timezone.utc)
        fim = datetime(y2, m2, d2, tzinfo=timezone.utc) 
        return ini, fim

    model_config = ConfigDict(
        json_schema_extra={"example": {"inicio": "2025-08-01", "fim": "2025-09-01"}}
    )

class GestaoQuery(PeriodoQuery):
    setor: str = Field(..., description="ID do setor (ex.: CTI-ADULTO)")
    persistir: Optional[bool] = Field(False, description="Se true, persiste o KPI no banco")

    model_config = ConfigDict(
        json_schema_extra={"example": {
            "setor": "CTI-ADULTO",
            "inicio": "2025-08-01",
            "fim": "2025-09-01",
            "persistir": True
        }}
    )

class InternadosQuery(BaseModel):
    setor: str = Field(..., description="ID do setor (ex.: CTI-ADULTO)")
    limit: int = Field(50, ge=1, le=500, description="Máximo de pacientes a retornar")

    model_config = ConfigDict(
        json_schema_extra={"example": {"setor": "CTI-ADULTO", "limit": 25}}
    )
