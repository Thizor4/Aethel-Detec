"""
DETEC CNPJ SaaS - Sistema de Filtros
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime

@dataclass
class FiltrosConsulta:
    capital_minimo: Optional[float] = None
    capital_maximo: Optional[float] = None
    natureza_juridica: Optional[List[str]] = None
    uf: Optional[List[str]] = None
    situacao: Optional[str] = None
    socio_majoritario: Optional[str] = None
    capital_socio_minimo: Optional[float] = None
    possui_telefone: Optional[bool] = None
    possui_email: Optional[bool] = None

class FiltroAplicador:
    def __init__(self, filtros: FiltrosConsulta):
        self.filtros = filtros
    
    def aplicar(self, empresa: Dict) -> bool:
        """Aplica todos os filtros - retorna True se atende TODOS"""
        
        # Se tem erro, não aprova
        if empresa.get("error"):
            return False
        
        # Filtro: Capital Social
        capital = empresa.get("capital_social", 0)
        if self.filtros.capital_minimo and capital < self.filtros.capital_minimo:
            return False
        if self.filtros.capital_maximo and capital > self.filtros.capital_maximo:
            return False
        
        # Filtro: Natureza Jurídica (LTDA é o padrão)
        natureza = empresa.get("natureza_juridica_descricao", "")
        if self.filtros.natureza_juridica:
            if natureza not in self.filtros.natureza_juridica:
                return False
        else:
            # Default: só aceita LTDA
            if "Limitada" not in natureza:
                return False
        
        # Filtro: UF
        if self.filtros.uf:
            uf_empresa = empresa.get("endereco", {}).get("uf", "")
            if uf_empresa not in self.filtros.uf:
                return False
        
        # Filtro: Situação
        if self.filtros.situacao:
            situacao = empresa.get("situacao_cadastral", "")
            if situacao.upper() != self.filtros.situacao.upper():
                return False
        
        # Filtro: Sócio Majoritário
        if self.filtros.socio_majoritario:
            socios = empresa.get("socios", [])
            socio_encontrado = any(
                self.filtros.socio_majoritario.upper() in socio.get("nome", "").upper()
                for socio in socios
            )
            if not socio_encontrado:
                return False
        
        # Filtro: Capital do Sócio
        if self.filtros.capital_socio_minimo:
            socios = empresa.get("socios", [])
            tem_socio_capital = any(
                socio.get("capital_contribuido", 0) >= self.filtros.capital_socio_minimo
                for socio in socios
            )
            if not tem_socio_capital:
                return False
        
        # Filtro: Telefone
        if self.filtros.possui_telefone is not None:
            telefone = empresa.get("telefone", "")
            if self.filtros.possui_telefone and not telefone:
                return False
            if not self.filtros.possui_telefone and telefone:
                return False
        
        # Filtro: Email
        if self.filtros.possui_email is not None:
            email = empresa.get("email", "")
            if self.filtros.possui_email and not email:
                return False
            if not self.filtros.possui_email and email:
                return False
        
        return True
