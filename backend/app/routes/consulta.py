"""
DETEC CNPJ SaaS - Rotas de Consulta
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel

from ..database import get_db
from ..auth import get_current_user
from ..models import User, ConsultaLog
from ..cnpj_service import cnpj_service

router = APIRouter(prefix="/api/consulta", tags=["Consulta"])

class BuscaRequest(BaseModel):
    uf: str
    capital_minimo: Optional[float] = None
    capital_maximo: Optional[float] = None
    limite: int = 50

class GerarRequest(BaseModel):
    ufs: List[str]
    capital_minimo: Optional[float] = None
    capital_maximo: Optional[float] = None
    limite: int = 50

class ConsultaManualRequest(BaseModel):
    cnpjs: List[str]

class ConsultaResponse(BaseModel):
    total_consultados: int
    resultados: List[dict]

@router.post("/buscar")
async def buscar_cnpjs(
    request: BuscaRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.credits < request.limite:
        raise HTTPException(status_code=403, detail="Créditos insuficientes")
    
    capital_min = request.capital_minimo or 0
    capital_max = request.capital_maximo or 0
    
    resultados = await cnpj_service.buscar_por_uf(
        uf=request.uf,
        limite=request.limite,
        capital_min=capital_min,
        capital_max=capital_max
    )
    
    for empresa in resultados:
        log = ConsultaLog(
            user_id=current_user.id,
            cnpj=empresa.get("cnpj", ""),
            razao_social=empresa.get("razao_social", ""),
            capital_social=empresa.get("capital_social", 0),
            uf=request.uf,
            telefone=empresa.get("telefone", ""),
            email=empresa.get("email", ""),
            atende_filtros=True,
            consulta_time_ms=0
        )
        db.add(log)
    
    current_user.credits -= len(resultados)
    db.commit()
    
    return ConsultaResponse(
        total_consultados=len(resultados),
        resultados=resultados
    )

@router.post("/gerar")
async def gerar_cnpjs(
    request: GerarRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.credits < request.limite * len(request.ufs):
        raise HTTPException(status_code=403, detail="Créditos insuficientes")
    
    resultados = []
    for uf in request.ufs:
        empresas = await cnpj_service.buscar_por_uf(
            uf=uf,
            limite=request.limite // len(request.ufs) + 1,
            capital_min=request.capital_minimo or 0,
            capital_max=request.capital_maximo or 0
        )
        resultados.extend(empresas)
    
    current_user.credits -= len(resultados)
    db.commit()
    
    return ConsultaResponse(
        total_consultados=len(resultados),
        resultados=resultados
    )

@router.post("/manual")
async def consulta_manual(
    request: ConsultaManualRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.credits < len(request.cnpjs):
        raise HTTPException(status_code=403, detail="Créditos insuficientes")
    
    resultados = await cnpj_service.consultar_lote(request.cnpjs)
    
    current_user.credits -= len(resultados)
    db.commit()
    
    return ConsultaResponse(
        total_consultados=len(resultados),
        resultados=resultados
    )

@router.get("/estatisticas")
async def get_estatisticas(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retorna estatísticas da base de CNPJs"""
    from ..models import CnpjCadastro
    from sqlalchemy import func
    
    total = db.query(CnpjCadastro).count()
    com_capital = db.query(CnpjCadastro).filter(CnpjCadastro.capital_social > 0).count()
    com_socio = db.query(CnpjCadastro).filter(CnpjCadastro.socio_majoritario != "").count()
    com_telefone = db.query(CnpjCadastro).filter(CnpjCadastro.telefone != "").count()
    
    ultima = db.query(func.max(CnpjCadastro.data_atualizacao)).scalar()
    
    return {
        "total": total,
        "com_capital": com_capital,
        "com_socio": com_socio,
        "com_telefone": com_telefone,
        "ultima_atualizacao": ultima.strftime("%d/%m/%Y %H:%M") if ultima else "N/A"
    }
