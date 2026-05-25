"""
DETEC CNPJ SaaS - Agente IA de Busca Inteligente
"""

import re
import requests
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from loguru import logger
from .models import CnpjCadastro

class AgenteBuscaIA:
    
    def __init__(self, db: Session):
        self.db = db
    
    def _limpar_cnpj(self, cnpj: str) -> str:
        cnpj_limpo = re.sub(r'\D', '', str(cnpj))
        return cnpj_limpo if len(cnpj_limpo) == 14 else ""
    
    def _buscar_api(self, cnpj: str) -> Optional[Dict]:
        try:
            response = requests.get(f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}", timeout=15)
            if response.status_code == 200:
                data = response.json()
                socios = data.get('qsa', [])
                socio_majoritario = socios[0].get('nome_socio', '') if socios else ''
                telefone = data.get('ddd_telefone_1', '')
                return {
                    'cnpj': data.get('cnpj', ''),
                    'razao_social': data.get('razao_social', ''),
                    'capital_social': float(data.get('capital_social', 0) or 0),
                    'situacao_cadastral': data.get('situacao_cadastral', ''),
                    'uf': data.get('uf', ''),
                    'municipio': data.get('municipio', ''),
                    'telefone': re.sub(r'\D', '', telefone),
                    'email': data.get('email', ''),
                    'socio_majoritario': socio_majoritario,
                    'fonte': 'api'
                }
        except:
            pass
        return None
    
    def _atualizar_banco(self, dados: dict) -> bool:
        try:
            existente = self.db.query(CnpjCadastro).filter_by(cnpj=dados['cnpj']).first()
            if existente:
                existente.capital_social = dados.get('capital_social', 0)
                existente.socio_majoritario = dados.get('socio_majoritario', '')
                existente.telefone = dados.get('telefone', '')
                existente.email = dados.get('email', '')
                existente.uf = dados.get('uf', '')
                existente.municipio = dados.get('municipio', '')
                existente.situacao_cadastral = dados.get('situacao_cadastral', '')
            else:
                novo = CnpjCadastro(**dados)
                self.db.add(novo)
            self.db.commit()
            return True
        except Exception as e:
            logger.error(f"Erro ao atualizar: {e}")
            self.db.rollback()
            return False
    
    def buscar_cnpj(self, cnpj: str, forcar_api: bool = False) -> Dict:
        cnpj_limpo = self._limpar_cnpj(cnpj)
        if not cnpj_limpo:
            return {"encontrado": False, "erro": "CNPJ inválido"}
        
        if not forcar_api:
            local = self.db.query(CnpjCadastro).filter_by(cnpj=cnpj_limpo).first()
            if local:
                return {
                    "encontrado": True,
                    "cnpj": local.cnpj,
                    "razao_social": local.razao_social or "",
                    "capital_social": local.capital_social or 0,
                    "uf": local.uf or "",
                    "telefone": local.telefone or "",
                    "email": local.email or "",
                    "socio_majoritario": local.socio_majoritario or "",
                    "fonte": "banco_local"
                }
        
        api_dados = self._buscar_api(cnpj_limpo)
        if api_dados:
            self._atualizar_banco(api_dados)
            return {
                "encontrado": True,
                "cnpj": api_dados.get('cnpj'),
                "razao_social": api_dados.get('razao_social'),
                "capital_social": api_dados.get('capital_social'),
                "uf": api_dados.get('uf'),
                "telefone": api_dados.get('telefone'),
                "email": api_dados.get('email'),
                "socio_majoritario": api_dados.get('socio_majoritario'),
                "fonte": "api"
            }
        
        return {"encontrado": False, "erro": "CNPJ não encontrado"}
    
    def buscar_lote(self, cnpjs: List[str]) -> List[Dict]:
        resultados = []
        for cnpj in cnpjs:
            resultado = self.buscar_cnpj(cnpj)
            resultados.append(resultado)
        return resultados
