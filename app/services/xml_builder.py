import datetime
import random
from lxml import etree
from app.core.config import get_settings

UF_TO_IBGE = {
    'AC': '12', 'AL': '27', 'AM': '13', 'AP': '16', 'BA': '29', 'CE': '23', 'DF': '53',
    'ES': '32', 'GO': '52', 'MA': '21', 'MG': '31', 'MS': '50', 'MT': '51', 'PA': '15',
    'PB': '25', 'PE': '26', 'PI': '22', 'PR': '41', 'RJ': '33', 'RN': '24', 'RO': '11',
    'RR': '14', 'RS': '43', 'SC': '42', 'SE': '28', 'SP': '35', 'TO': '17'
}

def calcular_digito_verificador(chave_43: str) -> str:
    pesos = [2, 3, 4, 5, 6, 7, 8, 9]
    soma = 0
    peso_idx = 0
    for char in reversed(chave_43):
        soma += int(char) * pesos[peso_idx]
        peso_idx = (peso_idx + 1) % 8
    
    resto = soma % 11
    if resto < 2:
        return '0'
    return str(11 - resto)

def gerar_chave_acesso(cuf: str, aamm: str, cnpj: str, mod: str, serie: str, nnf: str, tp_emis: str, cnf: str) -> str:
    chave_43 = f"{cuf}{aamm}{cnpj.zfill(14)}{mod}{serie.zfill(3)}{nnf.zfill(9)}{tp_emis}{cnf.zfill(8)}"
    if len(chave_43) != 43:
        raise ValueError(f"Chave 43 inválida: {chave_43}")
    dv = calcular_digito_verificador(chave_43)
    return chave_43 + dv

def build_nfe_xml(data, tenant) -> str:
    settings = get_settings()
    cuf = UF_TO_IBGE.get(tenant.uf, '35')
    dh_emi = data.ide.dhEmi if data.ide.dhEmi else datetime.datetime.now(datetime.timezone.utc)
    aamm = dh_emi.strftime('%y%m')
    cnpj = ''.join(filter(str.isdigit, tenant.cnpj))
    mod = '55'
    serie = str(data.ide.serie)
    nnf = str(data.ide.nNF)
    tp_emis = str(data.ide.tpEmis)
    cnf = str(random.randint(10000000, 99999999))
    
    chave_44 = gerar_chave_acesso(cuf, aamm, cnpj, mod, serie, nnf, tp_emis, cnf)
    
    NSMAP = {None: 'http://www.portalfiscal.inf.br/nfe'}
    nfe = etree.Element('NFe', nsmap=NSMAP)
    infNFe = etree.SubElement(nfe, 'infNFe', versao="4.00", Id=f"NFe{chave_44}")
    
    ide = etree.SubElement(infNFe, 'ide')
    etree.SubElement(ide, 'cUF').text = cuf
    etree.SubElement(ide, 'cNF').text = cnf
    etree.SubElement(ide, 'natOp').text = data.ide.natOp
    etree.SubElement(ide, 'mod').text = mod
    etree.SubElement(ide, 'serie').text = serie
    etree.SubElement(ide, 'nNF').text = nnf
    etree.SubElement(ide, 'dhEmi').text = dh_emi.astimezone().replace(microsecond=0).isoformat()
    etree.SubElement(ide, 'tpNF').text = str(data.ide.tpNF)
    etree.SubElement(ide, 'idDest').text = str(data.ide.idDest)
    etree.SubElement(ide, 'cMunFG').text = ''.join(filter(str.isdigit, tenant.cod_municipio))
    etree.SubElement(ide, 'tpImp').text = '1'
    etree.SubElement(ide, 'tpEmis').text = tp_emis
    etree.SubElement(ide, 'cDV').text = chave_44[-1]
    etree.SubElement(ide, 'tpAmb').text = str(settings.SEFAZ_AMBIENTE)
    etree.SubElement(ide, 'finNFe').text = str(data.ide.finNFe)
    etree.SubElement(ide, 'indFinal').text = str(data.ide.indFinal)
    etree.SubElement(ide, 'indPres').text = str(data.ide.indPres)
    etree.SubElement(ide, 'procEmi').text = '0'
    etree.SubElement(ide, 'verProc').text = '1.0.0'
    
    emit = etree.SubElement(infNFe, 'emit')
    etree.SubElement(emit, 'CNPJ').text = cnpj
    etree.SubElement(emit, 'xNome').text = tenant.razao_social
    if getattr(tenant, 'nome_fantasia', None):
        etree.SubElement(emit, 'xFant').text = tenant.nome_fantasia
    
    enderEmit = etree.SubElement(emit, 'enderEmit')
    etree.SubElement(enderEmit, 'xLgr').text = tenant.logradouro
    etree.SubElement(enderEmit, 'nro').text = tenant.numero
    if getattr(tenant, 'complemento', None):
        etree.SubElement(enderEmit, 'xCpl').text = tenant.complemento
    etree.SubElement(enderEmit, 'xBairro').text = tenant.bairro
    etree.SubElement(enderEmit, 'cMun').text = ''.join(filter(str.isdigit, tenant.cod_municipio))
    etree.SubElement(enderEmit, 'xMun').text = tenant.nome_municipio
    etree.SubElement(enderEmit, 'UF').text = tenant.uf
    etree.SubElement(enderEmit, 'CEP').text = ''.join(filter(str.isdigit, tenant.cep))
    etree.SubElement(enderEmit, 'cPais').text = '1058'
    etree.SubElement(enderEmit, 'xPais').text = 'BRASIL'
    if getattr(tenant, 'telefone', None):
        etree.SubElement(enderEmit, 'fone').text = ''.join(filter(str.isdigit, tenant.telefone))
    
    etree.SubElement(emit, 'IE').text = 'ISENTO' if tenant.inscricao_estadual.upper() == 'ISENTO' else ''.join(filter(str.isdigit, tenant.inscricao_estadual))
    etree.SubElement(emit, 'CRT').text = str(tenant.crt)
    
    dest = etree.SubElement(infNFe, 'dest')
    doc_dest = ''.join(filter(str.isdigit, data.dest.cnpj_cpf)) if data.dest.cnpj_cpf else ''
    if getattr(data.dest, 'id_estrangeiro', None):
        etree.SubElement(dest, 'idEstrangeiro').text = data.dest.id_estrangeiro
    elif len(doc_dest) == 14:
        etree.SubElement(dest, 'CNPJ').text = doc_dest
    elif len(doc_dest) == 11:
        etree.SubElement(dest, 'CPF').text = doc_dest
        
    etree.SubElement(dest, 'xNome').text = data.dest.xNome
    
    if data.dest.endereco:
        enderDest = etree.SubElement(dest, 'enderDest')
        etree.SubElement(enderDest, 'xLgr').text = data.dest.endereco.xLgr
        etree.SubElement(enderDest, 'nro').text = data.dest.endereco.nro
        if getattr(data.dest.endereco, 'xCpl', None):
            etree.SubElement(enderDest, 'xCpl').text = data.dest.endereco.xCpl
        etree.SubElement(enderDest, 'xBairro').text = data.dest.endereco.xBairro
        etree.SubElement(enderDest, 'cMun').text = ''.join(filter(str.isdigit, data.dest.endereco.cMun))
        etree.SubElement(enderDest, 'xMun').text = data.dest.endereco.xMun
        etree.SubElement(enderDest, 'UF').text = data.dest.endereco.UF
        etree.SubElement(enderDest, 'CEP').text = ''.join(filter(str.isdigit, data.dest.endereco.CEP))
        if getattr(data.dest.endereco, 'cPais', None):
            etree.SubElement(enderDest, 'cPais').text = data.dest.endereco.cPais
            etree.SubElement(enderDest, 'xPais').text = data.dest.endereco.xPais or ''
        else:
            etree.SubElement(enderDest, 'cPais').text = '1058'
            etree.SubElement(enderDest, 'xPais').text = 'BRASIL'
    
    etree.SubElement(dest, 'indIEDest').text = str(data.dest.indIEDest)
    if data.dest.IE:
        etree.SubElement(dest, 'IE').text = ''.join(filter(str.isdigit, data.dest.IE))
    if data.dest.email:
        etree.SubElement(dest, 'email').text = data.dest.email

    for idx, item in enumerate(data.det, 1):
        det = etree.SubElement(infNFe, 'det', nItem=str(idx))
        prod = etree.SubElement(det, 'prod')
        etree.SubElement(prod, 'cProd').text = item.cProd
        etree.SubElement(prod, 'cEAN').text = item.cEAN or 'SEM GTIN'
        etree.SubElement(prod, 'xProd').text = item.xProd
        etree.SubElement(prod, 'NCM').text = ''.join(filter(str.isdigit, item.NCM))
        etree.SubElement(prod, 'CFOP').text = ''.join(filter(str.isdigit, item.CFOP))
        etree.SubElement(prod, 'uCom').text = item.uCom
        etree.SubElement(prod, 'qCom').text = f"{item.qCom:.4f}"
        etree.SubElement(prod, 'vUnCom').text = f"{item.vUnCom:.10f}"
        etree.SubElement(prod, 'vProd').text = f"{item.vProd:.2f}"
        etree.SubElement(prod, 'cEANTrib').text = item.cEANTrib or 'SEM GTIN'
        etree.SubElement(prod, 'uTrib').text = item.uTrib or item.uCom
        etree.SubElement(prod, 'qTrib').text = f"{item.qTrib or item.qCom:.4f}"
        etree.SubElement(prod, 'vUnTrib').text = f"{item.vUnTrib or item.vUnCom:.10f}"
        if getattr(item, 'vFrete', None):
            etree.SubElement(prod, 'vFrete').text = f"{item.vFrete:.2f}"
        if getattr(item, 'vSeg', None):
            etree.SubElement(prod, 'vSeg').text = f"{item.vSeg:.2f}"
        if getattr(item, 'vDesc', None):
            etree.SubElement(prod, 'vDesc').text = f"{item.vDesc:.2f}"
        if getattr(item, 'vOutro', None):
            etree.SubElement(prod, 'vOutro').text = f"{item.vOutro:.2f}"
        etree.SubElement(prod, 'indTot').text = str(item.indTot)
        
        imposto = etree.SubElement(det, 'imposto')
        icms = etree.SubElement(imposto, 'ICMS')
        
        is_simples = tenant.crt in (1, 2)
        
        if is_simples:
            csosn = item.impostos.icms.CSOSN
            if csosn in ('102', '103', '300', '400'):
                icms_sn = etree.SubElement(icms, 'ICMSSN102')
                etree.SubElement(icms_sn, 'orig').text = str(item.impostos.icms.orig)
                etree.SubElement(icms_sn, 'CSOSN').text = csosn
            else:
                icms_sn = etree.SubElement(icms, 'ICMSSN900')
                etree.SubElement(icms_sn, 'orig').text = str(item.impostos.icms.orig)
                etree.SubElement(icms_sn, 'CSOSN').text = csosn
        else:
            cst = item.impostos.icms.CST
            if cst == '00':
                icms_n = etree.SubElement(icms, 'ICMS00')
                etree.SubElement(icms_n, 'orig').text = str(item.impostos.icms.orig)
                etree.SubElement(icms_n, 'CST').text = cst
                etree.SubElement(icms_n, 'modBC').text = str(item.impostos.icms.modBC)
                etree.SubElement(icms_n, 'vBC').text = f"{item.impostos.icms.vBC:.2f}"
                etree.SubElement(icms_n, 'pICMS').text = f"{item.impostos.icms.pICMS:.2f}"
                etree.SubElement(icms_n, 'vICMS').text = f"{item.impostos.icms.vICMS:.2f}"
            elif cst in ('40', '41', '50'):
                icms_n = etree.SubElement(icms, 'ICMS40')
                etree.SubElement(icms_n, 'orig').text = str(item.impostos.icms.orig)
                etree.SubElement(icms_n, 'CST').text = cst
            elif cst == '60':
                icms_n = etree.SubElement(icms, 'ICMS60')
                etree.SubElement(icms_n, 'orig').text = str(item.impostos.icms.orig)
                etree.SubElement(icms_n, 'CST').text = cst
            else:
                icms_n = etree.SubElement(icms, 'ICMS90')
                etree.SubElement(icms_n, 'orig').text = str(item.impostos.icms.orig)
                etree.SubElement(icms_n, 'CST').text = cst
        
        if getattr(item.impostos, 'pis', None):
            pis = etree.SubElement(imposto, 'PIS')
            pis_cst = item.impostos.pis.CST
            if pis_cst in ('04', '05', '06', '07', '08', '09'):
                pis_nt = etree.SubElement(pis, 'PISNT')
                etree.SubElement(pis_nt, 'CST').text = pis_cst
            elif pis_cst in ('01', '02'):
                pis_aliq = etree.SubElement(pis, 'PISAliq')
                etree.SubElement(pis_aliq, 'CST').text = pis_cst
                etree.SubElement(pis_aliq, 'vBC').text = f"{item.impostos.pis.vBC:.2f}"
                etree.SubElement(pis_aliq, 'pPIS').text = f"{item.impostos.pis.pPIS:.2f}"
                etree.SubElement(pis_aliq, 'vPIS').text = f"{item.impostos.pis.vPIS:.2f}"
            else:
                pis_outr = etree.SubElement(pis, 'PISOutr')
                etree.SubElement(pis_outr, 'CST').text = pis_cst
        
        if getattr(item.impostos, 'cofins', None):
            cofins = etree.SubElement(imposto, 'COFINS')
            cofins_cst = item.impostos.cofins.CST
            if cofins_cst in ('04', '05', '06', '07', '08', '09'):
                cofins_nt = etree.SubElement(cofins, 'COFINSNT')
                etree.SubElement(cofins_nt, 'CST').text = cofins_cst
            elif cofins_cst in ('01', '02'):
                cofins_aliq = etree.SubElement(cofins, 'COFINSAliq')
                etree.SubElement(cofins_aliq, 'CST').text = cofins_cst
                etree.SubElement(cofins_aliq, 'vBC').text = f"{item.impostos.cofins.vBC:.2f}"
                etree.SubElement(cofins_aliq, 'pCOFINS').text = f"{item.impostos.cofins.pCOFINS:.2f}"
                etree.SubElement(cofins_aliq, 'vCOFINS').text = f"{item.impostos.cofins.vCOFINS:.2f}"
            else:
                cofins_outr = etree.SubElement(cofins, 'COFINSOutr')
                etree.SubElement(cofins_outr, 'CST').text = cofins_cst
    
    total = etree.SubElement(infNFe, 'total')
    icms_tot = etree.SubElement(total, 'ICMSTot')
    v_bc_total = sum(i.impostos.icms.vBC for i in data.det if hasattr(i.impostos.icms, 'vBC') and i.impostos.icms.vBC)
    v_icms_total = sum(i.impostos.icms.vICMS for i in data.det if hasattr(i.impostos.icms, 'vICMS') and i.impostos.icms.vICMS)
    v_prod_total = sum(i.vProd for i in data.det)
    v_frete_total = sum(i.vFrete for i in data.det if getattr(i, 'vFrete', None))
    v_seg_total = sum(i.vSeg for i in data.det if getattr(i, 'vSeg', None))
    v_desc_total = sum(i.vDesc for i in data.det if getattr(i, 'vDesc', None))
    v_outro_total = sum(i.vOutro for i in data.det if getattr(i, 'vOutro', None))
    
    v_nf_total = v_prod_total - v_desc_total + v_frete_total + v_seg_total + v_outro_total # ICMS já está embutido no valor do produto (imposto por dentro)
    
    etree.SubElement(icms_tot, 'vBC').text = f"{v_bc_total:.2f}"
    etree.SubElement(icms_tot, 'vICMS').text = f"{v_icms_total:.2f}"
    etree.SubElement(icms_tot, 'vICMSDeson').text = "0.00"
    etree.SubElement(icms_tot, 'vFCPUFDest').text = "0.00"
    etree.SubElement(icms_tot, 'vICMSUFDest').text = "0.00"
    etree.SubElement(icms_tot, 'vICMSUFRemet').text = "0.00"
    etree.SubElement(icms_tot, 'vFCP').text = "0.00"
    etree.SubElement(icms_tot, 'vBCST').text = "0.00"
    etree.SubElement(icms_tot, 'vST').text = "0.00"
    etree.SubElement(icms_tot, 'vFCPST').text = "0.00"
    etree.SubElement(icms_tot, 'vFCPSTRet').text = "0.00"
    etree.SubElement(icms_tot, 'vProd').text = f"{v_prod_total:.2f}"
    etree.SubElement(icms_tot, 'vFrete').text = f"{v_frete_total:.2f}"
    etree.SubElement(icms_tot, 'vSeg').text = f"{v_seg_total:.2f}"
    etree.SubElement(icms_tot, 'vDesc').text = f"{v_desc_total:.2f}"
    etree.SubElement(icms_tot, 'vII').text = "0.00"
    etree.SubElement(icms_tot, 'vIPI').text = "0.00"
    etree.SubElement(icms_tot, 'vIPIDevol').text = "0.00"
    
    v_pis_total = sum(i.impostos.pis.vPIS for i in data.det if getattr(i.impostos, 'pis', None) and getattr(i.impostos.pis, 'vPIS', None))
    v_cofins_total = sum(i.impostos.cofins.vCOFINS for i in data.det if getattr(i.impostos, 'cofins', None) and getattr(i.impostos.cofins, 'vCOFINS', None))
    
    etree.SubElement(icms_tot, 'vPIS').text = f"{v_pis_total:.2f}"
    etree.SubElement(icms_tot, 'vCOFINS').text = f"{v_cofins_total:.2f}"
    etree.SubElement(icms_tot, 'vOutro').text = f"{v_outro_total:.2f}"
    etree.SubElement(icms_tot, 'vNF').text = f"{v_nf_total:.2f}"
    
    transp = etree.SubElement(infNFe, 'transp')
    etree.SubElement(transp, 'modFrete').text = str(data.transp.modFrete)
    
    pag = etree.SubElement(infNFe, 'pag')
    for pagamento in data.pag:
        detPag = etree.SubElement(pag, 'detPag')
        if getattr(pagamento, 'indPag', None) is not None:
            etree.SubElement(detPag, 'indPag').text = str(pagamento.indPag)
        etree.SubElement(detPag, 'tPag').text = pagamento.tPag
        etree.SubElement(detPag, 'vPag').text = f"{pagamento.vPag:.2f}"
    
    if getattr(data, 'infAdFisco', None) or getattr(data, 'infCpl', None):
        infAdic = etree.SubElement(infNFe, 'infAdic')
        if getattr(data, 'infAdFisco', None):
            etree.SubElement(infAdic, 'infAdFisco').text = data.infAdFisco
        if getattr(data, 'infCpl', None):
            etree.SubElement(infAdic, 'infCpl').text = data.infCpl

    return etree.tostring(nfe, encoding='utf-8', xml_declaration=False).decode('utf-8')
