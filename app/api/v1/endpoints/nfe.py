from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
from datetime import datetime, timezone
import io
import base64

from app.core.database import get_db
from app.core.config import get_settings
from app.core.security import get_current_tenant, decrypt_pfx, extract_cert_and_key
from app.models import Tenant, Certificado, NotaFiscal
from app.schemas.nfe import NFeEmissaoRequest, NFeResponse, NFeListResponse
from app.services.xml_builder import build_nfe_xml
from app.services.xml_signer import sign_nfe_xml
from app.services.xsd_validator import validate_nfe_xml
from app.services.sefaz_client import SefazClient
from app.services.danfe_generator import generate_danfe_pdf

router = APIRouter()
settings = get_settings()


def _get_master_key() -> bytes:
    """Obtém a chave mestra AES a partir do settings."""
    return base64.b64decode(settings.AES_MASTER_KEY)


@router.post("/emitir", response_model=NFeResponse, summary="Emitir NF-e",
             description="Recebe dados do pedido, constrói XML, assina, valida e transmite para a SEFAZ.")
async def emitir_nfe(
    request_data: NFeEmissaoRequest,
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    # ==========================================
    # MODO DE SIMULAÇÃO (TESTE SEM CERTIFICADO)
    # ==========================================
    if settings.SIMULACAO_MODE:
        try:
            # Apenas constrói o XML para visualização
            xml_str = build_nfe_xml(request_data, current_tenant)
        except Exception as e:
            raise HTTPException(status_code=422, detail=f"Erro ao montar XML da NF-e: {str(e)}")

        chave_acesso = f"SIMULACAO{datetime.now().strftime('%Y%m%d%H%M%S')}{request_data.ide.nNF}"
        valor_total = sum((item.vProd if item.vProd else item.qCom * item.vUnCom) for item in request_data.det)
        now = datetime.now(timezone.utc)

        nova_nfe = NotaFiscal(
            tenant_id=current_tenant.id,
            chave_acesso=chave_acesso,
            numero=request_data.ide.nNF,
            serie=request_data.ide.serie,
            natureza_operacao=request_data.ide.natOp,
            tp_amb=settings.SEFAZ_AMBIENTE,
            tp_emis=request_data.ide.tpEmis,
            xml_enviado=xml_str,
            xml_autorizado=xml_str, # Finge que foi autorizado para poder baixar
            data_emissao=request_data.ide.dhEmi or now,
            data_autorizacao=now,
            valor_total=valor_total,
            dest_cnpj_cpf=request_data.dest.cnpj_cpf,
            dest_nome=request_data.dest.xNome,
            status_sefaz=100, # Autorizado o uso da NF-e
            motivo_sefaz="Autorizado o uso da NF-e (SIMULAÇÃO)",
            protocolo="SIM" + datetime.now().strftime('%Y%m%d%H%M%S')
        )
        db.add(nova_nfe)
        await db.commit()
        await db.refresh(nova_nfe)
    
    # ==========================================
    # MODO DE PRODUÇÃO / HOMOLOGAÇÃO REAL
    # ==========================================
    else:
        # 1. Buscar certificado ativo
        result = await db.execute(
            select(Certificado)
            .where(Certificado.tenant_id == current_tenant.id, Certificado.ativo == True)
        )
        cert = result.scalars().first()
        if not cert:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Nenhum certificado digital ativo encontrado. Faça upload de um certificado A1."
            )

        # 2. Descriptografar PFX
        master_key = _get_master_key()
        encrypted_data = {
            "pfx_encrypted": cert.pfx_encrypted,
            "pfx_nonce": cert.pfx_nonce,
            "pfx_tag": cert.pfx_tag,
            "senha_encrypted": cert.senha_encrypted,
            "senha_nonce": cert.senha_nonce,
            "senha_tag": cert.senha_tag,
        }
        try:
            pfx_bytes, senha = decrypt_pfx(encrypted_data, master_key)
            cert_pem, key_pem, validade = extract_cert_and_key(pfx_bytes, senha)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Erro ao descriptografar certificado: {str(e)}"
            )

        # 3. Construir XML
        try:
            xml_str = build_nfe_xml(request_data, current_tenant)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Erro ao montar XML da NF-e: {str(e)}"
            )

        # 4. Assinar XML
        try:
            xml_assinado = sign_nfe_xml(xml_str, cert_pem, key_pem)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Erro ao assinar XML: {str(e)}"
            )

        # 5. Validar XSD
        erros_xsd = validate_nfe_xml(xml_assinado)
        if erros_xsd:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"mensagem": "XML não passou na validação XSD", "erros": erros_xsd}
            )

        # 6. Extrair chave de acesso do XML assinado
        from lxml import etree
        root = etree.fromstring(xml_assinado.encode('utf-8'))
        ns = {'nfe': 'http://www.portalfiscal.inf.br/nfe'}
        infNFe = root.find('.//nfe:infNFe', namespaces=ns)
        chave_acesso = infNFe.get('Id')[3:] if infNFe is not None else ''

        # Calcular valor total dos produtos
        valor_total = sum(
            (item.vProd if item.vProd else item.qCom * item.vUnCom) for item in request_data.det
        )

        now = datetime.now(timezone.utc)

        # 7. Salvar nota no banco
        nova_nfe = NotaFiscal(
            tenant_id=current_tenant.id,
            chave_acesso=chave_acesso,
            numero=request_data.ide.nNF,
            serie=request_data.ide.serie,
            natureza_operacao=request_data.ide.natOp,
            tp_amb=settings.SEFAZ_AMBIENTE,
            tp_emis=request_data.ide.tpEmis,
            xml_enviado=xml_assinado,
            data_emissao=request_data.ide.dhEmi or now,
            valor_total=valor_total,
            dest_cnpj_cpf=request_data.dest.cnpj_cpf,
            dest_nome=request_data.dest.xNome,
        )
        db.add(nova_nfe)
        await db.commit()
        await db.refresh(nova_nfe)

        # 8. Transmitir para SEFAZ
        try:
            async with SefazClient(current_tenant.uf, settings.SEFAZ_AMBIENTE, cert_pem, key_pem) as sefaz:
                resultado = await sefaz.autorizar_nfe(xml_assinado)

                nova_nfe.status_sefaz = int(resultado.get('cStat', 0))
                nova_nfe.motivo_sefaz = resultado.get('motivo', '')
                nova_nfe.protocolo = resultado.get('protocolo')
                if resultado.get('xml_proc'):
                    nova_nfe.xml_autorizado = resultado['xml_proc']
                    nova_nfe.data_autorizacao = now

                await db.commit()
                await db.refresh(nova_nfe)
        except Exception as e:
            nova_nfe.status_sefaz = 999
            nova_nfe.motivo_sefaz = f"Erro de comunicação: {str(e)}"
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Erro de comunicação com a SEFAZ: {str(e)}"
            )

    return NFeResponse(
        chave_acesso=nova_nfe.chave_acesso,
        numero=nova_nfe.numero,
        serie=nova_nfe.serie,
        status_sefaz=nova_nfe.status_sefaz or 0,
        motivo=nova_nfe.motivo_sefaz or '',
        protocolo=nova_nfe.protocolo,
        xml_url=f"/api/v1/nfe/{nova_nfe.chave_acesso}/xml" if nova_nfe.xml_autorizado else None,
        danfe_url=f"/api/v1/nfe/{nova_nfe.chave_acesso}/danfe" if nova_nfe.xml_autorizado else None,
        data_emissao=nova_nfe.data_emissao,
    )


@router.get("/", response_model=List[NFeListResponse], summary="Listar NF-e",
            description="Lista as notas fiscais do tenant com paginação e filtro de status.")
async def listar_nfe(
    skip: int = 0,
    limit: int = 20,
    status_filter: Optional[int] = None,
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    query = select(NotaFiscal).where(
        NotaFiscal.tenant_id == current_tenant.id
    ).order_by(NotaFiscal.created_at.desc())

    if status_filter is not None:
        query = query.where(NotaFiscal.status_sefaz == status_filter)

    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    notas = result.scalars().all()
    return notas


@router.get("/{chave}/xml", summary="Baixar XML autorizado",
            description="Retorna o XML autorizado (nfeProc) da NF-e.")
async def get_nfe_xml(
    chave: str,
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(NotaFiscal)
        .where(NotaFiscal.chave_acesso == chave, NotaFiscal.tenant_id == current_tenant.id)
    )
    nfe = result.scalars().first()

    if not nfe:
        raise HTTPException(status_code=404, detail="Nota fiscal não encontrada.")
    if not nfe.xml_autorizado:
        raise HTTPException(status_code=404, detail="XML autorizado não disponível. A nota pode não ter sido autorizada.")

    return Response(
        content=nfe.xml_autorizado,
        media_type="application/xml",
        headers={"Content-Disposition": f"attachment; filename=nfe_{chave}.xml"}
    )


@router.get("/{chave}/danfe", summary="Gerar DANFE em PDF",
            description="Gera e retorna o PDF do DANFE a partir do XML autorizado.")
async def get_nfe_danfe(
    chave: str,
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(NotaFiscal)
        .where(NotaFiscal.chave_acesso == chave, NotaFiscal.tenant_id == current_tenant.id)
    )
    nfe = result.scalars().first()

    if not nfe:
        raise HTTPException(status_code=404, detail="Nota fiscal não encontrada.")
    if not nfe.xml_autorizado:
        raise HTTPException(status_code=404, detail="XML autorizado não disponível para geração do DANFE.")

    try:
        pdf_bytes = generate_danfe_pdf(nfe.xml_autorizado)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao gerar DANFE: {str(e)}"
        )

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename=danfe_{chave}.pdf"}
    )
