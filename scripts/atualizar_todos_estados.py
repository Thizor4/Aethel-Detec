#!/usr/bin/env python3
"""
Script para atualizar dados de CNPJs de TODOS OS ESTADOS
Executa atualização contínua sem limites
"""

import psycopg2
import requests
import time
import sys
import re
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'detec_cnpj',
    'user': 'detec_user',
    'password': 'detec_pass'
}

# Lista de todos os estados
ESTADOS = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", 
          "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", 
          "RS", "RO", "RR", "SC", "SP", "SE", "TO"]

def log(mensagem):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {mensagem}")
    sys.stdout.flush()

def buscar_dados_api(cnpj):
    """Busca todos os dados do CNPJ na BrasilAPI"""
    try:
        response = requests.get(f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}", timeout=15)
        if response.status_code == 200:
            data = response.json()
            
            socios = data.get('qsa', [])
            socio_majoritario = socios[0].get('nome_socio', '') if socios else ''
            
            telefone = data.get('ddd_telefone_1', '')
            telefone2 = data.get('ddd_telefone_2', '')
            if telefone2 and len(telefone2) > len(telefone):
                telefone = telefone2
            
            return {
                'cnpj': data.get('cnpj', cnpj),
                'capital_social': float(data.get('capital_social', 0) or 0),
                'situacao_cadastral': data.get('situacao_cadastral', ''),
                'telefone': re.sub(r'\D', '', telefone),
                'email': data.get('email', ''),
                'socio_majoritario': socio_majoritario,
                'uf': data.get('uf', ''),
                'municipio': data.get('municipio', ''),
                'razao_social': data.get('razao_social', ''),
                'sucesso': True
            }
    except Exception as e:
        log(f"   ❌ Erro na API para {cnpj}: {e}")
    
    return {'cnpj': cnpj, 'sucesso': False}

def atualizar_uf(conn, uf, limite=500):
    """Atualiza CNPJs de uma UF específica"""
    cursor = conn.cursor()
    
    # Buscar CNPJs da UF que precisam de atualização
    cursor.execute("""
        SELECT cnpj FROM cnpj_cadastro 
        WHERE uf = %s 
        AND (capital_social = 0 OR capital_social IS NULL 
             OR socio_majoritario = '' OR socio_majoritario IS NULL)
        LIMIT %s
    """, (uf, limite))
    
    cnpjs = [row[0] for row in cursor.fetchall()]
    cursor.close()
    
    if not cnpjs:
        log(f"📌 UF {uf}: Nenhum CNPJ para atualizar")
        return 0
    
    log(f"📌 UF {uf}: {len(cnpjs)} CNPJs para atualizar")
    
    atualizados = 0
    for cnpj in cnpjs:
        dados = buscar_dados_api(cnpj)
        if dados.get('sucesso'):
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE cnpj_cadastro 
                SET capital_social = %s,
                    situacao_cadastral = COALESCE(NULLIF(%s, ''), situacao_cadastral),
                    telefone = COALESCE(NULLIF(%s, ''), telefone),
                    email = COALESCE(NULLIF(%s, ''), email),
                    socio_majoritario = COALESCE(NULLIF(%s, ''), socio_majoritario),
                    data_atualizacao = NOW()
                WHERE cnpj = %s
            """, (
                dados.get('capital_social'),
                dados.get('situacao_cadastral'),
                dados.get('telefone'),
                dados.get('email'),
                dados.get('socio_majoritario'),
                cnpj
            ))
            conn.commit()
            cursor.close()
            atualizados += 1
            log(f"   ✅ {cnpj}: Capital R$ {dados['capital_social']:,.2f} | Sócio: {dados['socio_majoritario'][:30] if dados['socio_majoritario'] else 'N/A'}")
        
        time.sleep(0.3)
    
    return atualizados

def main():
    log("=" * 60)
    log("🚀 ATUALIZANDO TODOS OS ESTADOS")
    log(f"📅 Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    log("=" * 60)
    
    conn = psycopg2.connect(**DB_CONFIG)
    
    total_global = 0
    for uf in ESTADOS:
        log(f"\n📌 Processando estado: {uf}")
        total = atualizar_uf(conn, uf, limite=200)
        total_global += total
        time.sleep(1)
    
    conn.close()
    
    log("\n" + "=" * 60)
    log(f"✅ ATUALIZAÇÃO CONCLUÍDA!")
    log(f"📊 Total de CNPJs atualizados: {total_global}")
    log("=" * 60)

if __name__ == "__main__":
    main()
