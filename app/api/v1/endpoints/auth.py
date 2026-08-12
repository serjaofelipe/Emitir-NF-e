from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import create_api_key, hash_password, verify_password, create_jwt_token
from app.schemas.tenant import TenantCreate, TenantComApiKey
from app.schemas.auth import LoginRequest, LoginResponse, UsuarioCreate, UsuarioResponse, RegisterRequest, RegisterResponse
from app.models import Tenant, Usuario

router = APIRouter()

@router.post("/register", response_model=RegisterResponse)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    # Verifica se email já existe
    result = await db.execute(select(Usuario).where(Usuario.email == req.usuario_email))
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="E-mail já cadastrado.")

    # Criar Tenant
    raw, _ = create_api_key()
    api_key_raw = "sk_" + raw
    new_tenant = Tenant(
        cnpj=req.empresa_cnpj,
        razao_social=req.empresa_razao_social,
        inscricao_estadual="ISENTO",
        uf="SP", # Fixo para testes
        crt=1, # 1 = Simples Nacional
        cod_municipio="3550308", # SP Capital
        nome_municipio="São Paulo",
        logradouro="Rua Teste",
        numero="123",
        bairro="Centro",
        cep="01001000",
        api_key_hash=hash_password(api_key_raw)
    )
    db.add(new_tenant)
    try:
        await db.flush() # Para pegar o ID do tenant

        # Criar Usuario
        new_user = Usuario(
            nome=req.usuario_nome,
            email=req.usuario_email,
            senha_hash=hash_password(req.usuario_senha),
            tenant_id=new_tenant.id
        )
        db.add(new_user)
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Erro ao salvar no banco de dados. Verifique se todos os campos estão preenchidos corretamente. (Erro interno: {str(e)})")

    return RegisterResponse(
        mensagem="Conta criada com sucesso!",
        api_key=api_key_raw
    )

@router.post("/tenants", response_model=TenantComApiKey)
async def create_tenant(tenant_in: TenantCreate, db: AsyncSession = Depends(get_db)):
    # Criar tenant no banco
    api_key_raw = "sk_" + create_api_key()
    
    new_tenant = Tenant(
        cnpj=tenant_in.cnpj,
        razao_social=tenant_in.razao_social,
        nome_fantasia=tenant_in.nome_fantasia,
        inscricao_estadual=tenant_in.inscricao_estadual,
        inscricao_municipal=tenant_in.inscricao_municipal,
        crt=tenant_in.crt,
        uf=tenant_in.uf,
        cod_municipio=tenant_in.cod_municipio,
        nome_municipio=tenant_in.nome_municipio,
        logradouro=tenant_in.logradouro,
        numero=tenant_in.numero,
        complemento=tenant_in.complemento,
        bairro=tenant_in.bairro,
        cep=tenant_in.cep,
        telefone=tenant_in.telefone,
        email=tenant_in.email,
        api_key_hash=hash_password(api_key_raw)
    )
    db.add(new_tenant)
    await db.commit()
    await db.refresh(new_tenant)
    
    return TenantComApiKey(
        id=new_tenant.id,
        cnpj=new_tenant.cnpj,
        razao_social=new_tenant.razao_social,
        nome_fantasia=new_tenant.nome_fantasia,
        inscricao_estadual=new_tenant.inscricao_estadual,
        uf=new_tenant.uf,
        crt=new_tenant.crt,
        ativo=new_tenant.ativo,
        created_at=new_tenant.created_at,
        api_key=api_key_raw
    )

@router.post("/usuarios", response_model=UsuarioResponse)
async def create_usuario(user_in: UsuarioCreate, db: AsyncSession = Depends(get_db)):
    hashed_password = hash_password(user_in.senha)
    new_user = Usuario(
        nome=user_in.nome,
        email=user_in.email,
        senha_hash=hashed_password,
        tenant_id=user_in.tenant_id
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return UsuarioResponse(
        id=new_user.id,
        nome=new_user.nome,
        email=new_user.email,
        tenant_id=new_user.tenant_id
    )

@router.post("/login", response_model=LoginResponse)
async def login(login_req: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    result = await db.execute(select(Usuario).where(Usuario.email == login_req.email))
    user = result.scalars().first()
    
    if not user or not verify_password(login_req.senha, user.senha_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email ou senha incorretos")
    
    access_token = create_jwt_token(data={"sub": str(user.id)})
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        max_age=1800,
        samesite="lax",
    )
    
    return LoginResponse(access_token=access_token, token_type="bearer")

@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie("access_token")
    return {"message": "Logout realizado com sucesso"}
