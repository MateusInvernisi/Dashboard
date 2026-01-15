# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Dict, Any
from pydantic import BaseModel, Field, field_validator, ValidationError
from fastapi import Path, HTTPException, Depends, Security, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.database import Database

from .db_connection import get_db
from .utils.security import decode_token

_ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.:/")

class IdInternacaoPath(BaseModel):
    id_internacao: str = Field(..., min_length=1, max_length=64, description="Identificador da internação")

    @field_validator("id_internacao")
    @classmethod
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
        raise HTTPException(status_code=400, detail=e.errors())

# ---- AUTH: HTTP Bearer (gera o botão Authorize no Swagger) ----
bearer_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=401, detail="Não autorizado")

    token = credentials.credentials
    try:
        payload = decode_token(token)
        username = payload.get("sub")
        if not username:
            raise ValueError("token sem sub")
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")

    user = db["users"].find_one(
        {"username": username},
        {"_id": 0, "username": 1, "roles": 1}
    )
    if not user:
        raise HTTPException(status_code=401, detail="Usuário não encontrado")
    return user
