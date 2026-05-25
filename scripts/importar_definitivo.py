#!/usr/bin/env python3
"""
Importação Definitiva com Agente IA Autocorretivo
"""

import sys
sys.path.insert(0, '/home/usuario/detec-cnpj/backend')

from app.database import SessionLocal
from app.agente_auto_corretivo import processar_todos_arquivos
from loguru import logger

def main():
    logger.info("=" * 60)
    logger.info("🚀 IMPORTAÇÃO DEFINITIVA COM AGENTE IA")
    logger.info("=" * 60)
    
    db = SessionLocal()
    total = processar_todos_arquivos(db)
    db.close()
    
    logger.info("\n" + "=" * 60)
    logger.info(f"✅ IMPORTAÇÃO CONCLUÍDA!")
    logger.info(f"📊 Total de CNPJs importados: {total}")
    logger.info("=" * 60)

if __name__ == "__main__":
    main()
