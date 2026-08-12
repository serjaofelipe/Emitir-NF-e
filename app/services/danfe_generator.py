import io
from lxml import etree
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib.colors import black, white, HexColor
from reportlab.pdfgen import canvas
from reportlab.graphics.barcode import code128


def _find_text(element, path: str, nsmap: dict, default: str = '') -> str:
    """Busca texto em um elemento XML com namespace."""
    el = element.find(path, namespaces=nsmap)
    return el.text if el is not None and el.text else default


def _format_cnpj(cnpj: str) -> str:
    if len(cnpj) == 14:
        return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"
    return cnpj


def _format_cpf(cpf: str) -> str:
    if len(cpf) == 11:
        return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"
    return cpf


def _format_currency(value: str) -> str:
    try:
        v = float(value)
        formatted = f"{v:,.2f}"
        # Converter para formato BR: 1,234.56 -> 1.234,56
        parts = formatted.split('.')
        integer_part = parts[0].replace(',', '.')
        return f"{integer_part},{parts[1]}"
    except (ValueError, TypeError):
        return value


def _format_chave(chave: str) -> str:
    return ' '.join(chave[i:i+4] for i in range(0, len(chave), 4))


def _draw_box(c, x, y, w, h, label='', label_size=5):
    """Desenha um retângulo com label opcional no canto superior."""
    c.rect(x, y, w, h)
    if label:
        c.setFont('Helvetica', label_size)
        c.drawString(x + 1*mm, y + h - 3*mm, label)


def generate_danfe_pdf(xml_proc: str) -> bytes:
    """Gera o PDF do DANFE a partir do XML nfeProc autorizado."""
    root = etree.fromstring(xml_proc.encode('utf-8'))
    ns = {'nfe': 'http://www.portalfiscal.inf.br/nfe'}

    infNFe = root.find('.//nfe:infNFe', namespaces=ns)
    ide = infNFe.find('nfe:ide', namespaces=ns)
    emit = infNFe.find('nfe:emit', namespaces=ns)
    dest = infNFe.find('nfe:dest', namespaces=ns)
    enderEmit = emit.find('nfe:enderEmit', namespaces=ns)
    enderDest = dest.find('nfe:enderDest', namespaces=ns) if dest is not None else None
    total = infNFe.find('.//nfe:ICMSTot', namespaces=ns)
    transp = infNFe.find('nfe:transp', namespaces=ns)
    infAdic = infNFe.find('nfe:infAdic', namespaces=ns)
    protNFe = root.find('.//nfe:infProt', namespaces=ns)
    det_list = infNFe.findall('nfe:det', namespaces=ns)
    pag = infNFe.find('nfe:pag', namespaces=ns)

    chave = infNFe.get('Id', '')[3:]  # Remove 'NFe'
    nNF = _find_text(ide, 'nfe:nNF', ns)
    serie = _find_text(ide, 'nfe:serie', ns)
    tpNF = _find_text(ide, 'nfe:tpNF', ns)
    natOp = _find_text(ide, 'nfe:natOp', ns)
    dhEmi = _find_text(ide, 'nfe:dhEmi', ns)
    nProt = _find_text(protNFe, 'nfe:nProt', ns) if protNFe is not None else ''
    dhRecbto = _find_text(protNFe, 'nfe:dhRecbto', ns) if protNFe is not None else ''

    # Create PDF
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=A4)
    width, height = A4  # 595.27, 841.89 points
    margin = 0.5 * cm
    usable_w = width - 2 * margin
    y_cursor = height - margin

    c.setLineWidth(0.4)
    GRAY_BG = HexColor('#F5F5F5')
    DARK = HexColor('#333333')

    # ===== CABEÇALHO PRINCIPAL =====
    header_h = 3.8 * cm
    header_y = y_cursor - header_h

    # Box emitente (esquerda)
    emit_w = usable_w * 0.38
    c.rect(margin, header_y, emit_w, header_h)

    emit_cnpj = _find_text(emit, 'nfe:CNPJ', ns)
    emit_nome = _find_text(emit, 'nfe:xNome', ns)
    emit_fant = _find_text(emit, 'nfe:xFant', ns)
    emit_lgr = _find_text(enderEmit, 'nfe:xLgr', ns)
    emit_nro = _find_text(enderEmit, 'nfe:nro', ns)
    emit_bairro = _find_text(enderEmit, 'nfe:xBairro', ns)
    emit_mun = _find_text(enderEmit, 'nfe:xMun', ns)
    emit_uf = _find_text(enderEmit, 'nfe:UF', ns)
    emit_cep = _find_text(enderEmit, 'nfe:CEP', ns)
    emit_fone = _find_text(enderEmit, 'nfe:fone', ns)
    emit_ie = _find_text(emit, 'nfe:IE', ns)

    ty = header_y + header_h - 4 * mm
    c.setFont('Helvetica-Bold', 9)
    c.drawString(margin + 2*mm, ty, emit_nome[:50])
    ty -= 3.5 * mm
    if emit_fant:
        c.setFont('Helvetica', 7)
        c.drawString(margin + 2*mm, ty, emit_fant[:50])
        ty -= 3 * mm
    c.setFont('Helvetica', 6.5)
    c.drawString(margin + 2*mm, ty, f"{emit_lgr}, {emit_nro} - {emit_bairro}")
    ty -= 3 * mm
    c.drawString(margin + 2*mm, ty, f"{emit_mun} - {emit_uf}  CEP: {emit_cep}")
    ty -= 3 * mm
    c.drawString(margin + 2*mm, ty, f"CNPJ: {_format_cnpj(emit_cnpj)}  IE: {emit_ie}")
    if emit_fone:
        ty -= 3 * mm
        c.drawString(margin + 2*mm, ty, f"Fone: {emit_fone}")

    # Box DANFE (centro)
    danfe_x = margin + emit_w
    danfe_w = usable_w * 0.24
    c.rect(danfe_x, header_y, danfe_w, header_h)

    c.setFont('Helvetica-Bold', 14)
    c.drawCentredString(danfe_x + danfe_w/2, header_y + header_h - 5*mm, 'DANFE')
    c.setFont('Helvetica', 5.5)
    c.drawCentredString(danfe_x + danfe_w/2, header_y + header_h - 8.5*mm, 'DOCUMENTO AUXILIAR DA')
    c.drawCentredString(danfe_x + danfe_w/2, header_y + header_h - 11*mm, 'NOTA FISCAL ELETR\323NICA')

    # Entrada/Saída
    tipo_label = 'ENTRADA' if tpNF == '0' else 'SA\315DA'
    es_box_size = 6 * mm
    es_x = danfe_x + danfe_w/2 - es_box_size/2
    es_y = header_y + header_h - 18*mm
    c.rect(es_x, es_y, es_box_size, es_box_size)
    c.setFont('Helvetica-Bold', 10)
    c.drawCentredString(es_x + es_box_size/2, es_y + 1.5*mm, '0' if tpNF == '0' else '1')
    c.setFont('Helvetica', 5.5)
    c.drawCentredString(danfe_x + danfe_w/2, es_y - 2*mm, tipo_label)

    # Número e Série
    c.setFont('Helvetica', 6)
    c.drawCentredString(danfe_x + danfe_w/2, header_y + 8*mm, f"N\272 {nNF.zfill(9)}")
    c.drawCentredString(danfe_x + danfe_w/2, header_y + 5*mm, f"S\311RIE {serie}")
    c.drawCentredString(danfe_x + danfe_w/2, header_y + 2*mm, f"FOLHA 1/1")

    # Box código de barras e chave (direita)
    barcode_x = danfe_x + danfe_w
    barcode_w = usable_w - emit_w - danfe_w
    c.rect(barcode_x, header_y, barcode_w, header_h)

    if chave:
        try:
            barcode_obj = code128.Code128(chave, barHeight=1.0*cm, barWidth=0.65)
            # Centraliza o barcode
            bc_width = barcode_obj.width
            bc_x = barcode_x + (barcode_w - bc_width) / 2
            barcode_obj.drawOn(c, bc_x, header_y + header_h - 1.5*cm)
        except Exception:
            pass
        c.setFont('Helvetica-Bold', 6)
        c.drawCentredString(barcode_x + barcode_w/2, header_y + header_h - 1.85*cm, _format_chave(chave))

    # Protocolo
    if nProt:
        c.setFont('Helvetica', 5.5)
        c.drawString(barcode_x + 2*mm, header_y + 5*mm, 'PROTOCOLO DE AUTORIZA\307\303O')
        c.setFont('Helvetica-Bold', 7)
        data_prot = dhRecbto[:19].replace('T', ' ') if dhRecbto else ''
        c.drawString(barcode_x + 2*mm, header_y + 2*mm, f"{nProt} - {data_prot}")

    y_cursor = header_y

    # ===== NATUREZA DA OPERAÇÃO =====
    row_h = 0.9 * cm
    c.rect(margin, y_cursor - row_h, usable_w * 0.7, row_h)
    c.setFont('Helvetica', 5)
    c.drawString(margin + 1*mm, y_cursor - 3*mm, 'NATUREZA DA OPERA\307\303O')
    c.setFont('Helvetica-Bold', 8)
    c.drawString(margin + 1*mm, y_cursor - row_h + 2*mm, natOp)

    # Chave de Acesso
    c.rect(margin + usable_w * 0.7, y_cursor - row_h, usable_w * 0.3, row_h)
    c.setFont('Helvetica', 5)
    c.drawString(margin + usable_w * 0.7 + 1*mm, y_cursor - 3*mm, 'CHAVE DE ACESSO')
    c.setFont('Helvetica', 5.5)
    c.drawString(margin + usable_w * 0.7 + 1*mm, y_cursor - row_h + 2*mm, _format_chave(chave))

    y_cursor -= row_h

    # ===== DESTINATÁRIO =====
    dest_h = 1.8 * cm
    c.setFont('Helvetica-Bold', 6)
    c.setFillColor(GRAY_BG)
    c.rect(margin, y_cursor - 4*mm, usable_w, 4*mm, fill=1)
    c.setFillColor(black)
    c.drawString(margin + 1*mm, y_cursor - 3.2*mm, 'DESTINAT\301RIO / REMETENTE')
    y_cursor -= 4*mm

    # Row 1: Nome, CNPJ/CPF, Data Emissão
    r1_h = 0.9 * cm
    w1 = usable_w * 0.55
    w2 = usable_w * 0.25
    w3 = usable_w * 0.20

    dest_cnpj = _find_text(dest, 'nfe:CNPJ', ns) if dest is not None else ''
    dest_cpf = _find_text(dest, 'nfe:CPF', ns) if dest is not None else ''
    dest_nome = _find_text(dest, 'nfe:xNome', ns) if dest is not None else ''
    dest_doc = _format_cnpj(dest_cnpj) if dest_cnpj else _format_cpf(dest_cpf) if dest_cpf else ''

    _draw_box(c, margin, y_cursor - r1_h, w1, r1_h, 'NOME / RAZ\303O SOCIAL')
    c.setFont('Helvetica', 7)
    c.drawString(margin + 1*mm, y_cursor - r1_h + 2*mm, dest_nome[:60])

    _draw_box(c, margin + w1, y_cursor - r1_h, w2, r1_h, 'CNPJ/CPF')
    c.setFont('Helvetica', 7)
    c.drawString(margin + w1 + 1*mm, y_cursor - r1_h + 2*mm, dest_doc)

    _draw_box(c, margin + w1 + w2, y_cursor - r1_h, w3, r1_h, 'DATA EMISS\303O')
    c.setFont('Helvetica', 7)
    data_emi_fmt = dhEmi[:10] if dhEmi else ''
    c.drawString(margin + w1 + w2 + 1*mm, y_cursor - r1_h + 2*mm, data_emi_fmt)

    y_cursor -= r1_h

    # Row 2: Endereço, Bairro, CEP
    if enderDest is not None:
        r2_h = 0.9 * cm
        d_lgr = _find_text(enderDest, 'nfe:xLgr', ns)
        d_nro = _find_text(enderDest, 'nfe:nro', ns)
        d_bairro = _find_text(enderDest, 'nfe:xBairro', ns)
        d_cep = _find_text(enderDest, 'nfe:CEP', ns)
        d_mun = _find_text(enderDest, 'nfe:xMun', ns)
        d_uf = _find_text(enderDest, 'nfe:UF', ns)
        dest_ie = _find_text(dest, 'nfe:IE', ns)

        _draw_box(c, margin, y_cursor - r2_h, usable_w * 0.45, r2_h, 'ENDERE\307O')
        c.setFont('Helvetica', 7)
        c.drawString(margin + 1*mm, y_cursor - r2_h + 2*mm, f"{d_lgr}, {d_nro}")

        _draw_box(c, margin + usable_w*0.45, y_cursor - r2_h, usable_w * 0.20, r2_h, 'BAIRRO')
        c.setFont('Helvetica', 7)
        c.drawString(margin + usable_w*0.45 + 1*mm, y_cursor - r2_h + 2*mm, d_bairro)

        _draw_box(c, margin + usable_w*0.65, y_cursor - r2_h, usable_w * 0.10, r2_h, 'CEP')
        c.setFont('Helvetica', 7)
        c.drawString(margin + usable_w*0.65 + 1*mm, y_cursor - r2_h + 2*mm, d_cep)

        _draw_box(c, margin + usable_w*0.75, y_cursor - r2_h, usable_w * 0.25, r2_h, 'MUNIC\315PIO / UF')
        c.setFont('Helvetica', 7)
        c.drawString(margin + usable_w*0.75 + 1*mm, y_cursor - r2_h + 2*mm, f"{d_mun} / {d_uf}")

        y_cursor -= r2_h

    # ===== PRODUTOS =====
    c.setFont('Helvetica-Bold', 6)
    c.setFillColor(GRAY_BG)
    c.rect(margin, y_cursor - 4*mm, usable_w, 4*mm, fill=1)
    c.setFillColor(black)
    c.drawString(margin + 1*mm, y_cursor - 3.2*mm, 'DADOS DOS PRODUTOS / SERVI\307OS')
    y_cursor -= 4*mm

    # Cabeçalho tabela produtos
    col_widths = [usable_w*0.06, usable_w*0.30, usable_w*0.08, usable_w*0.06,
                  usable_w*0.06, usable_w*0.04, usable_w*0.07, usable_w*0.08,
                  usable_w*0.09, usable_w*0.08, usable_w*0.08]
    col_labels = ['C\323D.', 'DESCRI\307\303O', 'NCM', 'CST', 'CFOP', 'UN',
                  'QTD', 'V.UNIT', 'V.TOTAL', 'BC ICMS', 'V.ICMS']

    hdr_h = 4 * mm
    c.setFillColor(HexColor('#E0E0E0'))
    c.rect(margin, y_cursor - hdr_h, usable_w, hdr_h, fill=1)
    c.setFillColor(black)
    c.setFont('Helvetica-Bold', 5)
    x_pos = margin
    for i, (cw, cl) in enumerate(zip(col_widths, col_labels)):
        c.drawString(x_pos + 0.5*mm, y_cursor - hdr_h + 1*mm, cl)
        x_pos += cw
    y_cursor -= hdr_h

    # Linhas de produtos
    row_height = 3.5 * mm
    c.setFont('Helvetica', 5.5)
    for idx, det in enumerate(det_list):
        if y_cursor - row_height < 3 * cm:  # Espaço para totais
            break

        prod = det.find('nfe:prod', namespaces=ns)
        imp = det.find('nfe:imposto', namespaces=ns)

        cProd = _find_text(prod, 'nfe:cProd', ns)[:8]
        xProd = _find_text(prod, 'nfe:xProd', ns)[:45]
        ncm = _find_text(prod, 'nfe:NCM', ns)
        cfop = _find_text(prod, 'nfe:CFOP', ns)
        uCom = _find_text(prod, 'nfe:uCom', ns)
        qCom = _find_text(prod, 'nfe:qCom', ns)
        vUnCom = _find_text(prod, 'nfe:vUnCom', ns)
        vProd = _find_text(prod, 'nfe:vProd', ns)

        # Buscar CST do ICMS
        icms_el = imp.find('.//nfe:ICMS', namespaces=ns) if imp is not None else None
        cst = ''
        vBC_icms = ''
        vICMS = ''
        if icms_el is not None:
            for child in icms_el:
                cst_el = child.find('nfe:CST', namespaces=ns)
                if cst_el is None:
                    cst_el = child.find('nfe:CSOSN', namespaces=ns)
                cst = cst_el.text if cst_el is not None else ''
                vbc_el = child.find('nfe:vBC', namespaces=ns)
                vBC_icms = vbc_el.text if vbc_el is not None else '0.00'
                vicms_el = child.find('nfe:vICMS', namespaces=ns)
                vICMS = vicms_el.text if vicms_el is not None else '0.00'
                break

        # Fundo alternado
        if idx % 2 == 1:
            c.setFillColor(HexColor('#FAFAFA'))
            c.rect(margin, y_cursor - row_height, usable_w, row_height, fill=1, stroke=0)
            c.setFillColor(black)

        values = [cProd, xProd, ncm, cst, cfop, uCom,
                  _format_currency(qCom), _format_currency(vUnCom),
                  _format_currency(vProd), _format_currency(vBC_icms),
                  _format_currency(vICMS)]

        x_pos = margin
        for val, cw in zip(values, col_widths):
            c.drawString(x_pos + 0.5*mm, y_cursor - row_height + 0.8*mm, str(val))
            x_pos += cw

        y_cursor -= row_height

    # Linha inferior da tabela de produtos
    c.line(margin, y_cursor, margin + usable_w, y_cursor)

    # ===== TOTAIS =====
    c.setFont('Helvetica-Bold', 6)
    c.setFillColor(GRAY_BG)
    c.rect(margin, y_cursor - 4*mm, usable_w, 4*mm, fill=1)
    c.setFillColor(black)
    c.drawString(margin + 1*mm, y_cursor - 3.2*mm, 'C\301LCULO DO IMPOSTO')
    y_cursor -= 4*mm

    tot_h = 0.9 * cm
    tot_fields = [
        ('BC ICMS', _format_currency(_find_text(total, 'nfe:vBC', ns))),
        ('V. ICMS', _format_currency(_find_text(total, 'nfe:vICMS', ns))),
        ('BC ICMS ST', _format_currency(_find_text(total, 'nfe:vBCST', ns, '0.00'))),
        ('V. ICMS ST', _format_currency(_find_text(total, 'nfe:vST', ns, '0.00'))),
        ('V. PRODUTOS', _format_currency(_find_text(total, 'nfe:vProd', ns))),
        ('V. FRETE', _format_currency(_find_text(total, 'nfe:vFrete', ns, '0.00'))),
        ('V. IPI', _format_currency(_find_text(total, 'nfe:vIPI', ns, '0.00'))),
        ('V. TOTAL NF', _format_currency(_find_text(total, 'nfe:vNF', ns))),
    ]

    tw = usable_w / len(tot_fields)
    for i, (label, val) in enumerate(tot_fields):
        bx = margin + i * tw
        _draw_box(c, bx, y_cursor - tot_h, tw, tot_h, label)
        c.setFont('Helvetica-Bold', 7)
        c.drawRightString(bx + tw - 1*mm, y_cursor - tot_h + 2*mm, val)

    y_cursor -= tot_h

    # ===== TRANSPORTE =====
    c.setFont('Helvetica-Bold', 6)
    c.setFillColor(GRAY_BG)
    c.rect(margin, y_cursor - 4*mm, usable_w, 4*mm, fill=1)
    c.setFillColor(black)
    c.drawString(margin + 1*mm, y_cursor - 3.2*mm, 'TRANSPORTADOR / VOLUMES TRANSPORTADOS')
    y_cursor -= 4*mm

    tr_h = 0.8 * cm
    mod_frete = _find_text(transp, 'nfe:modFrete', ns, '9') if transp is not None else '9'
    frete_map = {'0': '0-Emitente', '1': '1-Destinat\341rio', '2': '2-Terceiros', '9': '9-Sem Frete'}
    _draw_box(c, margin, y_cursor - tr_h, usable_w * 0.3, tr_h, 'MODALIDADE FRETE')
    c.setFont('Helvetica', 7)
    c.drawString(margin + 1*mm, y_cursor - tr_h + 2*mm, frete_map.get(mod_frete, mod_frete))
    c.rect(margin + usable_w * 0.3, y_cursor - tr_h, usable_w * 0.7, tr_h)
    y_cursor -= tr_h

    # ===== INFORMAÇÕES ADICIONAIS =====
    c.setFont('Helvetica-Bold', 6)
    c.setFillColor(GRAY_BG)
    c.rect(margin, y_cursor - 4*mm, usable_w, 4*mm, fill=1)
    c.setFillColor(black)
    c.drawString(margin + 1*mm, y_cursor - 3.2*mm, 'DADOS ADICIONAIS')
    y_cursor -= 4*mm

    info_h = max(1.5*cm, y_cursor - 1.5*cm)
    c.rect(margin, y_cursor - info_h, usable_w, info_h)
    c.setFont('Helvetica', 5)
    c.drawString(margin + 1*mm, y_cursor - 3*mm, 'INFORMA\307\325ES COMPLEMENTARES')
    if infAdic is not None:
        infCpl = _find_text(infAdic, 'nfe:infCpl', ns)
        if infCpl:
            c.setFont('Helvetica', 5.5)
            # Word wrap simples
            words = infCpl.split()
            line = ''
            ty = y_cursor - 6*mm
            for word in words:
                test_line = f"{line} {word}".strip()
                if c.stringWidth(test_line, 'Helvetica', 5.5) < usable_w - 4*mm:
                    line = test_line
                else:
                    c.drawString(margin + 1*mm, ty, line)
                    ty -= 2.5*mm
                    line = word
            if line:
                c.drawString(margin + 1*mm, ty, line)

    y_cursor -= info_h

    # ===== RODAPÉ =====
    c.setFont('Helvetica', 5)
    c.drawCentredString(width/2, margin, 'Consulte a autenticidade no portal nacional da NF-e: www.nfe.fazenda.gov.br')

    c.save()
    packet.seek(0)
    return packet.read()
