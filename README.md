# NF-e Microservice - FastAPI

## Visão Geral
Microserviço REST para emissão de Nota Fiscal Eletrônica (NF-e Modelo 55 - Layout v4.00) com suporte Multi-Tenant. Desenvolvido com FastAPI, focado em performance, segurança e design premium.

## Stack Técnica
- **Backend:** FastAPI, Python 3.11+
- **Banco de Dados:** SQLAlchemy, AsyncPG (PostgreSQL), Alembic
- **Tarefas em Background:** Celery, Redis
- **Segurança:** JWT, PyCryptodome (AES-256-GCM), bcrypt
- **Frontend:** Jinja2 Templates, TailwindCSS 3 (CDN), Vanilla JS

## Pré-requisitos
- Python 3.11+
- Docker + Docker Compose (Recomendado para Redis/DB)
- Certificado Digital A1 (.pfx)

## Instalação e Execução

### Com Docker (recomendado)
```bash
git clone <url-do-repo>
cp .env.example .env
# Editar .env com suas configurações
docker-compose up -d
```

### Sem Docker
```bash
python -m venv venv
venv\Scripts\activate # (Windows)
# ou source venv/bin/activate (Linux)

pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

## Configuração de Homologação (tpAmb=2)
Passo a passo para testar em homologação:
1. Obter certificado A1 de homologação.
2. Configurar `SEFAZ_AMBIENTE=2` no arquivo `.env`.
3. O sistema usará automaticamente as URLs de webservices de homologação da SEFAZ para o seu estado (UF).

## Endpoints da API

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| POST | `/api/v1/auth/tenants` | Cria um novo tenant e retorna API Key |
| POST | `/api/v1/auth/usuarios` | Cria usuário administrativo para o tenant |
| POST | `/api/v1/auth/login` | Autentica usuário e retorna JWT (Dashboard) |
| POST | `/api/v1/certificados/upload` | Faz upload, extrai e criptografa PFX |
| GET | `/api/v1/certificados/info` | Retorna metadata do certificado ativo |
| POST | `/api/v1/nfe/emitir` | Gera XML, assina, valida XSD e envia à SEFAZ |
| GET | `/api/v1/nfe/` | Lista notas fiscais emitidas |
| GET | `/api/v1/nfe/{chave}/xml` | Download do XML autorizado |
| GET | `/api/v1/nfe/{chave}/danfe` | Gera e retorna PDF do DANFE |
| GET | `/api/v1/sefaz/status` | Verifica status dos webservices da SEFAZ |

## Dashboard Web
O projeto inclui um dashboard web nativo focado na experiência do usuário.
Acessar: [http://localhost:8000/dashboard](http://localhost:8000/dashboard)

## Schemas XSD
O projeto requer os Schemas XSD oficiais da SEFAZ para validação estrutural pré-envio.
Instruções:
1. Acessar portal oficial da NF-e (nfe.fazenda.gov.br)
2. Ir em Documentos -> Esquemas XML
3. Baixar pacote de schemas mais recente (ex: PL_009)
4. Extrair todo o conteúdo na pasta `app/xsd/`

## Segurança
- **Certificados PFX:** Armazenados no banco de dados usando criptografia AES-256-GCM. A senha em si não transita de forma exposta sem necessidade.
- **API Keys:** Hasheadas com SHA-256 no banco; visíveis apenas no momento da criação.
- **Sessões Web:** Usam cookies `HTTPOnly`, protegendo contra ataques XSS.
- **Comunicação SEFAZ:** Usa mTLS (Mutual TLS) carregando chave pública e privada extraídas do PFX dinamicamente via `httpx`.

## Licença
Distribuído sob a licença MIT.
