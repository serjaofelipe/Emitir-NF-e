from fastapi import APIRouter
from .endpoints import auth, certificados, nfe, sefaz

api_v1_router = APIRouter()

api_v1_router.include_router(auth.router, prefix="/auth", tags=["Autenticação"])
api_v1_router.include_router(certificados.router, prefix="/certificados", tags=["Certificados"])
api_v1_router.include_router(nfe.router, prefix="/nfe", tags=["Nota Fiscal Eletrônica"])
api_v1_router.include_router(sefaz.router, prefix="/sefaz", tags=["SEFAZ"])
