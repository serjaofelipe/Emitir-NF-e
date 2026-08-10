from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_tenant, decrypt_pfx, extract_cert_and_key
from app.models import Tenant, Certificado
from app.schemas.sefaz import SefazStatusResponse
from app.services.sefaz_client import SefazClient
from app.core.config import get_settings

router = APIRouter()
settings = get_settings()

@router.get("/status", response_model=SefazStatusResponse)
async def check_sefaz_status(
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    from sqlalchemy import select
    result = await db.execute(
        select(Certificado)
        .where(Certificado.tenant_id == current_tenant.id, Certificado.ativo == True)
    )
    cert = result.scalars().first()
    if not cert:
        raise HTTPException(status_code=400, detail="Certificado não encontrado.")

    pfx_bytes = decrypt_pfx(cert.pfx_criptografado)
    cert_pem, key_pem, _, _ = extract_cert_and_key(pfx_bytes, cert.senha)
    
    try:
        async with SefazClient("SP", settings.SEFAZ_AMBIENTE, cert_pem, key_pem) as sefaz:
            status_result = await sefaz.check_status()
            return SefazStatusResponse(
                status=status_result.get("status"),
                motivo=status_result.get("motivo"),
                tempo_resposta=status_result.get("tempo_resposta", 0)
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao consultar status da SEFAZ: {str(e)}")
