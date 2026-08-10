from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

class TenantCreate(BaseModel):
    cnpj: str = Field(..., description="CNPJ com 14 dígitos")
    razao_social: str
    nome_fantasia: Optional[str] = None
    inscricao_estadual: str
    inscricao_municipal: Optional[str] = None
    crt: int
    uf: str
    cod_municipio: str
    nome_municipio: str
    logradouro: str
    numero: str
    complemento: Optional[str] = None
    bairro: str
    cep: str
    telefone: Optional[str] = None
    email: Optional[str] = None

    @field_validator('cnpj')
    @classmethod
    def validar_cnpj(cls, v: str) -> str:
        if len(v) != 14 or not v.isdigit():
            raise ValueError('CNPJ deve conter exatamente 14 dígitos numéricos')
        return v

    @field_validator('uf')
    @classmethod
    def validar_uf(cls, v: str) -> str:
        v_upper = v.upper()
        if len(v_upper) != 2:
            raise ValueError('UF deve conter exatamente 2 caracteres')
        return v_upper

class TenantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    cnpj: str
    razao_social: str
    nome_fantasia: Optional[str]
    inscricao_estadual: str
    uf: str
    crt: int
    ativo: bool
    created_at: datetime

class TenantComApiKey(TenantResponse):
    api_key: str
