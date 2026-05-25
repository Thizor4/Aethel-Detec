"""
DETEC CNPJ SaaS - Configuração do Sistema
"""

from pydantic_settings import BaseSettings
from typing import Optional, List

class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://detec_user:detec_pass@localhost:5432/detec_cnpj"
    redis_url: str = "redis://localhost:6379/0"
    
    # Security
    secret_key: str = "7f8a9b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 43200
    
    # Admin
    admin_username: str = "admin"
    admin_password: str = "Admin123"
    admin_email: str = "admin@detec.com.br"
    
    # CNPJ Aberto API
    cnpj_aberto_api_key: str = "fb4032ef5e669bb678e5359c0cc8517e83548c8f6ebe8a8833cbd9a1a00ecd46"
    cnpj_aberto_url: str = "https://cnpjaberto.com.br/api"
    
    # Performance
    batch_size: int = 500
    max_concurrent_requests: int = 50
    rate_limit_per_minute: int = 60
    request_timeout: int = 30
    max_retries: int = 3
    
    # Logs
    log_level: str = "INFO"
    log_file: str = "logs/detec.log"
    
    # Limits
    max_cnpjs_per_request: int = 5000
    default_user_credits: int = 1000
    
    class Config:
        env_file = ".env"
        extra = "ignore"  # Mudar de 'forbid' para 'ignore'

settings = Settings()
