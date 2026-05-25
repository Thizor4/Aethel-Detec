#!/usr/bin/env python3
"""
Importação Direta - Sem ORM, usando SQL puro
"""

import os
import sys
import pandas as pd
import re
from datetime import datetime
import psycopg2

# Configuração do banco
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'detec_cnpj',
    'user': 'detec_user',
    'password': 'detec_pass'
}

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
        if 'cnpj' in col_lower:
            return col
    # Se não encontrar, verificar valores
    for col in df.columns:
        amostra = df[col].dropna().astype(str).head(5).tolist()
        for val in amostra:
            if len(re.sub(r'\D', '', val)) == 14:
                return col
    return df.columns[0]

def importar_arquivo(conn, caminho_arquivo, uf_origem):
    """Importa um arquivo usando SQL puro"""
    try:
        # Ler arquivo
        df = None
        for sep in [',', ';', '\t']:
            try:
                df = pd.read_csv(caminho_arquivo, encoding='utf-8', sep=sep, low_memory=False, nrows=50000)
                if len(df.columns) > 1:
                    break
            except:
                continue
        
        if df is None:
            try:
                df = pd.read_excel(caminho_arquivo, engine='openpyxl', nrows=50000)
            except:
                print(f"   Não foi possível ler: {caminho_arquivo}")
                return 0
        
        col_cnpj = identificar_coluna_cnpj(df)
        print(f"   Coluna CNPJ: {col_cnpj}")
        
        inseridos = 0
        cursor = conn.cursor()
        
        for idx, row in df.iterrows():
            cnpj = limpar_cnpj(row.get(col_cnpj))
            if not cnpj:
                continue
            
            # Verificar se já existe
            cursor.execute("SELECT id FROM cnpj_cadastro WHERE cnpj = %s", (cnpj,))
            if cursor.fetchone():
                continue
            
            # Extrair dados
            uf = uf_origem[:2] if uf_origem else ''
            
            # Tentar encontrar razão social
            razao_social = ''
            for col in df.columns:
                if 'razao' in str(col).lower():
                    razao_social = limpar_texto(row.get(col))
                    break
            
            # Tentar encontrar telefone
            telefone = ''
            for col in df.columns:
                if 'telefone' in str(col).lower() or 'fone' in str(col).lower():
                    telefone = limpar_texto(row.get(col), 20)
                    break
            
            # Tentar encontrar sócio
            socio = ''
            for col in df.columns:
                if 'socio' in str(col).lower() or 'sócio' in str(col).lower():
                    socio = limpar_texto(row.get(col))
                    break
            
            # Inserir
            cursor.execute("""
                INSERT INTO cnpj_cadastro (cnpj, razao_social, uf, telefone, socio_majoritario, capital_social, situacao_cadastral, fonte, data_atualizacao)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                cnpj,
                razao_social,
                uf,
                telefone,
                socio,
                0,  # capital_social
                'ATIVA',  # situacao_cadastral
                'importacao',
                datetime.now()
            ))
            
            inseridos += 1
            
            if inseridos % 1000 == 0:
                conn.commit()
                print(f"      {inseridos} inseridos...")
        
        conn.commit()
        cursor.close()
        
        print(f"   ✅ {os.path.basename(caminho_arquivo)}: {inseridos} CNPJs")
        return inseridos
        
    except Exception as e:
        print(f"   ❌ Erro em {caminho_arquivo}: {e}")
        return 0

def main():
    print("=" * 60)
    print("🚀 IMPORTAÇÃO DIRETA - SQL PURO")
    print("=" * 60)
    
    if not os.path.exists(BASE_DIR):
        print(f"❌ Diretório não encontrado: {BASE_DIR}")
        return
    
    # Conectar ao banco
    conn = psycopg2.connect(**DB_CONFIG)
    
    total_global = 0
    estados = [d for d in os.listdir(BASE_DIR) if os.path.isdir(os.path.join(BASE_DIR, d))]
    
    print(f"📁 Estados encontrados: {len(estados)}")
    
    for uf_pasta in sorted(estados):
        caminho_uf = os.path.join(BASE_DIR, uf_pasta)
        print(f"\n📌 Processando: {uf_pasta}")
        
        for arquivo in os.listdir(caminho_uf):
            if arquivo.endswith('.csv') or arquivo.endswith('.xlsx'):
                caminho = os.path.join(caminho_uf, arquivo)
                total_global += importar_arquivo(conn, caminho, uf_pasta)
    
    conn.close()
    
    print("\n" + "=" * 60)
    print(f"✅ IMPORTAÇÃO CONCLUÍDA!")
    print(f"📊 Total de CNPJs importados: {total_global}")
    print("=" * 60)

if __name__ == "__main__":
    main()
