# backend/deps.py
from fastapi import Path, HTTPException
from pydantic import BaseModel, Field, validator, ValidationError

# Permitimos letras, números e alguns separadores comuns (ajuste se precisar)
_ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.:/")

class IdInternacaoPath(BaseModel):
    id_internacao: str = Field(..., min_length=1, max_length=64, description="Identificador da internação")

    @validator("id_internacao")
    def _valida_chars(cls, v: str) -> str:
        v2 = (v or "").strip()
        if not v2:
            raise ValueError("id_internacao vazio")
        if not set(v2) <= _ALLOWED:
            raise ValueError("id_internacao contém caracteres inválidos")
        return v2

def parse_id_internacao(
    id_internacao: str = Path(..., description="ID da internação (ex.: H123-45, abc-001)")
) -> IdInternacaoPath:
    try:
        return IdInternacaoPath(id_internacao=id_internacao)
    except ValidationError as e:
        # Converte os erros do Pydantic em HTTP 400
        raise HTTPException(status_code=400, detail=e.errors())
