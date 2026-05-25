"""
DETEC CNPJ SaaS - Rotas de Consulta Local
Busca em todo o banco de dados, independente do capital social
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional, List
from pydantic import BaseModel

from ..database import get_db
from ..auth import get_current_user
from ..models import User, CnpjCadastro

router = APIRouter(prefix="/api/consulta-local", tags=["Consulta Local"])

class BuscaLocalRequest(BaseModel):
    uf: Optional[str] = None
    capital_minimo: Optional[float] = None
    capital_maximo: Optional[float] = None
    socio_nome: Optional[str] = None
    situacao: Optional[str] = None
    limite: int = 50

class ConsultaResponse(BaseModel):
    total_consultados: int
    resultados: List[dict]

@router.get("/ping")
async def ping():
    return {"message": "pong"}

@router.post("/buscar")
async def buscar_local(
    request: BuscaLocalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Busca CNPJs no banco local com filtros - TODOS OS ESTADOS"""
    
    query = db.query(CnpjCadastro)
    
    # Aplicar filtro de UF (se informado)
    if request.uf:
        query = query.filter(CnpjCadastro.uf == request.uf)
    
    # Aplicar filtro de capital (apenas se valores forem fornecidos e maiores que 0)
    # IMPORTANTE: Só aplica filtro se o usuário informar valores positivos
    if request.capital_minimo and request.capital_minimo > 0:
        query = query.filter(CnpjCadastro.capital_social >= request.capital_minimo)
    
    if request.capital_maximo and request.capital_maximo > 0:
        query = query.filter(CnpjCadastro.capital_social <= request.capital_maximo)
    
    # Aplicar filtro de sócio
    if request.socio_nome:
        query = query.filter(CnpjCadastro.socio_majoritario.ilike(f"%{request.socio_nome}%"))
    
    # Aplicar filtro de situação
    if request.situacao:
        query = query.filter(CnpjCadastro.situacao_cadastral == request.situacao)
    
    # Ordenar por capital social (maior primeiro) - CNPJs com capital zero vão para o final
    query = query.order_by(CnpjCadastro.capital_social.desc())
    
    # Limitar resultados
    query = query.limit(request.limite)
    
    resultados = query.all()
    
    # Formatar resultados
    resultados_formatados = []
    for r in resultados:
        resultados_formatados.append({
            "cnpj": r.cnpj,
            "cnpj_formatado": f"{r.cnpj[:2]}.{r.cnpj[2:5]}.{r.cnpj[5:8]}/{r.cnpj[8:12]}-{r.cnpj[12:14]}",
            "razao_social": r.razao_social or "",
            "capital_social": r.capital_social or 0,
            "capital_formatado": f"R$ {r.capital_social:,.2f}" if r.capital_social else "R$ 0,00",
            "uf": r.uf or "",
            "cidade": r.municipio or "",
            "telefone": r.telefone or "",
            "email": r.email or "",
            "socio_majoritario": r.socio_majoritario or "",
            "situacao": r.situacao_cadastral or "ATIVA"
        })
    
    return ConsultaResponse(
        total_consultados=len(resultados_formatados),
        resultados=resultados_formatados
    )
