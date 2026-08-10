from typing import Optional
from datetime import datetime
from pydantic import BaseModel

class SefazStatusResponse(BaseModel):
    uf: str
    tp_amb: int
    ver_aplic: str
    c_stat: int
    x_motivo: str
    dh_recbto: datetime
    t_med: Optional[int] = None

class SefazAutorizacaoResponse(BaseModel):
    c_stat: int
    x_motivo: str
    protocolo: Optional[str] = None
    chave: Optional[str] = None
    dh_recbto: Optional[datetime] = None
    numero_recibo: Optional[str] = None
