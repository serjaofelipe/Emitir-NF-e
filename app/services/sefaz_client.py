import os
import tempfile
import httpx
from lxml import etree
from app.core.config import SEFAZ_WEBSERVICES

UF_TO_IBGE = {
    'AC': '12', 'AL': '27', 'AM': '13', 'AP': '16', 'BA': '29', 'CE': '23', 'DF': '53',
    'ES': '32', 'GO': '52', 'MA': '21', 'MG': '31', 'MS': '50', 'MT': '51', 'PA': '15',
    'PB': '25', 'PE': '26', 'PI': '22', 'PR': '41', 'RJ': '33', 'RN': '24', 'RO': '11',
    'RR': '14', 'RS': '43', 'SC': '42', 'SE': '28', 'SP': '35', 'TO': '17'
}

class SefazClient:
    def __init__(self, uf: str, tp_amb: int, cert_pem: bytes, key_pem: bytes):
        self.uf = uf
        self.tp_amb = tp_amb
        self.cuf = UF_TO_IBGE.get(uf, '35')
        
        uf_config = SEFAZ_WEBSERVICES.get(uf)
        if not uf_config:
            raise ValueError(f"UF '{uf}' não suportada.")
        ambiente_key = 'homologacao' if tp_amb == 2 else 'producao'
        self.urls = uf_config[ambiente_key]
            
        fd_cert, self.cert_file = tempfile.mkstemp()
        with os.fdopen(fd_cert, 'wb') as f:
            f.write(cert_pem)
            
        fd_key, self.key_file = tempfile.mkstemp()
        with os.fdopen(fd_key, 'wb') as f:
            f.write(key_pem)
            
        self.client = httpx.AsyncClient(cert=(self.cert_file, self.key_file))

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
        await self.client.aclose()

    def cleanup(self):
        if os.path.exists(self.cert_file):
            os.remove(self.cert_file)
        if os.path.exists(self.key_file):
            os.remove(self.key_file)

    async def check_status(self) -> dict:
        url = self.urls.get('NFeStatusServico4', '').replace('?wsdl', '')
        
        envelope = f"""<soap12:Envelope xmlns:soap12="http://www.w3.org/2003/05/soap-envelope">
  <soap12:Body>
    <nfeStatusServicoNF xmlns="http://www.portalfiscal.inf.br/nfe/wsdl/NFeStatusServico4">
      <nfeDadosMsg>
        <consStatServ xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
          <tpAmb>{self.tp_amb}</tpAmb>
          <cUF>{self.cuf}</cUF>
          <xServ>STATUS</xServ>
        </consStatServ>
      </nfeDadosMsg>
    </nfeStatusServicoNF>
  </soap12:Body>
</soap12:Envelope>"""
        
        response = await self.client.post(
            url,
            content=envelope.encode('utf-8'),
            headers={'Content-Type': 'application/soap+xml; charset=utf-8'}
        )
        
        root = etree.fromstring(response.content)
        NSMAP = {'nfe': 'http://www.portalfiscal.inf.br/nfe'}
        ret = root.find('.//nfe:retConsStatServ', namespaces=NSMAP)
        
        if ret is not None:
            cStat = ret.find('nfe:cStat', namespaces=NSMAP).text if ret.find('nfe:cStat', namespaces=NSMAP) is not None else ''
            xMotivo = ret.find('nfe:xMotivo', namespaces=NSMAP).text if ret.find('nfe:xMotivo', namespaces=NSMAP) is not None else ''
            dhRecbto = ret.find('nfe:dhRecbto', namespaces=NSMAP).text if ret.find('nfe:dhRecbto', namespaces=NSMAP) is not None else ''
            return {'cStat': cStat, 'xMotivo': xMotivo, 'dhRecbto': dhRecbto}
        return {}

    async def autorizar_nfe(self, xml_nfe_assinado: str) -> dict:
        url = self.urls.get('NFeAutorizacao4', '').replace('?wsdl', '')
        import random
        id_lote = str(random.randint(1, 999999999999999))
        
        xml_inner = xml_nfe_assinado
        if xml_inner.startswith('<?xml'):
            xml_inner = xml_inner.split('?>', 1)[1].strip()
            
        envelope = f"""<soap12:Envelope xmlns:soap12="http://www.w3.org/2003/05/soap-envelope">
  <soap12:Body>
    <nfeAutorizacaoLote xmlns="http://www.portalfiscal.inf.br/nfe/wsdl/NFeAutorizacao4">
      <nfeDadosMsg>
        <enviNFe xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
          <idLote>{id_lote}</idLote>
          <indSinc>1</indSinc>
          {xml_inner}
        </enviNFe>
      </nfeDadosMsg>
    </nfeAutorizacaoLote>
  </soap12:Body>
</soap12:Envelope>"""

        response = await self.client.post(
            url,
            content=envelope.encode('utf-8'),
            headers={'Content-Type': 'application/soap+xml; charset=utf-8'}
        )
        
        root = etree.fromstring(response.content)
        NSMAP = {'nfe': 'http://www.portalfiscal.inf.br/nfe'}
        
        ret_envi = root.find('.//nfe:retEnviNFe', namespaces=NSMAP)
        if ret_envi is None:
            return {'status': 'erro', 'motivo': 'Resposta inválida'}
            
        prot = ret_envi.find('.//nfe:protNFe/nfe:infProt', namespaces=NSMAP)
        if prot is None:
            cStat = ret_envi.find('nfe:cStat', namespaces=NSMAP).text
            xMotivo = ret_envi.find('nfe:xMotivo', namespaces=NSMAP).text
            return {'status': 'erro', 'motivo': xMotivo, 'cStat': cStat}
            
        cStat = prot.find('nfe:cStat', namespaces=NSMAP).text
        xMotivo = prot.find('nfe:xMotivo', namespaces=NSMAP).text
        nProt = prot.find('nfe:nProt', namespaces=NSMAP).text if prot.find('nfe:nProt', namespaces=NSMAP) is not None else ''
        dhRecbto = prot.find('nfe:dhRecbto', namespaces=NSMAP).text
        chNFe = prot.find('nfe:chNFe', namespaces=NSMAP).text
        
        xml_proc = None
        if cStat == '100':
            protNFe_xml = etree.tostring(ret_envi.find('.//nfe:protNFe', namespaces=NSMAP), encoding='unicode')
            xml_proc = f"""<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
  {xml_inner}
  {protNFe_xml}
</nfeProc>"""
            
        return {
            'status': 'autorizado' if cStat == '100' else 'rejeitado',
            'cStat': cStat,
            'motivo': xMotivo,
            'protocolo': nProt,
            'chave': chNFe,
            'xml_proc': xml_proc
        }

    async def consultar_recibo(self, numero_recibo: str) -> dict:
        url = self.urls.get('NFeRetAutorizacao4', '').replace('?wsdl', '')
        envelope = f"""<soap12:Envelope xmlns:soap12="http://www.w3.org/2003/05/soap-envelope">
  <soap12:Body>
    <nfeRetAutorizacaoLote xmlns="http://www.portalfiscal.inf.br/nfe/wsdl/NFeRetAutorizacao4">
      <nfeDadosMsg>
        <consReciNFe xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
          <tpAmb>{self.tp_amb}</tpAmb>
          <nRec>{numero_recibo}</nRec>
        </consReciNFe>
      </nfeDadosMsg>
    </nfeRetAutorizacaoLote>
  </soap12:Body>
</soap12:Envelope>"""

        response = await self.client.post(
            url,
            content=envelope.encode('utf-8'),
            headers={'Content-Type': 'application/soap+xml; charset=utf-8'}
        )
        
        root = etree.fromstring(response.content)
        NSMAP = {'nfe': 'http://www.portalfiscal.inf.br/nfe'}
        
        prot = root.find('.//nfe:protNFe/nfe:infProt', namespaces=NSMAP)
        if prot is None:
            cStat = root.find('.//nfe:cStat', namespaces=NSMAP)
            return {'status': 'erro', 'motivo': 'Protocolo não encontrado'}
            
        cStat = prot.find('nfe:cStat', namespaces=NSMAP).text
        xMotivo = prot.find('nfe:xMotivo', namespaces=NSMAP).text
        nProt = prot.find('nfe:nProt', namespaces=NSMAP).text if prot.find('nfe:nProt', namespaces=NSMAP) is not None else ''
        chNFe = prot.find('nfe:chNFe', namespaces=NSMAP).text
        
        return {
            'status': 'autorizado' if cStat == '100' else 'rejeitado',
            'cStat': cStat,
            'motivo': xMotivo,
            'protocolo': nProt,
            'chave': chNFe
        }
