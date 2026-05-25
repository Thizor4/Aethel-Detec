"""
DETEC CNPJ SaaS - Rotas de Licenciamento
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from ..database import get_db
from ..license_manager import LicenseManager

router = APIRouter(prefix="/api/license", tags=["Licenciamento"])

class LicenseActivate(BaseModel):
    license_key: str
    machine_id: str = "web_tenant"

@router.post("/validate")
async def validar_licenca(
    data: LicenseActivate,
    db: Session = Depends(get_db)
):
    """Valida uma licença (uso do cliente)"""
    
    is_valid = LicenseManager.validar_licenca(db, data.license_key)
    
    if is_valid:
        from ..models import User
        cliente = db.query(User).filter(User.license_key == data.license_key).first()
        
        return {
            "valid": True,
            "license_key": data.license_key,
            "plano": cliente.plan if cliente else "basic",
            "creditos_restantes": cliente.credits if cliente else 0,
            "validade": cliente.license_expires_at.strftime("%Y-%m-%d") if cliente and cliente.license_expires_at else None
        }
    
    return {"valid": False, "message": "Licença inválida ou expirada"}

@router.get("/info/{license_key}")
async def info_licenca(
    license_key: str,
    db: Session = Depends(get_db)
):
    """Obtém informações de uma licença"""
    
    from ..models import User
    cliente = db.query(User).filter(User.license_key == license_key).first()
    
    if not cliente:
        raise HTTPException(status_code=404, detail="Licença não encontrada")
    
    return {
        "license_key": cliente.license_key,
        "email": cliente.email,
        "plano": cliente.plan,
        "validade": cliente.license_expires_at.strftime("%Y-%m-%d") if cliente.license_expires_at else None,
        "status": "Ativa" if cliente.is_active else "Inativa",
        "creditos_restantes": cliente.credits,
        "consultas_usadas": cliente.consultas_usadas,
        "limite_consultas": cliente.max_consultas
    }
