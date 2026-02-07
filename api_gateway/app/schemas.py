from pydantic import BaseModel, EmailStr
from typing import Optional

class UserRegister(BaseModel):
    username: str
    password: str
    email: EmailStr
    role: str = "client"

class UserLogin(BaseModel):
    username: str
    password: str

class TokenRequest(BaseModel):
    token: str

class TokenResponse(BaseModel):
    token: str
    username: Optional[str] = None
    role: Optional[str] = None


class TokenValidationResponse(BaseModel):
    valid: bool
    username: Optional[str] = None
    role: Optional[str] = None
    user_id: Optional[int] = None
    error: Optional[str] = None