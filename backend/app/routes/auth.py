"""
DETEC CNPJ SaaS - Rotas de Autenticação
Endpoints para login, registro e gerenciamento de usuários
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime
from pydantic import BaseModel, EmailStr
from typing import Optional

from ..database import get_db
from ..auth import (
    authenticate_user, create_access_token, get_password_hash,
    generate_api_key, get_current_user
)
from ..models import User
from ..config import settings

router = APIRouter(prefix="/api/auth", tags=["Autenticação"])

# ===== MODELOS PYDANTIC =====
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    plan: Optional[str] = "free"

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    credits: int
    plan: str
    is_active: bool

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    username: str
    email: str
    credits: int
    api_key: str

# ===== ENDPOINTS =====
@router.post("/registro", response_model=UserResponse)
def registrar_usuario(user: UserCreate, db: Session = Depends(get_db)):
    """Registra um novo usuário no sistema"""
    
    # Verificar se usuário já existe
    existing = db.query(User).filter(
        (User.username == user.username) | (User.email == user.email)
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Usuário ou email já existe"
        )
    
    # Criar novo usuário
    novo_user = User(
        username=user.username,
        email=user.email,
        hashed_password=get_password_hash(user.password),
        credits=settings.default_user_credits,
        plan=user.plan,
        api_key=generate_api_key()
    )
    
    db.add(novo_user)
    db.commit()
    db.refresh(novo_user)
    
    return UserResponse(
        id=novo_user.id,
        username=novo_user.username,
       email=novo_user.email,
        credits=novo_user.credits,
        plan=novo_user.plan,
        is_active=novo_user.is_active
    )

@router.post("/login", response_model=LoginResponse)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Login - retorna token JWT e dados do usuário"""
    
    user = authenticate_user(db, form_data.username, form_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Atualizar último login
    user.last_login = datetime.now()
    db.commit()
    
    # Criar token
    access_token = create_access_token(data={"sub": user.username})
    
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        user_id=user.id,
        username=user.username,
        email=user.email,
        credits=user.credits,
        api_key=user.api_key
    )

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Retorna dados do usuário logado"""
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        credits=current_user.credits,
        plan=current_user.plan,
        is_active=current_user.is_active
    )

@router.post("/refresh-api-key")
def refresh_api_key(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Gera uma nova API key para o usuário"""
    current_user.api_key = generate_api_key()
    db.commit()
    return {"api_key": current_user.api_key}
