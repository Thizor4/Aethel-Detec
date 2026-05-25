"""
DETEC CNPJ SaaS - API Principal
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base, test_connections
from .routes import auth, consulta, consulta_local, consulta_ia, license, admin
from .config import settings
from loguru import logger
import sys

# Configurar logging
logger.remove()
logger.add(sys.stderr, level=settings.log_level)
logger.add(settings.log_file, rotation="100 MB", level="INFO")

# Criar tabelas
logger.info("Criando tabelas no banco de dados...")
Base.metadata.create_all(bind=engine)
logger.info("Tabelas criadas com sucesso!")

# App
app = FastAPI(
    title="DETEC CNPJ SaaS",
    description="Sistema de consulta e filtragem de CNPJs",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rotas
app.include_router(auth.router)
app.include_router(consulta.router)
app.include_router(consulta_local.router)
app.include_router(consulta_ia.router)
app.include_router(license.router)
app.include_router(admin.router)

@app.get("/")
def root():
    return {"message": "DETEC CNPJ SaaS API", "status": "online", "version": "2.0.0"}

@app.get("/health")
def health():
    try:
        test_connections()
        return {"status": "healthy", "services": ["postgresql", "redis"]}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}

@app.on_event("startup")
async def startup_event():
    logger.info("🚀 DETEC CNPJ SaaS iniciando...")
    test_connections()
    logger.info("✅ Sistema pronto!")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("🛑 DETEC CNPJ SaaS encerrando...")
