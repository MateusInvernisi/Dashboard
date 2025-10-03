# -*- coding: utf-8 -*-
from typing import Any, Dict, Optional
from pydantic import BaseModel

class PeriodoOut(BaseModel):
    inicio: str
    fim: str

class KpiGestaoResponseV2(BaseModel):
    # cabeçalho
    id_setor: str
    periodo: PeriodoOut
    contagem_internacoes: int

    # blocos antigos (obrigatórios no seu projeto anterior)
    coorte: Dict[str, Any]
    geral: Dict[str, Any]
    antibioticos: Dict[str, Any]
    dispositivos: Dict[str, Any]

    # blocos novos (consumidos pelo Streamlit atual)
    tempos: Optional[Dict[str, Any]] = None
    desfechos: Optional[Dict[str, Any]] = None
    paciente_day: Optional[Dict[str, Any]] = None
