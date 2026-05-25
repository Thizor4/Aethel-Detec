#!/usr/bin/env python3
"""
Agente IA - Atualização em Massa de CNPJs
Busca dados faltantes (sócio, capital, telefone) para todos os estados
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

# Lista de todas as UFs
ESTADOS = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", 
          "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", 
          "RS", "RO", "RR", "SC", "SP", "SE", "TO"]

def log(mensagem):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {mensagem}")
    sys.stdout.flush()

def limpar_cnpj(valor):
    return re.sub(r'\D', '', str(valor)) if valor else ""

def buscar_dados_api(cnpj, tentativa=1):
    """Busca dados do CNPJ em múltiplas APIs"""
    
    # Lista de APIs em ordem de preferência
    apis = [
        {
            "name": "BrasilAPI",
            "url": f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}",
            "parse": lambda d: {
                'capital_social': float(d.get('capital_social', 0) or 0),
                'socio_majoritario': d.get('qsa', [{}])[0].get('nome_socio', '') if d.get('qsa') else '',
                'telefone': d.get('ddd_telefone_1', ''),
                'email': d.get('email', ''),
                'uf': d.get('uf', ''),
                'municipio': d.get('municipio', ''),
                'razao_social': d.get('razao_social', ''),
                'situacao': str(d.get('situacao_cadastral', 'ATIVA')) if d.get('situacao_cadastral') else 'ATIVA'
            }
        },
        {
            "name": "ReceitaWS",
            "url": f"https://www.receitaws.com.br/v1/cnpj/{cnpj}",
            "parse": lambda d: {
                'capital_social': float(d.get('capital_social', 0) or 0),
                'socio_majoritario': d.get('socios', [{}])[0].get('nome', '') if d.get('socios') else '',
                'telefone': d.get('telefone', ''),
                'email': d.get('email', ''),
                'uf': d.get('uf', ''),
                'municipio': d.get('municipio', ''),
                'razao_social': d.get('nome', ''),
                'situacao': str(d.get('situacao', 'ATIVA')) if d.get('situacao') else 'ATIVA'
            }
        }
    ]
    
    for api in apis:
        try:
            response = requests.get(api["url"], timeout=15)
            if response.status_code == 200:
                data = response.json()
                if data and (data.get('capital_social') or data.get('socios') or data.get('qsa')):
                    log(f"   ✅ API {api['name']} retornou dados para {cnpj}")
                    resultado = api["parse"](data)
                    # Garantir que situacao seja string
                    if resultado.get('situacao') and isinstance(resultado['situacao'], int):
                        resultado['situacao'] = str(resultado['situacao'])
                    return resultado
        except Exception as e:
            log(f"   ⚠️ Erro na API {api['name']}: {str(e)[:50]}")
            continue
        
        time.sleep(0.5)
    
    return None

def atualizar_estado(conn, uf, limite=100):
    """Atualiza CNPJs de um estado específico"""
    cursor = conn.cursor()
    
    # Buscar CNPJs do estado que precisam de atualização
    cursor.execute("""
        SELECT id, cnpj, razao_social, capital_social, socio_majoritario, telefone
        FROM cnpj_cadastro 
        WHERE uf = %s 
        AND (capital_social = 0 OR capital_social IS NULL 
             OR socio_majoritario = '' OR socio_majoritario IS NULL
             OR telefone = '' OR telefone IS NULL)
        LIMIT %s
    """, (uf, limite))
    
    cnpjs = cursor.fetchall()
    cursor.close()
    
    if not cnpjs:
        log(f"📌 UF {uf}: Nenhum CNPJ para atualizar")
        return 0
    
    log(f"📌 UF {uf}: {len(cnpjs)} CNPJs para atualizar")
    
    atualizados = 0
    for id_cnpj, cnpj, razao, capital, socio, telefone in cnpjs:
        log(f"   🔍 Buscando dados para {cnpj}...")
        
        dados = buscar_dados_api(cnpj)
        if dados:
            cursor = conn.cursor()
            try:
                cursor.execute("""
                    UPDATE cnpj_cadastro 
                    SET capital_social = COALESCE(%s, capital_social),
                        socio_majoritario = COALESCE(NULLIF(%s, ''), socio_majoritario),
                        telefone = COALESCE(NULLIF(%s, ''), telefone),
                        email = COALESCE(NULLIF(%s, ''), email),
                        uf = COALESCE(NULLIF(%s, ''), uf),
                        municipio = COALESCE(NULLIF(%s, ''), municipio),
                        razao_social = COALESCE(NULLIF(%s, ''), razao_social),
                        situacao_cadastral = COALESCE(NULLIF(%s, ''), situacao_cadastral),
                        data_atualizacao = NOW(),
                        fonte = 'agente_ia'
                    WHERE id = %s
                """, (
                    dados.get('capital_social'),
                    dados.get('socio_majoritario'),
                    dados.get('telefone'),
                    dados.get('email'),
                    dados.get('uf'),
                    dados.get('municipio'),
                    dados.get('razao_social'),
                    dados.get('situacao'),
                    id_cnpj
                ))
                conn.commit()
                cursor.close()
                atualizados += 1
                log(f"   ✅ {cnpj} atualizado: Capital R$ {dados.get('capital_social', 0):,.2f} | Sócio: {dados.get('socio_majoritario', '')[:30]}")
            except Exception as e:
                log(f"   ❌ Erro ao atualizar {cnpj}: {e}")
                conn.rollback()
        else:
            log(f"   ⚠️ {cnpj}: Nenhuma API retornou dados")
        
        time.sleep(0.3)  # Pausa para não sobrecarregar
    
    return atualizados

def processar_todos_estados(limite_por_uf=50):
    """Processa todos os estados"""
    log("=" * 60)
    log("🚀 AGENTE IA - ATUALIZAÇÃO EM MASSA")
    log(f"📅 Início: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    log("=" * 60)
    
    conn = psycopg2.connect(**DB_CONFIG)
    
    total_global = 0
    for uf in ESTADOS:
        log(f"\n📌 Processando estado: {uf}")
        total = atualizar_estado(conn, uf, limite_por_uf)
        total_global += total
        time.sleep(1)
    
    conn.close()
    
    log("\n" + "=" * 60)
    log(f"✅ ATUALIZAÇÃO CONCLUÍDA!")
    log(f"📊 Total de CNPJs atualizados: {total_global}")
    log("=" * 60)

if __name__ == "__main__":
    processar_todos_estados(limite_por_uf=50)
