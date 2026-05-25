"""
DETEC CNPJ SaaS - Sistema de Gerenciamento de Licenças
"""

import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Dict
from sqlalchemy.orm import Session
from .models import User

class LicenseManager:
    
    @staticmethod
    def gerar_license_key() -> str:
        """Gera uma chave de licença única"""
        return f"DTEC-{secrets.token_hex(8).upper()}-{secrets.token_hex(4).upper()}"
    
    @staticmethod
    def criar_licenca(db: Session, 
                       email: str, 
                       nome_empresa: str,
                       plano: str = "basic",
                       dias_validade: int = 30) -> Dict:
        """Cria uma nova licença para um cliente"""
        
        license_key = LicenseManager.gerar_license_key()
        
        limites = {
            "basic": {"max_consultas": 5000, "dias": 30},
            "pro": {"max_consultas": 50000, "dias": 90},
            "enterprise": {"max_consultas": 500000, "dias": 365}
        }
        
        limite = limites.get(plano, limites["basic"])
        
        username_base = email.split('@')[0].replace('.', '_').replace('-', '_')
        username = f"{username_base}_{secrets.token_hex(4)}"
        
        cliente = User(
            username=username,
            email=email,
            hashed_password=LicenseManager._hash_password(license_key),
            is_admin=False,
            is_active=True,
            credits=limite["max_consultas"],
            plan=plano,
            license_key=license_key,
            license_expires_at=datetime.now() + timedelta(days=limite["dias"]),
            max_consultas=limite["max_consultas"],
            consultas_usadas=0
        )
        
        db.add(cliente)
        db.commit()
        db.refresh(cliente)
        
        return {
            "license_key": license_key,
            "email": email,
            "nome_empresa": nome_empresa,
            "plano": plano,
            "validade_dias": limite["dias"],
            "limite_consultas": limite["max_consultas"],
            "cliente_id": cliente.id
        }
    
    @staticmethod
    def validar_licenca(db: Session, license_key: str) -> bool:
        """Valida se uma licença é ativa e válida"""
        
        cliente = db.query(User).filter(
            User.license_key == license_key,
            User.is_active == True
        ).first()
        
        if not cliente:
            return False
        
        if cliente.license_expires_at and cliente.license_expires_at < datetime.now():
            return False
        
        if cliente.credits <= 0:
            return False
        
        return True
    
    @staticmethod
    def renovar_licenca(db: Session, license_key: str, dias: int = 30) -> Dict:
        """Renova uma licença existente"""
        
        cliente = db.query(User).filter(User.license_key == license_key).first()
        
        if not cliente:
            return {"success": False, "error": "Licença não encontrada"}
        
        nova_data = datetime.now() + timedelta(days=dias)
        cliente.license_expires_at = nova_data
        db.commit()
        
        return {
            "success": True,
            "nova_validade": nova_data.strftime("%Y-%m-%d"),
            "dias_adicionados": dias
        }
    
    @staticmethod
    def desativar_licenca(db: Session, license_key: str) -> Dict:
        """Desativa uma licença"""
        
        cliente = db.query(User).filter(User.license_key == license_key).first()
        
        if not cliente:
            return {"success": False, "error": "Licença não encontrada"}
        
        cliente.is_active = False
        db.commit()
        
        return {"success": True}
    
    @staticmethod
    def _hash_password(password: str) -> str:
        """Hash simples para senha da licença"""
        return hashlib.sha256(f"detec_{password}_salt".encode()).hexdigest()
