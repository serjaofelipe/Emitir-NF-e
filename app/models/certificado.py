from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, DateTime, LargeBinary, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models import Base

class Certificado(Base):
    """Modelo representando o certificado digital A1 do tenant."""
    __tablename__ = 'certificados'

    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey('tenants.id'), nullable=False)
    pfx_encrypted: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    pfx_nonce: Mapped[bytes] = mapped_column(LargeBinary(12))
    pfx_tag: Mapped[bytes] = mapped_column(LargeBinary(16))
    senha_encrypted: Mapped[bytes] = mapped_column(LargeBinary)
    senha_nonce: Mapped[bytes] = mapped_column(LargeBinary)
    senha_tag: Mapped[bytes] = mapped_column(LargeBinary)
    serial_number: Mapped[Optional[str]] = mapped_column(String(100))
    subject_cn: Mapped[Optional[str]] = mapped_column(String(200))
    validade: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    tenant: Mapped['Tenant'] = relationship(back_populates='certificados')
