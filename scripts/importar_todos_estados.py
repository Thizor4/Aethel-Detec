#!/usr/bin/env python3
"""
Script de Importação Massiva de CNPJs por Estado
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
EXTENSOES = ['.xlsx', '.xls', '.csv']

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
    numeros = re.findall(r'[\d,]+', str(valor))
    if numeros:
        num = numeros[0].replace(',', '.')
        try:
            return float(num)
        except:
            return 0
    return 0

def detectar_colunas(df):
    colunas = {col.lower(): col for col in df.columns}
    
    mapeamento = {}
    
    padroes = {
        'cnpj': ['cnpj', 'cnpJ', 'cnp', 'inscricao'],
        'razao_social': ['razao', 'razaosocial', 'razao_social', 'empresa', 'nome_empresa'],
        'capital_social': ['capital', 'capital_social', 'capitalsocial', 'valor_capital'],
        'telefone': ['telefone', 'fone', 'phone', 'celular', 'contato'],
        'socio_majoritario': ['socio', 'sócio', 'proprietario', 'responsavel', 'owner'],
        'municipio': ['cidade', 'municipio', 'município', 'city'],
        'situacao': ['situacao', 'status', 'situação', 'ativo']
    }
    
    for campo, palavras in padroes.items():
        for palavra in palavras:
            for col in colunas:
                if palavra in col:
                    mapeamento[campo] = colunas[col]
                    break
            if campo in mapeamento:
                break
    
    return mapeamento

def importar_arquivo(caminho_arquivo, uf_pasta, ano_mes):
    try:
        if caminho_arquivo.endswith('.xlsx'):
            df = pd.read_excel(caminho_arquivo, engine='openpyxl')
        elif caminho_arquivo.endswith('.xls'):
            df = pd.read_excel(caminho_arquivo)
        elif caminho_arquivo.endswith('.csv'):
            df = pd.read_csv(caminho_arquivo, encoding='utf-8')
        else:
            return 0
        
        mapeamento = detectar_colunas(df)
        
        if 'cnpj' not in mapeamento:
            logger.warning(f"Arquivo {caminho_arquivo} sem coluna de CNPJ")
            return 0
        
        inseridos = 0
        db = SessionLocal()
        
        for idx, row in df.iterrows():
            cnpj = limpar_cnpj(row.get(mapeamento.get('cnpj')))
            if not cnpj:
                continue
            
            existente = db.query(CnpjCadastro).filter_by(cnpj=cnpj).first()
            if existente:
                continue
            
            uf_extraida = uf_pasta[:2] if len(uf_pasta) >= 2 else uf_pasta
            
            registro = CnpjCadastro(
                cnpj=cnpj,
                razao_social=limpar_texto(row.get(mapeamento.get('razao_social', ''))),
                uf=uf_extraida,
                capital_social=extrair_numero(row.get(mapeamento.get('capital_social', 0))),
                telefone=limpar_texto(row.get(mapeamento.get('telefone', ''))),
                socio_majoritario=limpar_texto(row.get(mapeamento.get('socio_majoritario', ''))),
                municipio=limpar_texto(row.get(mapeamento.get('municipio', ''))),
                situacao_cadastral=limpar_texto(row.get(mapeamento.get('situacao', 'ATIVA'))),
                fonte=f"{uf_extraida}_{ano_mes}",
                data_atualizacao=datetime.now()
            )
            
            db.add(registro)
            inseridos += 1
            
            if inseridos % 500 == 0:
                db.commit()
                logger.info(f"  Progresso: {inseridos} inseridos")
        
        db.commit()
        db.close()
        
        if inseridos > 0:
            logger.info(f"✅ {os.path.basename(caminho_arquivo)}: {inseridos} novos CNPJs")
        
        return inseridos
        
    except Exception as e:
        logger.error(f"Erro em {caminho_arquivo}: {e}")
        return 0

def importar_todos():
    logger.info("=" * 60)
    logger.info("🚀 INICIANDO IMPORTAÇÃO MASSA DE CNPJs")
    logger.info("=" * 60)
    
    if not os.path.exists(BASE_DIR):
        logger.error(f"Diretório base não encontrado: {BASE_DIR}")
        return
    
    total_global = 0
    estados = [d for d in os.listdir(BASE_DIR) if os.path.isdir(os.path.join(BASE_DIR, d))]
    
    logger.info(f"📁 Estados encontrados: {len(estados)}")
    
    for uf_pasta in sorted(estados):
        caminho_uf = os.path.join(BASE_DIR, uf_pasta)
        logger.info(f"\n📌 Processando: {uf_pasta}")
        
        total_estado = 0
        
        for arquivo in os.listdir(caminho_uf):
            if any(arquivo.endswith(ext) for ext in EXTENSOES):
                caminho_completo = os.path.join(caminho_uf, arquivo)
                nome_sem_ext = os.path.splitext(arquivo)[0]
                ano_mes = nome_sem_ext[-6:] if len(nome_sem_ext) >= 6 else nome_sem_ext
                
                inseridos = importar_arquivo(caminho_completo, uf_pasta, ano_mes)
                total_estado += inseridos
                total_global += inseridos
        
        logger.info(f"📊 Estado {uf_pasta}: {total_estado} CNPJs importados")
    
    logger.info("\n" + "=" * 60)
    logger.info(f"✅ IMPORTAÇÃO CONCLUÍDA!")
    logger.info(f"📊 Total de CNPJs importados: {total_global}")
    logger.info("=" * 60)

if __name__ == "__main__":
    importar_todos()
