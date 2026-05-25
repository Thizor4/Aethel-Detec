"""
DETEC CNPJ SaaS - Processador de Lotes
"""

from typing import List, Dict
from .cnpj_service import cnpj_service
from .filters import FiltrosConsulta, FiltroAplicador

class BatchProcessor:
    def __init__(self):
        self.batch_size = 500
        self.max_concurrent = 50
    
    async def process_batch(self, cnpjs: List[str], filtros: FiltrosConsulta) -> List[Dict]:
        """Processa lote de CNPJs"""
        resultados = await cnpj_service.consultar_lote(cnpjs, self.max_concurrent)
        
        aplicador = FiltroAplicador(filtros)
        aprovados = [r for r in resultados if aplicador.aplicar(r)]
        
        return aprovados

batch_processor = BatchProcessor()
