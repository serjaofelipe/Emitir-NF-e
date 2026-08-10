from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models import Base

class EventoNFe(Base):
    """Modelo representando um evento relacionado a uma Nota Fiscal Eletrônica (como cancelamento ou carta de correção)."""
    __tablename__ = 'eventos_nfe'

    id: Mapped[int] = mapped_column(primary_key=True)
    nfe_id: Mapped[int] = mapped_column(ForeignKey('notas_fiscais.id'))
    tipo_evento: Mapped[str] = mapped_column(String(6))
    seq_evento: Mapped[int] = mapped_column(Integer, default=1)
    descricao_evento: Mapped[str] = mapped_column(String(100))
    xml_evento: Mapped[Optional[str]] = mapped_column(Text)
    xml_retorno: Mapped[Optional[str]] = mapped_column(Text)
    status_sefaz: Mapped[Optional[int]] = mapped_column(Integer)
    motivo_sefaz: Mapped[Optional[str]] = mapped_column(String(200))
    protocolo: Mapped[Optional[str]] = mapped_column(String(15))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    nota_fiscal: Mapped['NotaFiscal'] = relationship(back_populates='eventos')
