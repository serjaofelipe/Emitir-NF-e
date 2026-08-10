import asyncio
from app.core.database import async_session
from app.models.tenant import Tenant
from app.models.usuario import Usuario
from app.core.security import hash_password

async def seed():
    async with async_session() as session:
        tenant = Tenant(
            cnpj="00000000000000",
            razao_social="Empresa Teste",
            inscricao_estadual="ISENTO",
            crt=1,
            uf="SP",
            cod_municipio="3550308",
            nome_municipio="São Paulo",
            logradouro="Rua Teste",
            numero="123",
            bairro="Centro",
            cep="01001000",
            ativo=True
        )
        session.add(tenant)
        await session.commit()
        await session.refresh(tenant)
        
        user = Usuario(
            tenant_id=tenant.id,
            nome="Admin",
            email="admin@nfe.com",
            senha_hash=hash_password("admin123"),
            ativo=True
        )
        session.add(user)
        await session.commit()
        print("Usuário criado: admin@nfe.com / admin123")

if __name__ == "__main__":
    asyncio.run(seed())
