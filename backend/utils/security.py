import os
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import jwt
from passlib.context import CryptContext

_JWT_SECRET = os.getenv("JWT_SECRET", "CHANGE_ME_DEV_ONLY")
_JWT_ALG = "HS256"
_JWT_EXPIRES_MIN = int(os.getenv("JWT_EXPIRES_MINUTES", "120"))

_pwd_ctx = CryptContext(
    schemes=["bcrypt", "pbkdf2_sha256"],
    deprecated="auto",
)

def hash_password(password: str) -> str:
    return _pwd_ctx.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _pwd_ctx.verify(plain, hashed)
    except Exception:
        return False

def create_access_token(sub: str, extra: Optional[Dict[str, Any]] = None, expires_min: Optional[int] = None) -> str:
    now = datetime.now(timezone.utc)
    exp = now + timedelta(minutes=(expires_min or _JWT_EXPIRES_MIN))
    payload = {"sub": sub, "iat": int(now.timestamp()), "exp": int(exp.timestamp())}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, _JWT_SECRET, algorithm=_JWT_ALG)

def decode_token(token: str) -> Dict[str, Any]:
    return jwt.decode(token, _JWT_SECRET, algorithms=[_JWT_ALG])

