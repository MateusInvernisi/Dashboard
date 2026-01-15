from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database
from ..db_connection import get_db
from ..schemas import LoginRequest, TokenResponse, UserPublic
from ..utils.security import verify_password, create_access_token
from ..deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Database = Depends(get_db)):
    doc = db["users"].find_one({"username": body.username})
    if not doc or not verify_password(body.password, doc.get("password_hash") or ""):
        raise HTTPException(status_code=401, detail="Usuário ou senha inválidos")

    roles = doc.get("roles") or []
    token = create_access_token(sub=body.username, extra={"roles": roles})

    from os import getenv
    return TokenResponse(
        access_token=token,
        expires_minutes=int(getenv("JWT_EXPIRES_MINUTES", "120")),
    )

@router.get("/me", response_model=UserPublic)
def me(user: dict = Depends(get_current_user)):
    return UserPublic(**user)