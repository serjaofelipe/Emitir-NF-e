from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text, Numeric, Integer, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models import Base

class NotaFiscal(Base):
    """Modelo representando uma Nota Fiscal Eletrônica."""
    __tablename__ = 'notas_fiscais'

    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey('tenants.id'))
    chave_acesso: Mapped[str] = mapped_column(String(44), unique=True, index=True)
    numero: Mapped[int] = mapped_column(Integer, nullable=False)
    serie: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    natureza_operacao: Mapped[str] = mapped_column(String(100))
    tp_amb: Mapped[int] = mapped_column(Integer)
    tp_emis: Mapped[int] = mapped_column(Integer, default=1)
    xml_enviado: Mapped[Optional[str]] = mapped_column(Text)
    xml_autorizado: Mapped[Optional[str]] = mapped_column(Text)
    status_sefaz: Mapped[Optional[int]] = mapped_column(Integer)
    motivo_sefaz: Mapped[Optional[str]] = mapped_column(String(200))
    protocolo: Mapped[Optional[str]] = mapped_column(String(15))
    numero_recibo: Mapped[Optional[str]] = mapped_column(String(15))
    data_emissao: Mapped[datetime] = mapped_column(DateTime)
    data_autorizacao: Mapped[Optional[datetime]] = mapped_column(DateTime)
    valor_total: Mapped[float] = mapped_column(Numeric(15, 2))
    dest_cnpj_cpf: Mapped[Optional[str]] = mapped_column(String(14))
    dest_nome: Mapped[Optional[str]] = mapped_column(String(100))
    cancelada: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    tenant: Mapped['Tenant'] = relationship(back_populates='notas_fiscais')
    eventos: Mapped[list['EventoNFe']] = relationship(back_populates='nota_fiscal')

    __table_args__ = (
        Index('ix_nfe_tenant_numero', 'tenant_id', 'serie', 'numero', unique=True),
    )
