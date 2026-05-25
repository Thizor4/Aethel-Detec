"""
DETEC CNPJ SaaS - Conexão com Banco de Dados
Gerencia conexões com PostgreSQL e Redis
"""

from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
import redis
from .config import settings

# Configuração do PostgreSQL
engine = create_engine(
    settings.database_url,
    poolclass=QueuePool,
    pool_size=30,
    max_overflow=50,
    pool_pre_ping=True,
    pool_recycle=3600
)

# Criar sessões
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base para os modelos
Base = declarative_base()

# Conexão com Redis (cache e filas)
redis_client = redis.Redis(
    host='localhost',
    port=6379,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5
)

def get_db():
    """Dependência para obter sessão do banco de dados"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_redis():
    """Dependência para obter conexão Redis"""
    return redis_client

def test_connections():
    """Testa conexões com os bancos"""
    results = {"postgresql": False, "redis": False}
    
    # Testar PostgreSQL
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
            print("✅ PostgreSQL: Conectado com sucesso!")
            results["postgresql"] = True
    except Exception as e:
        print(f"❌ PostgreSQL: {e}")
    
    # Testar Redis
    try:
        redis_client.ping()
        print("✅ Redis: Conectado com sucesso!")
        results["redis"] = True
    except Exception as e:
        print(f"❌ Redis: {e}")
    
    return results
