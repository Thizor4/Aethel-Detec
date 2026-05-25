#!/usr/bin/env python3
"""
Atualização em massa do capital social via BrasilAPI
Processa em lotes para não sobrecarregar
"""

import os
import sys
import time
import requests
import psycopg2
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'detec_cnpj',
    'user': 'detec_user',
    'password': 'detec_pass'
}

def buscar_capital(cnpj):
    """Busca capital social na BrasilAPI"""
    try:
        response = requests.get(f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}", timeout=15)
        if response.status_code == 200:
            data = response.json()
            capital = data.get('capital_social', 0)
            telefone = data.get('ddd_telefone_1', '')
            email = data.get('email', '')
            situacao = data.get('situacao_cadastral', '')
            return {
                'cnpj': cnpj,
                'capital': capital if capital else 0,
                'telefone': telefone,
                'email': email,
                'situacao': situacao
            }
    except:
        pass
    return None

def processar_lote(cnpjs, batch_size=10):
    """Processa um lote de CNPJs em paralelo"""
    resultados = []
    
    with ThreadPoolExecutor(max_workers=batch_size) as executor:
        futures = {executor.submit(buscar_capital, cnpj): cnpj for cnpj in cnpjs}
        
        for future in as_completed(futures):
            resultado = future.result()
            if resultado:
                resultados.append(resultado)
            time.sleep(0.1)  # Pequena pausa
    
    return resultados

def main():
    print("=" * 60)
    print("🚀 ATUALIZANDO CAPITAL SOCIAL EM LOTE")
    print("=" * 60)
    
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    # Contar total
    cursor.execute("SELECT COUNT(*) FROM cnpj_cadastro WHERE capital_social = 0 OR capital_social IS NULL")
    total = cursor.fetchone()[0]
    print(f"📊 Total de CNPJs para atualizar: {total}")
    
    # Processar em lotes de 1000 CNPJs
    lote_tamanho = 1000
    batch_size_api = 5  # Consultas paralelas
    offset = 0
    atualizados = 0
    
    while offset < total:
        cursor.execute("""
            SELECT id, cnpj FROM cnpj_cadastro 
            WHERE capital_social = 0 OR capital_social IS NULL
            LIMIT %s OFFSET %s
        """, (lote_tamanho, offset))
        
        cnpjs = cursor.fetchall()
        if not cnpjs:
            break
        
        print(f"\n📌 Processando lote {offset//lote_tamanho + 1}: {len(cnpjs)} CNPJs")
        
        # Buscar dados em paralelo
        cnpjs_lista = [c[1] for c in cnpjs]
        resultados = processar_lote(cnpjs_lista, batch_size_api)
        
        # Atualizar banco
        for resultado in resultados:
            cursor.execute("""
                UPDATE cnpj_cadastro 
                SET capital_social = %s, 
                    telefone = COALESCE(NULLIF(telefone, ''), %s),
                    email = COALESCE(NULLIF(email, ''), %s),
                    situacao_cadastral = COALESCE(NULLIF(situacao_cadastral, ''), %s),
                    data_atualizacao = %s
                WHERE cnpj = %s
            """, (
                resultado['capital'],
                resultado['telefone'],
                resultado['email'],
                resultado['situacao'],
                datetime.now(),
                resultado['cnpj']
            ))
            atualizados += 1
        
        conn.commit()
        print(f"   ✅ {len(resultados)} CNPJs atualizados (Total: {atualizados})")
        
        offset += lote_tamanho
        time.sleep(2)  # Pausa entre lotes
    
    cursor.close()
    conn.close()
    
    print("\n" + "=" * 60)
    print(f"✅ ATUALIZAÇÃO CONCLUÍDA!")
    print(f"📊 Total atualizados: {atualizados}")
    print("=" * 60)

if __name__ == "__main__":
    main()
