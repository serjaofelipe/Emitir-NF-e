from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

class NFeIde(BaseModel):
    natOp: str = 'VENDA DE MERCADORIA'
    serie: int = 1
    nNF: int
    dhEmi: Optional[datetime] = None
    tpNF: int = 1
    idDest: int = 1
    cMunFG: Optional[str] = None
    tpImp: int = 1
    tpEmis: int = 1
    finNFe: int = 1
    indFinal: int = 1
    indPres: int = 1
    procEmi: int = 0

class NFeEndereco(BaseModel):
    xLgr: str
    nro: str
    xCpl: Optional[str] = None
    xBairro: str
    cMun: str
    xMun: str
    UF: str
    CEP: str
    cPais: str = '1058'
    xPais: str = 'BRASIL'
    fone: Optional[str] = None

class NFeDest(BaseModel):
    cnpj_cpf: Optional[str] = None
    id_estrangeiro: Optional[str] = None
    xNome: str
    indIEDest: int = 9
    IE: Optional[str] = None
    email: Optional[str] = None
    endereco: Optional[NFeEndereco] = None

    @model_validator(mode='after')
    def validar_documento(self) -> 'NFeDest':
        if not self.cnpj_cpf and not self.id_estrangeiro:
            raise ValueError('cnpj_cpf ou id_estrangeiro deve ser preenchido')
        return self

class NFeICMS(BaseModel):
    orig: int = 0
    CST: str = '00'
    modBC: int = 3
    vBC: float = 0.0
    pICMS: float = 0.0
    vICMS: float = 0.0
    CSOSN: Optional[str] = None

class NFePIS(BaseModel):
    CST: str = '07'
    vBC: float = 0.0
    pPIS: float = 0.0
    vPIS: float = 0.0

class NFeCOFINS(BaseModel):
    CST: str = '07'
    vBC: float = 0.0
    pCOFINS: float = 0.0
    vCOFINS: float = 0.0

class NFeIPI(BaseModel):
    cEnq: str = '999'
    CST: str = '53'
    vBC: float = 0.0
    pIPI: float = 0.0
    vIPI: float = 0.0

class NFeImpostos(BaseModel):
    icms: NFeICMS
    pis: NFePIS
    cofins: NFeCOFINS
    ipi: Optional[NFeIPI] = None

class NFeProduto(BaseModel):
    nItem: Optional[int] = None
    cProd: str
    cEAN: str = 'SEM GTIN'
    xProd: str
    NCM: str
    CEST: Optional[str] = None
    CFOP: str
    uCom: str
    qCom: float
    vUnCom: float
    vProd: Optional[float] = None
    cEANTrib: str = 'SEM GTIN'
    uTrib: Optional[str] = None
    qTrib: Optional[float] = None
    vUnTrib: Optional[float] = None
    vFrete: float = 0.0
    vSeg: float = 0.0
    vDesc: float = 0.0
    vOutro: float = 0.0
    indTot: int = 1
    impostos: NFeImpostos
    infAdProd: Optional[str] = None

    @model_validator(mode='after')
    def calcular_valores(self) -> 'NFeProduto':
        if self.vProd is None:
            self.vProd = self.qCom * self.vUnCom
        if self.uTrib is None:
            self.uTrib = self.uCom
        if self.qTrib is None:
            self.qTrib = self.qCom
        if self.vUnTrib is None:
            self.vUnTrib = self.vUnCom
        return self

class NFeTransp(BaseModel):
    modFrete: int = 9

class NFePagamento(BaseModel):
    tPag: str = '01'
    vPag: float
    indPag: Optional[int] = None

class NFeEmissaoRequest(BaseModel):
    ide: NFeIde
    dest: NFeDest
    det: List[NFeProduto] = Field(..., min_length=1)
    transp: NFeTransp = Field(default_factory=NFeTransp)
    pag: List[NFePagamento] = Field(..., min_length=1)
    infAdFisco: Optional[str] = None
    infCpl: Optional[str] = None

class NFeResponse(BaseModel):
    chave_acesso: str
    numero: int
    serie: int
    status_sefaz: int
    motivo: str
    protocolo: Optional[str] = None
    xml_url: Optional[str] = None
    danfe_url: Optional[str] = None
    data_emissao: datetime

class NFeListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chave_acesso: str
    numero: int
    serie: int
    dest_nome: Optional[str]
    valor_total: float
    status_sefaz: Optional[int]
    protocolo: Optional[str]
    cancelada: bool
    data_emissao: datetime
