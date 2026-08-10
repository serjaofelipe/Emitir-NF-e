from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    """Classe base declarativa do SQLAlchemy."""
    pass

from app.models.tenant import Tenant
from app.models.usuario import Usuario
from app.models.certificado import Certificado
from app.models.nfe import NotaFiscal
from app.models.evento import EventoNFe

__all__ = ['Base', 'Tenant', 'Usuario', 'Certificado', 'NotaFiscal', 'EventoNFe']
