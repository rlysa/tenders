from typing import Optional

from pydantic import BaseModel, EmailStr

class UserRegister(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class UserUpdate(BaseModel):
    new_email: Optional[EmailStr] = None
    current_password: str
    new_password: Optional[str] = None
    kontur_login: Optional[str] = None
    kontur_password: Optional[str] = None