from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class CertificadoInfo(BaseModel):
    """Informações do certificado digital A1."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    serial_number: Optional[str] = None
    subject_cn: Optional[str] = None
    validade: datetime
    ativo: bool
    dias_restantes: int
