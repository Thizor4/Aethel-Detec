"""
DETEC CNPJ SaaS - Serviço de Busca com IA
"""

from sqlalchemy.orm import Session
from typing import Dict, List, Optional, Set
from datetime import datetime
from loguru import logger
from .models import CnpjCadastro, ConsultaLog

class BuscaIAService:
    
    def __init__(self, db: Session):
        self.db = db
        self.historico_resultados = set()
        self.carregar_historico()
    
    def carregar_historico(self):
        try:
            logs = self.db.query(ConsultaLog).filter(
                ConsultaLog.created_at > datetime.now().replace(day=1)
            ).all()
            self.historico_resultados = {log.cnpj for log in logs}
        except Exception as e:
            logger.error(f"Erro ao carregar histórico: {e}")
    
    def buscar_com_filtros(self, 
                           uf: str = None,
                           capital_min: float = 0,
                           capital_max: float = 0,
                           socio_nome: str = None,
                           limite: int = 50,
                           evitar_repeticao: bool = True) -> List[Dict]:
        
        query = self.db.query(CnpjCadastro)
        
        if uf:
            query = query.filter(CnpjCadastro.uf == uf)
        
        if capital_min > 0:
            query = query.filter(CnpjCadastro.capital_social >= capital_min)
        
        if capital_max > 0:
            query = query.filter(CnpjCadastro.capital_social <= capital_max)
        
        if socio_nome:
            query = query.filter(CnpjCadastro.socio_majoritario.ilike(f"%{socio_nome}%"))
        
        if evitar_repeticao and self.historico_resultados:
            query = query.filter(~CnpjCadastro.cnpj.in_(self.historico_resultados))
        
        query = query.order_by(CnpjCadastro.capital_social.desc())
        
        resultados = query.limit(limite).all()
        
        return [self._formatar_resultado(r) for r in resultados]
    
    def registrar_consulta(self, user_id: int, cnpjs: List[str], job_id: str = None):
        for cnpj in cnpjs:
            if cnpj not in self.historico_resultados:
                log = ConsultaLog(
                    user_id=user_id,
                    job_id=job_id,
                    cnpj=cnpj,
                    created_at=datetime.now()
                )
                self.db.add(log)
                self.historico_resultados.add(cnpj)
        
        self.db.commit()
    
    def _formatar_resultado(self, empresa: CnpjCadastro) -> Dict:
        return {
            "cnpj": empresa.cnpj,
            "cnpj_formatado": f"{empresa.cnpj[:2]}.{empresa.cnpj[2:5]}.{empresa.cnpj[5:8]}/{empresa.cnpj[8:12]}-{empresa.cnpj[12:14]}",
            "razao_social": empresa.razao_social,
            "capital_social": empresa.capital_social,
            "capital_formatado": f"R$ {empresa.capital_social:,.2f}" if empresa.capital_social else "R$ 0,00",
            "uf": empresa.uf,
            "cidade": empresa.municipio,
            "telefone": empresa.telefone,
            "email": empresa.email,
            "socio_majoritario": empresa.socio_majoritario,
            "socio_cpf": empresa.socio_cpf,
            "situacao": empresa.situacao_cadastral
        }
