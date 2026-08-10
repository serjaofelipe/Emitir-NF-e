from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from datetime import datetime, timezone
import base64

from app.core.database import get_db
from app.core.config import get_settings
from app.core.security import get_current_tenant, encrypt_pfx, extract_cert_and_key
from app.models import Tenant, Certificado
from app.schemas.certificado import CertificadoInfo

router = APIRouter()
settings = get_settings()


def _get_master_key() -> bytes:
    return base64.b64decode(settings.AES_MASTER_KEY)


@router.post("/upload", response_model=CertificadoInfo, summary="Upload de Certificado A1",
             description="Recebe arquivo .pfx e senha, criptografa e salva no banco de dados.")
async def upload_certificado(
    senha: str = Form(..., description="Senha do certificado digital A1"),
    file: UploadFile = File(..., description="Arquivo do certificado digital (.pfx)"),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    if not file.filename.endswith('.pfx'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O arquivo deve ter extensão .pfx"
        )

    pfx_bytes = await file.read()

    # Validar o certificado extraindo seus dados
    try:
        cert_pem, key_pem, validade = extract_cert_and_key(pfx_bytes, senha)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Erro ao processar o certificado: {str(e)}. Verifique se a senha está correta."
        )

    # Extrair serial number e subject do certificado
    from cryptography import x509
    cert_obj = x509.load_pem_x509_certificate(cert_pem)
    serial_number = str(cert_obj.serial_number)
    try:
        subject_cn = cert_obj.subject.get_attributes_for_oid(x509.oid.NameOID.COMMON_NAME)[0].value
    except (IndexError, Exception):
        subject_cn = str(cert_obj.subject)

    # Criptografar PFX e senha
    master_key = _get_master_key()
    encrypted = encrypt_pfx(pfx_bytes, senha, master_key)

    # Desativar certificados anteriores do tenant
    await db.execute(
        update(Certificado)
        .where(Certificado.tenant_id == current_tenant.id, Certificado.ativo == True)
        .values(ativo=False)
    )

    # Criar novo certificado
    novo_cert = Certificado(
        tenant_id=current_tenant.id,
        pfx_encrypted=encrypted["pfx_encrypted"],
        pfx_nonce=encrypted["pfx_nonce"],
        pfx_tag=encrypted["pfx_tag"],
        senha_encrypted=encrypted["senha_encrypted"],
        senha_nonce=encrypted["senha_nonce"],
        senha_tag=encrypted["senha_tag"],
        serial_number=serial_number,
        subject_cn=subject_cn,
        validade=validade,
        ativo=True,
    )

    db.add(novo_cert)
    await db.commit()
    await db.refresh(novo_cert)

    dias_restantes = (novo_cert.validade - datetime.now(timezone.utc).replace(tzinfo=None)).days

    return CertificadoInfo(
        id=novo_cert.id,
        tenant_id=novo_cert.tenant_id,
        serial_number=novo_cert.serial_number,
        subject_cn=novo_cert.subject_cn,
        validade=novo_cert.validade,
        ativo=novo_cert.ativo,
        dias_restantes=dias_restantes,
    )


@router.get("/info", response_model=CertificadoInfo, summary="Informações do Certificado",
            description="Retorna dados do certificado digital ativo do tenant.")
async def get_certificado_info(
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Certificado)
        .where(Certificado.tenant_id == current_tenant.id, Certificado.ativo == True)
    )
    cert = result.scalars().first()

    if not cert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nenhum certificado ativo encontrado para este tenant."
        )

    dias_restantes = (cert.validade - datetime.now(timezone.utc).replace(tzinfo=None)).days

    return CertificadoInfo(
        id=cert.id,
        tenant_id=cert.tenant_id,
        serial_number=cert.serial_number,
        subject_cn=cert.subject_cn,
        validade=cert.validade,
        ativo=cert.ativo,
        dias_restantes=dias_restantes,
    )
