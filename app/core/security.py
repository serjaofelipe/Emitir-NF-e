import os
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Tuple, Dict, Any
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography import x509
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Request, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import get_db
from app.models.tenant import Tenant
from app.models.usuario import Usuario

settings = get_settings()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def encrypt_data(data: bytes, key: bytes) -> Tuple[bytes, bytes, bytes]:
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, data, None)
    tag = ciphertext[-16:]
    actual_ciphertext = ciphertext[:-16]
    return actual_ciphertext, nonce, tag

def decrypt_data(ciphertext: bytes, nonce: bytes, tag: bytes, key: bytes) -> bytes:
    aesgcm = AESGCM(key)
    data = aesgcm.decrypt(nonce, ciphertext + tag, None)
    return data

def encrypt_pfx(pfx_bytes: bytes, senha: str, master_key: bytes) -> Dict[str, Any]:
    p_cipher, p_nonce, p_tag = encrypt_data(pfx_bytes, master_key)
    s_cipher, s_nonce, s_tag = encrypt_data(senha.encode('utf-8'), master_key)
    return {
        "pfx_encrypted": p_cipher,
        "pfx_nonce": p_nonce,
        "pfx_tag": p_tag,
        "senha_encrypted": s_cipher,
        "senha_nonce": s_nonce,
        "senha_tag": s_tag
    }

def decrypt_pfx(encrypted_data: Dict[str, bytes], master_key: bytes) -> Tuple[bytes, str]:
    pfx_bytes = decrypt_data(
        encrypted_data["pfx_encrypted"], 
        encrypted_data["pfx_nonce"], 
        encrypted_data["pfx_tag"], 
        master_key
    )
    senha_bytes = decrypt_data(
        encrypted_data["senha_encrypted"], 
        encrypted_data["senha_nonce"], 
        encrypted_data["senha_tag"], 
        master_key
    )
    return pfx_bytes, senha_bytes.decode('utf-8')

def extract_cert_and_key(pfx_bytes: bytes, senha: str) -> Tuple[bytes, bytes, datetime]:
    private_key, certificate, additional_certificates = pkcs12.load_key_and_certificates(
        pfx_bytes, senha.encode('utf-8')
    )
    if not private_key or not certificate:
        raise ValueError("Certificado inválido")
    
    cert_pem = certificate.public_bytes(serialization.Encoding.PEM)
    key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption()
    )
    
    validade = certificate.not_valid_after_utc
    return cert_pem, key_pem, validade

def create_api_key() -> Tuple[str, str]:
    raw_key = secrets.token_urlsafe(32)
    sha256_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    return raw_key, sha256_hash

def verify_api_key(raw_key: str, stored_hash: str) -> bool:
    return hashlib.sha256(raw_key.encode()).hexdigest() == stored_hash

def create_jwt_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def decode_jwt_token(token: str) -> dict:
    if token.startswith("Bearer "):
        token = token.split(" ")[1]
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

async def get_current_tenant(request: Request, api_key: str = Depends(api_key_header), db: AsyncSession = Depends(get_db)) -> Tenant:
    # 1. Tenta buscar pelo Cookie (Para a Interface Web / Dashboard)
    token = request.cookies.get("access_token")
    if token:
        try:
            payload = decode_jwt_token(token)
            user_id = payload.get("sub")
            if user_id:
                user = await db.get(Usuario, user_id)
                if user:
                    tenant = await db.get(Tenant, user.tenant_id)
                    if tenant:
                        return tenant
        except JWTError:
            pass

    # 2. Tenta buscar pelo Header X-API-Key (Para Integrações de Sistemas Externos)
    if not api_key:
        raise HTTPException(status_code=401, detail="Não autenticado. API Key ou Sessão ausentes.")
    
    # 2.1 Verifica se é a MASTER_API_KEY (Para testes no Swagger)
    if settings.MASTER_API_KEY and api_key == settings.MASTER_API_KEY:
        # Se usar a chave mestra, pega o primeiro Tenant do banco (já que você só tem um)
        tenant = await db.scalar(select(Tenant))
        if tenant:
            return tenant
    
    api_key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    
    tenant = await db.scalar(select(Tenant).where(Tenant.api_key_hash == api_key_hash))
    if not tenant:
        raise HTTPException(status_code=401, detail="API Key inválida")
    return tenant

async def get_current_user_from_cookie(request: Request, db: AsyncSession = Depends(get_db)) -> Usuario:
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = decode_jwt_token(token)
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = await db.get(Usuario, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user
