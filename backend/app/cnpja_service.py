"""
DETEC CNPJ SaaS - Serviço de Consulta CNPJá via API REST
"""

import httpx
import asyncio
from typing import Dict, List, Optional
from loguru import logger

class CNPJáService:
    def __init__(self):
        self.api_key = "8bcf85a5-9a56-4f7b-80be-83cc831fe098-d6689642-c7ad-40cf-b04d-4278f228cfda"
        self.base_url = "https://api.cnpja.com.br"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    async def buscar_por_filtros(self, 
                                  uf: str = None,
                                  capital_min: float = 0,
                                  capital_max: float = 0,
                                  limite: int = 50) -> List[Dict]:
        """
        Busca CNPJs usando filtros avançados da CNPJá
        """
        try:
            logger.info(f"🔍 Buscando até {limite} CNPJs - UF: {uf}, Capital: R$ {capital_min:,.2f} a R$ {capital_max:,.2f}")
            
            # Construir parâmetros de busca
            params = {
                "limit": min(limite, 1000)  # Limite máximo por requisição
            }
            
            if uf:
                params["uf"] = uf
            
            if capital_min > 0:
                params["company.equity.gte"] = capital_min
            
            if capital_max > 0:
                params["company.equity.lte"] = capital_max
            
            # Buscar na CNPJá
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(
                    f"{self.base_url}/v1/offices",
                    headers=self.headers,
                    params=params
                )
                
                if response.status_code == 200:
                    data = response.json()
                    results = data.get("results", [])
                    logger.info(f"✅ Encontrados {len(results)} CNPJs")
                    
                    # Processar resultados
                    empresas = []
                    for item in results:
                        empresa = self._parse_office(item)
                        empresas.append(empresa)
                    
                    return empresas
                else:
                    logger.error(f"❌ Erro na busca: {response.status_code} - {response.text}")
                    return []
                    
        except Exception as e:
            logger.error(f"❌ Erro na busca: {e}")
            return []
    
    async def consultar_cnpj(self, cnpj: str) -> Optional[Dict]:
        """Consulta um CNPJ específico"""
        try:
            cnpj_limpo = cnpj.replace(".", "").replace("/", "").replace("-", "")
            logger.info(f"🔍 Consultando CNPJ: {cnpj_limpo}")
            
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(
                    f"{self.base_url}/v1/offices/{cnpj_limpo}",
                    headers=self.headers
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return self._parse_office(data)
                else:
                    logger.warning(f"❌ CNPJ {cnpj} não encontrado")
                    return None
                
        except Exception as e:
            logger.error(f"❌ Erro ao consultar {cnpj}: {e}")
            return None
    
    async def consultar_lote(self, cnpjs: List[str]) -> List[Dict]:
        """Consulta múltiplos CNPJs"""
        resultados = []
        for cnpj in cnpjs:
            dados = await self.consultar_cnpj(cnpj)
            if dados:
                resultados.append(dados)
            await asyncio.sleep(0.2)  # Respeitar rate limit
        return resultados
    
    def _parse_office(self, data: dict) -> dict:
        """Parse da resposta da CNPJá"""
        
        # Extrair dados da empresa
        company = data.get("company", {})
        address = data.get("address", {})
        
        # Extrair sócios
        socios = []
        socio_majoritario = ""
        
        members = company.get("members", [])
        for member in members[:5]:
            person = member.get("person", {})
            socio = {
                "nome": person.get("name", ""),
                "qualificacao": member.get("role", ""),
            }
            socios.append(socio)
            
            # Primeiro sócio é o majoritário
            if not socio_majoritario and socio.get("nome"):
                socio_majoritario = socio.get("nome")
        
        # Capital social
        capital = company.get("equity", 0)
        if capital is None:
            capital = 0
        
        return {
            "cnpj": data.get("taxId", ""),
            "razao_social": company.get("name", ""),
            "nome_fantasia": data.get("alias", ""),
            "capital_social": float(capital),
            "situacao_cadastral": "ATIVA" if data.get("status") == "ACTIVE" else data.get("status", ""),
            "data_inicio_atividade": company.get("founded", ""),
            "porte": company.get("size", ""),
            "endereco": {
                "logradouro": address.get("street", ""),
                "numero": address.get("number", ""),
                "complemento": address.get("complement", ""),
                "cep": address.get("postalCode", ""),
                "bairro": address.get("neighborhood", ""),
                "municipio": address.get("city", ""),
                "uf": address.get("state", "")
            },
            "telefone": data.get("phone", ""),
            "email": data.get("email", ""),
            "socios": socios,
            "socio_majoritario": socio_majoritario,
            "fonte": "CNPJá"
        }

# Instância global
cnpja_service = CNPJáService()
