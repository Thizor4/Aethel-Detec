"""
DETEC CNPJ SaaS - Rotas Administrativas
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from ..database import get_db
from ..auth import get_current_user
from ..models import User
from ..license_manager import LicenseManager

router = APIRouter(prefix="/api/admin", tags=["Admin"])

class LicenseCreateRequest(BaseModel):
    email: str
    nome_empresa: str
    plano: str = "basic"
    dias_validade: int = 30

class LicenseRenewRequest(BaseModel):
    license_key: str
    dias: int = 30

@router.post("/create-license")
async def create_license(
    data: LicenseCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Cria uma nova licença (apenas admin)"""
    
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Acesso negado. Apenas administradores.")
    
    resultado = LicenseManager.criar_licenca(
        db=db,
        email=data.email,
        nome_empresa=data.nome_empresa,
        plano=data.plano,
        dias_validade=data.dias_validade
    )
    
    return resultado

@router.get("/licenses")
async def list_licenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Lista todas as licenças (apenas admin)"""
    
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Acesso negado. Apenas administradores.")
    
    licencas = db.query(User).filter(User.license_key.isnot(None)).all()
    
    return [{
        "id": l.id,
        "email": l.email,
        "nome_empresa": "Cliente",
        "plano": l.plan,
        "license_key": l.license_key,
        "validade": l.license_expires_at.strftime("%Y-%m-%d") if l.license_expires_at else None,
        "status": "Ativa" if l.is_active else "Inativa",
        "creditos_restantes": l.credits,
        "consultas_usadas": l.consultas_usadas,
        "max_consultas": l.max_consultas,
        "criado_em": l.created_at.strftime("%Y-%m-%d") if l.created_at else None
    } for l in licencas]

@router.post("/renew-license")
async def renew_license(
    data: LicenseRenewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Renova uma licença (apenas admin)"""
    
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Acesso negado. Apenas administradores.")
    
    return LicenseManager.renovar_licenca(db, data.license_key, data.dias)

@router.delete("/deactivate-license/{license_key}")
async def deactivate_license(
    license_key: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Desativa uma licença (apenas admin)"""
    
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Acesso negado. Apenas administradores.")
    
    return LicenseManager.desativar_licenca(db, license_key)
