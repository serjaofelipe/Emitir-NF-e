from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, DateTime, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models import Base

class Tenant(Base):
    """Modelo representando um locatário (empresa/emitente) no sistema."""
    __tablename__ = 'tenants'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    cnpj: Mapped[str] = mapped_column(String(14), unique=True, nullable=False)
    razao_social: Mapped[str] = mapped_column(String(200), nullable=False)
    nome_fantasia: Mapped[Optional[str]] = mapped_column(String(200))
    inscricao_estadual: Mapped[str] = mapped_column(String(20), nullable=False)
    inscricao_municipal: Mapped[Optional[str]] = mapped_column(String(20))
    crt: Mapped[int] = mapped_column(Integer)
    uf: Mapped[str] = mapped_column(String(2), nullable=False)
    cod_municipio: Mapped[str] = mapped_column(String(7))
    nome_municipio: Mapped[str] = mapped_column(String(60), nullable=False, default='')
    logradouro: Mapped[str] = mapped_column(String(100))
    numero: Mapped[str] = mapped_column(String(10))
    complemento: Mapped[Optional[str]] = mapped_column(String(60))
    bairro: Mapped[str] = mapped_column(String(60))
    cep: Mapped[str] = mapped_column(String(8))
    telefone: Mapped[Optional[str]] = mapped_column(String(14))
    email: Mapped[Optional[str]] = mapped_column(String(100))
    api_key_hash: Mapped[Optional[str]] = mapped_column(String(64))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, onupdate=func.now())

    certificados: Mapped[list['Certificado']] = relationship(back_populates='tenant')
    notas_fiscais: Mapped[list['NotaFiscal']] = relationship(back_populates='tenant')
    usuarios: Mapped[list['Usuario']] = relationship(back_populates='tenant')
