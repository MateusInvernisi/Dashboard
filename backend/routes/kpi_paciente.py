from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends
from ..indicadores.paciente import build_kpi_paciente
from ..schemas import PacienteKPIResponse
from ..deps import parse_id_internacao, IdInternacaoPath
from ..config import API_VERSION

router = APIRouter(prefix="/kpi", tags=["paciente"])

ERRORS = {
    400: {
        "description": "Parâmetro de path inválido",
        "content": {"application/json": {
            "example": {"detail": [{"loc": ["id_internacao"], "msg": "id_internacao vazio", "type": "value_error"}]}
        }},
    },
    404: {
        "description": "Internação não encontrada",
        "content": {"application/json": {
            "example": {"detail": "id_internacao 'H123-456' não encontrada"}
        }},
    },
}

@router.get("/paciente/{id_internacao}", response_model=PacienteKPIResponse, responses=ERRORS)
def kpi_paciente(p: IdInternacaoPath = Depends(parse_id_internacao)):
    data = build_kpi_paciente(p.id_internacao)
    if "error" in data:
        raise HTTPException(404, data["error"])

    data["meta"] = {
        "versao": API_VERSION,
        "gerado_em": datetime.now(timezone.utc),
    }
    return data
