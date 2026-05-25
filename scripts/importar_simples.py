#!/usr/bin/env python3
"""
Importação Simplificada - Apenas colunas que existem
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

BASE_DIR = "/home/usuario/detec-cnpj/data/estados"

def limpar_cnpj(valor):
    if pd.isna(valor):
        return ""
    cnpj = re.sub(r'\D', '', str(valor))
    return cnpj if len(cnpj) == 14 else ""

def limpar_texto(valor, max_len=200):
    if pd.isna(valor):
        return ""
    return str(valor).strip()[:max_len]

def extrair_numero(valor):
    if pd.isna(valor):
        return 0
    try:
        if isinstance(valor, (int, float)):
            return float(valor)
        valor_str = str(valor).replace('R$', '').replace('.', '').replace(',', '.').strip()
        return float(valor_str) if valor_str else 0
    except:
        return 0

def identificar_coluna_cnpj(df):
    """Encontra a coluna que contém CNPJ"""
    for col in df.columns:
        col_lower = str(col).lower()
        if 'cnpj' in col_lower or 'cnp' in col_lower:
            # Verificar se tem valores com 14 dígitos
            amostra = df[col].dropna().astype(str).head(5).tolist()
            for val in amostra:
                if len(re.sub(r'\D', '', val)) == 14:
                    return col
    return df.columns[0]  # Primeira coluna como fallback

def importar_arquivo(caminho_arquivo, uf_origem):
    """Importa um arquivo para o banco"""
    try:
        # Ler arquivo
        df = None
        for sep in [',', ';', '\t']:
            try:
                df = pd.read_csv(caminho_arquivo, encoding='utf-8', sep=sep, low_memory=False)
                if len(df.columns) > 1:
                    break
            except:
                continue
        
        if df is None:
            try:
                df = pd.read_excel(caminho_arquivo, engine='openpyxl')
            except:
                logger.error(f"Não foi possível ler: {caminho_arquivo}")
                return 0
        
        # Identificar coluna de CNPJ
        col_cnpj = identificar_coluna_cnpj(df)
        logger.info(f"📋 Coluna CNPJ identificada: {col_cnpj}")
        
        db = SessionLocal()
        inseridos = 0
        total_linhas = len(df)
        
        for idx, row in df.iterrows():
            cnpj = limpar_cnpj(row.get(col_cnpj))
            if not cnpj:
                continue
            
            # Verificar se já existe
            existente = db.query(CnpjCadastro).filter_by(cnpj=cnpj).first()
            if existente:
                continue
            
            # Extrair UF da pasta se não tiver na planilha
            uf = uf_origem[:2] if uf_origem else ''
            
            # Tentar encontrar razão social
            razao_social = ''
            for col in df.columns:
                if 'razao' in str(col).lower() or 'nome' in str(col).lower() or 'empresa' in str(col).lower():
                    razao_social = limpar_texto(row.get(col))
                    if razao_social:
                        break
            
            # Tentar encontrar telefone
            telefone = ''
            for col in df.columns:
                if 'telefone' in str(col).lower() or 'fone' in str(col).lower() or 'celular' in str(col).lower():
                    telefone = limpar_texto(row.get(col), 50)
                    if telefone:
                        break
            
            # Tentar encontrar sócio
            socio = ''
            for col in df.columns:
                if 'socio' in str(col).lower() or 'sócio' in str(col).lower() or 'responsavel' in str(col).lower():
                    socio = limpar_texto(row.get(col))
                    if socio:
                        break
            
            # Criar registro
            registro = CnpjCadastro(
                cnpj=cnpj,
                razao_social=razao_social,
                uf=uf,
                telefone=telefone,
                socio_majoritario=socio,
                capital_social=extrair_numero(row.get(col_cnpj)) if 'capital' not in str(df.columns).lower() else 0,
                situacao_cadastral='ATIVA',
                fonte='importacao'
            )
            
            db.add(registro)
            inseridos += 1
            
            if inseridos % 1000 == 0:
                db.commit()
                logger.info(f"  Progresso: {inseridos} inseridos...")
        
        db.commit()
        db.close()
        
        logger.info(f"✅ {os.path.basename(caminho_arquivo)}: {inseridos} CNPJs")
        return inseridos
        
    except Exception as e:
        logger.error(f"Erro em {caminho_arquivo}: {e}")
        return 0

def main():
    logger.info("=" * 60)
    logger.info("🚀 IMPORTAÇÃO SIMPLIFICADA")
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
        
        for arquivo in os.listdir(caminho_uf):
            if arquivo.endswith('.csv') or arquivo.endswith('.xlsx'):
                caminho = os.path.join(caminho_uf, arquivo)
                total_global += importar_arquivo(caminho, uf_pasta)
    
    logger.info("\n" + "=" * 60)
    logger.info(f"✅ IMPORTAÇÃO CONCLUÍDA!")
    logger.info(f"📊 Total de CNPJs importados: {total_global}")
    logger.info("=" * 60)

if __name__ == "__main__":
    main()
