from typing import Any, Dict, Optional
from pydantic import BaseModel

class PeriodoOut(BaseModel):
    inicio: str
    fim: str

class KpiGestaoResponseV2(BaseModel):
    # Cabeçalho
    id_setor: str
    periodo: PeriodoOut
    contagem_internacoes: int

    # Blocos principais
    coorte: Dict[str, Any]
    geral: Dict[str, Any]
    antibioticos: Dict[str, Any]
    dispositivos: Dict[str, Any]

    # Blocos opcionais
    tempos: Optional[Dict[str, Any]] = None
    desfechos: Optional[Dict[str, Any]] = None
    paciente_day: Optional[Dict[str, Any]] = None
