from typing import Optional, List
from pydantic import BaseModel, Field

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_minutes: int

class UserPublic(BaseModel):
    username: str
    roles: Optional[List[str]] = None
