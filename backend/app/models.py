"""
DETEC CNPJ SaaS - Modelos do Banco de Dados
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, JSON, BigInteger, Index, Date
from sqlalchemy.sql import func
from .database import Base

class CnpjCadastro(Base):
    """Tabela de CNPJs importados"""
    __tablename__ = "cnpj_cadastro"
    
    id = Column(Integer, primary_key=True, index=True)
    cnpj = Column(String(14), unique=True, index=True, nullable=False)
    razao_social = Column(String(300))
    nome_fantasia = Column(String(200))
    capital_social = Column(Float, default=0)
    natureza_juridica = Column(String(100))
    situacao_cadastral = Column(String(50))
    data_inicio_atividade = Column(Date)
    uf = Column(String(2))
    municipio = Column(String(100))
    bairro = Column(String(100))
    logradouro = Column(String(200))
    numero = Column(String(20))
    cep = Column(String(10))
    telefone = Column(String(50))
    email = Column(String(100))
    socio_majoritario = Column(String(200))
    socio_cpf = Column(String(14))
    # porte removido - não existe no banco
    data_atualizacao = Column(DateTime(timezone=True), server_default=func.now())
    fonte = Column(String(50))

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    credits = Column(BigInteger, default=1000)
    plan = Column(String(20), default="free")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True))
    last_login = Column(DateTime(timezone=True))
    api_key = Column(String(100), unique=True, index=True)
    
    # Campos para sistema de licenças
    tenant_id = Column(String(50), default="default")
    license_key = Column(String(100), unique=True, nullable=True)
    license_expires_at = Column(DateTime(timezone=True), nullable=True)
    license_status = Column(String(20), default="active")
    max_consultas = Column(Integer, default=1000)
    consultas_usadas = Column(Integer, default=0)

class BatchJob(Base):
    __tablename__ = "batch_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    job_id = Column(String(50), unique=True, index=True)
    total_cnpjs = Column(Integer, default=0)
    processed_cnpjs = Column(Integer, default=0)
    approved_cnpjs = Column(Integer, default=0)
    status = Column(String(20), default="pending")
    filters = Column(JSON)
    result_file = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))

class ConsultaLog(Base):
    __tablename__ = "consultas_log"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    job_id = Column(String(50), index=True)
    cnpj = Column(String(14), index=True)
    razao_social = Column(String(200))
    capital_social = Column(Float)
    natureza_juridica = Column(String(100))
    uf = Column(String(2))
    situacao = Column(String(50))
    socios = Column(JSON)
    telefone = Column(String(50))
    email = Column(String(100))
    atende_filtros = Column(Boolean)
    raw_response = Column(Text)
    consulta_time_ms = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class FilterPreset(Base):
    __tablename__ = "filter_presets"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    name = Column(String(100), nullable=False)
    filters = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class ApiUsage(Base):
    __tablename__ = "api_usage"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    endpoint = Column(String(100))
    cnpjs_queried = Column(Integer)
    credits_used = Column(Integer)
    response_time_ms = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# Índices
Index('idx_cnpj_uf', CnpjCadastro.uf)
Index('idx_cnpj_capital', CnpjCadastro.capital_social)
Index('idx_cnpj_situacao', CnpjCadastro.situacao_cadastral)
Index('idx_cnpj_socio', CnpjCadastro.socio_majoritario)
Index('idx_consultas_user_date', ConsultaLog.user_id, ConsultaLog.created_at)
Index('idx_batch_user_status', BatchJob.user_id, BatchJob.status)
