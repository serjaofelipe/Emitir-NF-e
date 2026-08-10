from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict

class LoginRequest(BaseModel):
    email: EmailStr
    senha: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'

class UsuarioCreate(BaseModel):
    nome: str
    email: EmailStr
    senha: str
    tenant_id: int

class UsuarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    nome: str
    email: EmailStr
    tenant_id: int
    ativo: bool
    created_at: datetime
