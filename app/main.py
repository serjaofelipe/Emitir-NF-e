from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.cors import CORSMiddleware
import os

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.security import get_current_user_from_cookie

settings = get_settings()

app = FastAPI(
    title="NF-e Microservice",
    description="Microserviço REST para emissão de Nota Fiscal Eletrônica (NF-e Modelo 55) com suporte Multi-Tenant.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_v1_router, prefix="/api/v1")

# Mount templates and static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

@app.on_event("startup")
async def startup_event():
    pass

@app.on_event("shutdown")
async def shutdown_event():
    pass

# Exception Handler Middleware (Simplified)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro interno no servidor.", "message": str(exc)}
    )

# Dashboard Routes
@app.get("/")
async def root_redirect():
    return RedirectResponse(url="/dashboard")

from app.core.database import get_db
from app.core.security import decode_jwt_token

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/cadastro", response_class=HTMLResponse)
async def cadastro_page(request: Request):
    return templates.TemplateResponse("cadastro.html", {"request": request})

@app.get("/dashboard")
async def dashboard_home(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        return RedirectResponse(url="/login")
    try:
        payload = decode_jwt_token(token)
    except Exception:
        return RedirectResponse(url="/login")
    return templates.TemplateResponse("dashboard.html", {"request": request, "user_name": payload.get("nome", "")})

@app.get("/dashboard/emitir")
async def dashboard_emitir(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        return RedirectResponse(url="/login")
    try:
        decode_jwt_token(token)
    except Exception:
        return RedirectResponse(url="/login")
    return templates.TemplateResponse("emitir_nfe.html", {"request": request})

@app.get("/dashboard/notas")
async def dashboard_notas(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        return RedirectResponse(url="/login")
    try:
        decode_jwt_token(token)
    except Exception:
        return RedirectResponse(url="/login")
    return templates.TemplateResponse("listar_nfe.html", {"request": request})
