#!/usr/bin/env python3
"""
Importação Inteligente usando Agente IA
"""

import os
import sys

sys.path.insert(0, '/home/usuario/detec-cnpj/backend')

from app.database import SessionLocal
from app.models import CnpjCadastro
from app.agente_ia_inteligente import agente_ia
from loguru import logger

BASE_DIR = "/home/usuario/detec-cnpj/data/estados"

def importar_todos():
    logger.info("=" * 60)
    logger.info("🚀 IMPORTAÇÃO INTELIGENTE COM AGENTE IA")
    logger.info("=" * 60)
    
    total_global = 0
    
    for uf_pasta in sorted(os.listdir(BASE_DIR)):
        caminho_uf = os.path.join(BASE_DIR, uf_pasta)
        if not os.path.isdir(caminho_uf):
            continue
        
        logger.info(f"\n📌 Processando: {uf_pasta}")
        
        for arquivo in os.listdir(caminho_uf):
            if not (arquivo.endswith('.csv') or arquivo.endswith('.xlsx')):
                continue
            
            caminho_arquivo = os.path.join(caminho_uf, arquivo)
            
            # Agente IA processa o arquivo
            dados = agente_ia.processar_planilha(caminho_arquivo, uf_pasta)
            
            if not dados:
                continue
            
            # Inserir no banco
            db = SessionLocal()
            inseridos = 0
            
            for registro in dados:
                existente = db.query(CnpjCadastro).filter_by(cnpj=registro['cnpj']).first()
                if existente:
                    continue
                
                novo = CnpjCadastro(**registro)
                db.add(novo)
                inseridos += 1
                
                if inseridos % 5000 == 0:
                    db.commit()
                    logger.info(f"  {inseridos} inseridos...")
            
            db.commit()
            db.close()
            
            logger.info(f"✅ {arquivo}: {inseridos} novos CNPJs")
            total_global += inseridos
    
    logger.info("\n" + "=" * 60)
    logger.info(f"✅ IMPORTAÇÃO CONCLUÍDA!")
    logger.info(f"📊 Total de CNPJs importados: {total_global}")
    logger.info("=" * 60)

if __name__ == "__main__":
    importar_todos()
