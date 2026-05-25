#!/usr/bin/env python3
"""
Script de Importação de CNPJs - Mapeamento Específico
"""

import os
import sys
import pandas as pd
import re
from datetime import datetime

sys.path.insert(0, '/home/usuario/detec-cnpj/backend')

from app.database import SessionLocal
from app.models import CnpjCadastro
from loguru import logger

def limpar_cnpj(valor):
    if pd.isna(valor):
        return ""
    cnpj = re.sub(r'\D', '', str(valor))
    return cnpj if len(cnpj) == 14 else ""

def limpar_texto(valor):
    if pd.isna(valor):
        return ""
    return str(valor).strip()

def extrair_numero(valor):
    if pd.isna(valor):
        return 0
    # Remover R$ e espaços
    valor_str = str(valor).replace('R$', '').replace('.', '').strip()
    try:
        return float(valor_str.replace(',', '.'))
    except:
        return 0

def importar_arquivo(caminho_arquivo, uf_origem, ano_mes):
    """Importa um arquivo com o mapeamento específico"""
    try:
        # Tentar ler com diferentes delimitadores
        df = None
        for sep in [',', ';', '\t']:
            try:
                df = pd.read_csv(caminho_arquivo, encoding='utf-8', sep=sep)
                if len(df.columns) > 5:
                    break
            except:
                continue
        
        if df is None or len(df) == 0:
            logger.error(f"Não foi possível ler: {caminho_arquivo}")
            return 0
        
        logger.info(f"Arquivo: {os.path.basename(caminho_arquivo)} - {len(df)} linhas")
        
        # Mapeamento das colunas
        colunas = {
            'cnpj': 'CNPJ',
            'razao_social': 'RAZAO SOCIAL',
            'nome_fantasia': 'NOME FANTASIA',
            'situacao_cadastral': 'SIT CADASTRAL',
            'uf': 'UF',
            'municipio': 'MUNICIPIO',
            'bairro': 'BAIRRO',
            'logradouro': 'LOGRADOURO',
            'numero': 'NUMERO',
            'cep': 'CEP',
            'telefone': 'DDD TELEFONE 1',
            'email': 'CORREIO ELETRONICO',
            'capital_social': 'CAPITAL SOCIAL EMPRESA',
            'porte': 'PORTE EMPRESA',
            'socios': 'SOCIOS'
        }
        
        db = SessionLocal()
        inseridos = 0
        total_linhas = len(df)
        
        for idx, row in df.iterrows():
            cnpj = limpar_cnpj(row.get('CNPJ'))
            if not cnpj:
                continue
            
            # Verificar se já existe
            existente = db.query(CnpjCadastro).filter_by(cnpj=cnpj).first()
            if existente:
                continue
            
            # Extrair UF (priorizar coluna UF, senão usar da pasta)
            uf = limpar_texto(row.get('UF'))
            if not uf:
                uf = uf_origem[:2]
            
            # Criar registro
            registro = CnpjCadastro(
                cnpj=cnpj,
                razao_social=limpar_texto(row.get('RAZAO SOCIAL')),
                nome_fantasia=limpar_texto(row.get('NOME FANTASIA')),
                situacao_cadastral=limpar_texto(row.get('SIT CADASTRAL')),
                uf=uf,
                municipio=limpar_texto(row.get('MUNICIPIO')),
                bairro=limpar_texto(row.get('BAIRRO')),
                logradouro=limpar_texto(row.get('LOGRADOURO')),
                numero=limpar_texto(row.get('NUMERO')),
                cep=limpar_texto(row.get('CEP')),
                telefone=limpar_texto(row.get('DDD TELEFONE 1')),
                email=limpar_texto(row.get('CORREIO ELETRONICO')),
                capital_social=extrair_numero(row.get('CAPITAL SOCIAL EMPRESA')),
                porte=limpar_texto(row.get('PORTE EMPRESA')),
                socio_majoritario=limpar_texto(row.get('SOCIOS')),
                fonte=f"{uf}_{ano_mes}",
                data_atualizacao=datetime.now()
            )
            
            db.add(registro)
            inseridos += 1
            
            if inseridos % 1000 == 0:
                db.commit()
                logger.info(f"  Progresso: {inseridos}/{total_linhas} inseridos")
        
        db.commit()
        db.close()
        
        logger.info(f"✅ {os.path.basename(caminho_arquivo)}: {inseridos} CNPJs importados")
        return inseridos
        
    except Exception as e:
        logger.error(f"Erro em {caminho_arquivo}: {e}")
        return 0

def importar_todos():
    BASE_DIR = "/home/usuario/detec-cnpj/data/estados"
    
    logger.info("=" * 60)
    logger.info("🚀 INICIANDO IMPORTAÇÃO DE CNPJs")
    logger.info("=" * 60)
    
    if not os.path.exists(BASE_DIR):
        logger.error(f"Diretório não encontrado: {BASE_DIR}")
        return
    
    total_global = 0
    estados = [d for d in os.listdir(BASE_DIR) if os.path.isdir(os.path.join(BASE_DIR, d))]
    
    logger.info(f"📁 Estados encontrados: {len(estados)}")
    
    for uf_pasta in sorted(estados):
        caminho_uf = os.path.join(BASE_DIR, uf_pasta)
        logger.info(f"\n📌 Processando: {uf_pasta}")
        
        total_estado = 0
        
        for arquivo in os.listdir(caminho_uf):
            if arquivo.endswith('.csv') or arquivo.endswith('.xlsx'):
                caminho_completo = os.path.join(caminho_uf, arquivo)
                inseridos = importar_arquivo(caminho_completo, uf_pasta, "2022")
                total_estado += inseridos
                total_global += inseridos
        
        logger.info(f"📊 Estado {uf_pasta}: {total_estado} CNPJs importados")
    
    logger.info("\n" + "=" * 60)
    logger.info(f"✅ IMPORTAÇÃO CONCLUÍDA!")
    logger.info(f"📊 Total de CNPJs importados: {total_global}")
    logger.info("=" * 60)

if __name__ == "__main__":
    importar_todos()
