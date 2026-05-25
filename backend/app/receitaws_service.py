"""
DETEC CNPJ SaaS - Serviço de Consulta ReceitaWS via Apify
"""

import httpx
import asyncio
import re
import os
from typing import Dict, List, Optional
from loguru import logger

class ReceitaWSService:
    def __init__(self):
        self.token = os.getenv("APIFY_TOKEN", "")
        self.actor_id = "gio21/receitaws-br-scraper"
        self.base_url = "https://api.apify.com/v2/acts"
    
    async def consultar_cnpj(self, cnpj: str) -> Optional[Dict]:
        cnpj_limpo = re.sub(r'\D', '', cnpj)
        
        if not self.token:
            logger.error("APIFY_TOKEN não configurado")
            return None
        
        url = f"{self.base_url}/{self.actor_id}/runs"
        
        async with httpx.AsyncClient(timeout=120) as client:
            try:
                response = await client.post(
                    url,
                    params={"token": self.token},
                    json={"cnpjs": [cnpj_limpo]}
                )
                
                if response.status_code != 201:
                    return None
                
                run_data = response.json()
                run_id = run_data.get("data", {}).get("id")
                
                if not run_id:
                    return None
                
                await asyncio.sleep(8)
                
                result_url = f"{self.base_url}/{self.actor_id}/runs/{run_id}/dataset"
                result_response = await client.get(
                    result_url,
                    params={"token": self.token}
                )
                
                if result_response.status_code == 200:
                    items = result_response.json()
                    if items:
                        return items[0]
                return None
            except Exception as e:
                logger.error(f"Erro: {e}")
                return None
