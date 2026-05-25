"""
DETEC CNPJ SaaS - Rotas de Consulta com Agente IA
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from typing import List, Optional
import re
import requests
import asyncio

from ..database import get_db
from ..auth import get_current_user
from ..models import User, CnpjCadastro

router = APIRouter(prefix="/api/consulta-ia", tags=["Consulta IA"])

class BuscaRequest(BaseModel):
    cnpj: str
    forcar_api: bool = False

class BuscaLoteRequest(BaseModel):
    cnpjs: List[str]
    forcar_api: bool = False

class GerarLoteRequest(BaseModel):
    uf: str
    quantidade: int

@router.get("/ping")
async def ping():
    return {"message": "pong"}

@router.post("/buscar")
async def buscar_cnpj(
    request: BuscaRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Busca CNPJ - banco local primeiro, depois API"""
    
    cnpj_limpo = re.sub(r'\D', '', request.cnpj)
    if len(cnpj_limpo) != 14:
        return {"encontrado": False, "erro": "CNPJ inválido"}
    
    if current_user.credits < 1:
        raise HTTPException(status_code=403, detail="Créditos insuficientes")
    
    # Buscar no banco local
    if not request.forcar_api:
        local = db.query(CnpjCadastro).filter_by(cnpj=cnpj_limpo).first()
        if local and local.razao_social:
            current_user.credits -= 1
            db.commit()
            return {
                "encontrado": True,
                "cnpj": local.cnpj,
                "cnpj_formatado": f"{local.cnpj[:2]}.{local.cnpj[2:5]}.{local.cnpj[5:8]}/{local.cnpj[8:12]}-{local.cnpj[12:14]}",
                "razao_social": local.razao_social or "",
                "capital_social": local.capital_social or 0,
                "capital_formatado": f"R$ {local.capital_social:,.2f}" if local.capital_social else "R$ 0,00",
                "uf": local.uf or "",
                "cidade": local.municipio or "",
                "telefone": local.telefone or "",
                "email": local.email or "",
                "socio_majoritario": local.socio_majoritario or "",
                "fonte": "banco_local"
            }
    
    # Buscar na API
    try:
        response = requests.get(f"https://brasilapi.com.br/api/cnpj/v1/{cnpj_limpo}", timeout=15)
        if response.status_code == 200:
            data = response.json()
            
            socios = data.get('qsa', [])
            socio_majoritario = socios[0].get('nome_socio', '') if socios else ''
            telefone_socio = ''
            email_socio = ''
            if socios:
                telefone_socio = socios[0].get('telefone', '') or data.get('ddd_telefone_1', '')
                email_socio = socios[0].get('email', '') or data.get('email', '')
            
            capital = float(data.get('capital_social', 0) or 0)
            telefone = data.get('ddd_telefone_1', '')
            
            # Atualizar ou inserir no banco
            existente = db.query(CnpjCadastro).filter_by(cnpj=cnpj_limpo).first()
            if existente:
                existente.razao_social = data.get('razao_social', '')
                existente.capital_social = capital
                existente.socio_majoritario = socio_majoritario
                existente.telefone = telefone
                existente.email = data.get('email', '')
                existente.uf = data.get('uf', '')
                existente.municipio = data.get('municipio', '')
                existente.situacao_cadastral = data.get('situacao_cadastral', '')
            else:
                novo = CnpjCadastro(
                    cnpj=cnpj_limpo,
                    razao_social=data.get('razao_social', ''),
                    capital_social=capital,
                    socio_majoritario=socio_majoritario,
                    telefone=telefone,
                    email=data.get('email', ''),
                    uf=data.get('uf', ''),
                    municipio=data.get('municipio', ''),
                    situacao_cadastral=data.get('situacao_cadastral', ''),
                    fonte='api_brasilapi'
                )
                db.add(novo)
            
            db.commit()
            current_user.credits -= 1
            db.commit()
            
            return {
                "encontrado": True,
                "cnpj": cnpj_limpo,
                "cnpj_formatado": f"{cnpj_limpo[:2]}.{cnpj_limpo[2:5]}.{cnpj_limpo[5:8]}/{cnpj_limpo[8:12]}-{cnpj_limpo[12:14]}",
                "razao_social": data.get('razao_social', ''),
                "capital_social": capital,
                "capital_formatado": f"R$ {capital:,.2f}" if capital else "R$ 0,00",
                "uf": data.get('uf', ''),
                "cidade": data.get('municipio', ''),
                "telefone": telefone,
                "email": data.get('email', ''),
                "socio_majoritario": socio_majoritario,
                "telefone_socio": telefone_socio,
                "email_socio": email_socio,
                "situacao": data.get('situacao_cadastral', ''),
                "fonte": "api_brasilapi"
            }
    except Exception as e:
        return {"encontrado": False, "erro": f"Erro: {str(e)}"}
    
    return {"encontrado": False, "erro": "CNPJ não encontrado"}

@router.post("/buscar-lote")
async def buscar_lote(
    request: BuscaLoteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Busca múltiplos CNPJs em lote"""
    
    if current_user.credits < len(request.cnpjs):
        raise HTTPException(status_code=403, detail="Créditos insuficientes")
    
    resultados = []
    for cnpj in request.cnpjs:
        resultado = await buscar_cnpj(BuscaRequest(cnpj=cnpj, forcar_api=request.forcar_api), db, current_user)
        resultados.append(resultado)
    
    return {"resultados": resultados}

@router.post("/dados-completos")
async def dados_completos(
    request: BuscaRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retorna dados completos do CNPJ"""
    
    cnpj_limpo = re.sub(r'\D', '', request.cnpj)
    if len(cnpj_limpo) != 14:
        return {"encontrado": False, "erro": "CNPJ inválido"}
    
    if current_user.credits < 1:
        raise HTTPException(status_code=403, detail="Créditos insuficientes")
    
    try:
        response = requests.get(f"https://brasilapi.com.br/api/cnpj/v1/{cnpj_limpo}", timeout=15)
        if response.status_code == 200:
            data = response.json()
            
            socios = data.get('qsa', [])
            socios_completos = []
            for socio in socios:
                socios_completos.append({
                    "nome_socio": socio.get('nome_socio', ''),
                    "qualificacao_socio": socio.get('qualificacao_socio', ''),
                    "capital_social": socio.get('capital_social', 0)
                })
            
            dados = {
                "cnpj": cnpj_limpo,
                "cnpj_formatado": f"{cnpj_limpo[:2]}.{cnpj_limpo[2:5]}.{cnpj_limpo[5:8]}/{cnpj_limpo[8:12]}-{cnpj_limpo[12:14]}",
                "razao_social": data.get('razao_social', ''),
                "nome_fantasia": data.get('nome_fantasia', ''),
                "capital_social": float(data.get('capital_social', 0) or 0),
                "capital_formatado": f"R$ {float(data.get('capital_social', 0)):,.2f}" if data.get('capital_social') else "R$ 0,00",
                "situacao_cadastral": data.get('situacao_cadastral', ''),
                "data_inicio_atividade": data.get('data_inicio_atividade', ''),
                "endereco": {
                    "logradouro": data.get('logradouro', ''),
                    "numero": data.get('numero', ''),
                    "complemento": data.get('complemento', ''),
                    "bairro": data.get('bairro', ''),
                    "municipio": data.get('municipio', ''),
                    "uf": data.get('uf', ''),
                    "cep": data.get('cep', '')
                },
                "telefone": data.get('ddd_telefone_1', ''),
                "email": data.get('email', ''),
                "socios": socios_completos,
                "porte": data.get('porte', ''),
                "natureza_juridica": data.get('natureza_juridica', ''),
                "fonte": "api_brasilapi_completa"
            }
            
            # Atualizar banco
            existente = db.query(CnpjCadastro).filter_by(cnpj=cnpj_limpo).first()
            if existente:
                existente.razao_social = dados['razao_social']
                existente.capital_social = dados['capital_social']
                existente.situacao_cadastral = dados['situacao_cadastral']
                existente.telefone = dados['telefone']
                existente.email = dados['email']
                existente.socio_majoritario = socios[0].get('nome_socio', '') if socios else ''
                db.commit()
            
            current_user.credits -= 1
            db.commit()
            
            return {"encontrado": True, "dados": dados}
    except Exception as e:
        pass
    
    return {"encontrado": False, "erro": "CNPJ não encontrado"}

@router.post("/gerar")
async def gerar_cnpjs(
    request: GerarLoteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Gera CNPJs aleatórios com filtros"""
    
    quantidade = min(request.quantidade, 500)
    
    query = db.query(CnpjCadastro)
    if request.uf:
        query = query.filter(CnpjCadastro.uf == request.uf)
    
    query = query.order_by(func.random())
    resultados = query.limit(quantidade).all()
    
    dados = []
    for r in resultados:
        dados.append({
            "cnpj": r.cnpj,
            "cnpj_formatado": f"{r.cnpj[:2]}.{r.cnpj[2:5]}.{r.cnpj[5:8]}/{r.cnpj[8:12]}-{r.cnpj[12:14]}",
            "razao_social": r.razao_social or "",
            "capital_social": r.capital_social or 0,
            "capital_formatado": f"R$ {r.capital_social:,.2f}" if r.capital_social else "R$ 0,00",
            "uf": r.uf or "",
            "telefone": r.telefone or "",
            "socio_majoritario": r.socio_majoritario or ""
        })
    
    return {"total": len(dados), "resultados": dados}
