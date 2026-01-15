from typing import List, Optional
from pydantic import BaseModel

class HealthResponse(BaseModel):
    status: str
    db: str
    version: str
    detail: Optional[str] = None

class SetorItem(BaseModel):
    id_setor: str
    nome: str

class SetoresResponse(BaseModel):
    setores: List[SetorItem]


# Detalhada
class PacienteInternadoItem(BaseModel):
    id_internacao: str
    id_paciente: Optional[str] = None
    admissao_ts: Optional[str] = None
    nome: Optional[str] = None

class PacientesInternadosResponse(BaseModel):
    pacientes: List[PacienteInternadoItem]

# Só IDs (/kpi/pacientes/internados_ids)
class PacientesInternadosIDsResponse(BaseModel):
    ids: List[str]