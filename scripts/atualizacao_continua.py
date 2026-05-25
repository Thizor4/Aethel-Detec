#!/usr/bin/env python3
"""
SISTEMA DE ATUALIZAÇÃO CONTÍNUA DE CNPJs
Executa todas as madrugadas sem limites
Atualiza: Capital Social, Sócio, Telefone, Email, Endereço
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

def log(mensagem):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {mensagem}")
    sys.stdout.flush()

def limpar_telefone(valor):
    if not valor:
        return ""
    return re.sub(r'\D', '', str(valor))

def buscar_dados_api(cnpj):
    """Busca todos os dados do CNPJ na BrasilAPI"""
    try:
        response = requests.get(f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}", timeout=15)
        if response.status_code == 200:
            data = response.json()
            
            # Extrair sócio majoritário
            socios = data.get('qsa', [])
            socio_majoritario = ""
            socio_cpf = ""
            if socios:
                socio_majoritario = socios[0].get('nome_socio', '')
                socio_cpf = socios[0].get('cpf_socio', '')
            
            # Extrair telefones (priorizar celular)
            telefone = data.get('ddd_telefone_1', '')
            telefone2 = data.get('ddd_telefone_2', '')
            if telefone2 and len(telefone2) > len(telefone):
                telefone = telefone2
            
            return {
                'cnpj': data.get('cnpj', cnpj),
                'capital_social': float(data.get('capital_social', 0) or 0),
                'situacao_cadastral': data.get('situacao_cadastral', ''),
                'telefone': limpar_telefone(telefone),
                'email': data.get('email', ''),
                'socio_majoritario': socio_majoritario,
                'socio_cpf': socio_cpf,
                'uf': data.get('uf', ''),
                'municipio': data.get('municipio', ''),
                'bairro': data.get('bairro', ''),
                'logradouro': data.get('logradouro', ''),
                'numero': data.get('numero', ''),
                'cep': data.get('cep', ''),
                'razao_social': data.get('razao_social', ''),
                'nome_fantasia': data.get('nome_fantasia', ''),
                'data_inicio': data.get('data_inicio_atividade', ''),
                'porte': data.get('porte', ''),
                'sucesso': True
            }
    except Exception as e:
        log(f"   ❌ Erro na API para {cnpj}: {e}")
    
    return {'cnpj': cnpj, 'sucesso': False}

def atualizar_ou_inserir_cnpj(conn, dados):
    """Atualiza ou insere CNPJ no banco"""
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO cnpj_cadastro (
                cnpj, razao_social, nome_fantasia, capital_social, 
                situacao_cadastral, data_inicio_atividade, uf, municipio, 
                bairro, logradouro, numero, cep, telefone, email, 
                socio_majoritario, socio_cpf, porte, fonte, data_atualizacao
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            ON CONFLICT (cnpj) DO UPDATE SET
                razao_social = EXCLUDED.razao_social,
                nome_fantasia = EXCLUDED.nome_fantasia,
                capital_social = EXCLUDED.capital_social,
                situacao_cadastral = EXCLUDED.situacao_cadastral,
                data_inicio_atividade = EXCLUDED.data_inicio_atividade,
                uf = EXCLUDED.uf,
                municipio = EXCLUDED.municipio,
                bairro = EXCLUDED.bairro,
                logradouro = EXCLUDED.logradouro,
                numero = EXCLUDED.numero,
                cep = EXCLUDED.cep,
                telefone = EXCLUDED.telefone,
                email = EXCLUDED.email,
                socio_majoritario = EXCLUDED.socio_majoritario,
                socio_cpf = EXCLUDED.socio_cpf,
                porte = EXCLUDED.porte,
                data_atualizacao = NOW()
        """, (
            dados.get('cnpj'),
            dados.get('razao_social'),
            dados.get('nome_fantasia'),
            dados.get('capital_social'),
            dados.get('situacao_cadastral'),
            dados.get('data_inicio'),
            dados.get('uf'),
            dados.get('municipio'),
            dados.get('bairro'),
            dados.get('logradouro'),
            dados.get('numero'),
            dados.get('cep'),
            dados.get('telefone'),
            dados.get('email'),
            dados.get('socio_majoritario'),
            dados.get('socio_cpf'),
            dados.get('porte'),
            'atualizacao_continua'
        ))
        conn.commit()
        return True
    except Exception as e:
        log(f"   ❌ Erro ao salvar {dados.get('cnpj')}: {e}")
        return False
    finally:
        cursor.close()

def buscar_cnpjs_para_atualizar(conn, limite=None):
    """Busca CNPJs que precisam de atualização"""
    cursor = conn.cursor()
    
    # Buscar CNPJs desatualizados ou incompletos
    query = """
        SELECT cnpj FROM cnpj_cadastro 
        WHERE (capital_social = 0 OR capital_social IS NULL 
               OR socio_majoritario = '' OR socio_majoritario IS NULL
               OR telefone = '' OR telefone IS NULL
               OR data_atualizacao < NOW() - INTERVAL '30 days')
        ORDER BY data_atualizacao ASC
    """
    if limite:
        query += f" LIMIT {limite}"
    
    cursor.execute(query)
    cnpjs = [row[0] for row in cursor.fetchall()]
    cursor.close()
    
    return cnpjs

def processar_lote(cnpjs, batch_size=5):
    """Processa um lote de CNPJs em paralelo"""
    resultados = []
    
    def processar(cnpj):
        dados = buscar_dados_api(cnpj)
        return dados if dados.get('sucesso') else None
    
    with ThreadPoolExecutor(max_workers=batch_size) as executor:
        futures = {executor.submit(processar, cnpj): cnpj for cnpj in cnpjs}
        
        for future in as_completed(futures):
            resultado = future.result()
            if resultado:
                resultados.append(resultado)
            time.sleep(0.1)
    
    return resultados

def atualizacao_continua():
    """Executa a atualização contínua sem limites"""
    log("=" * 60)
    log("🔄 SISTEMA DE ATUALIZAÇÃO CONTÍNUA")
    log(f"📅 Início: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    log("=" * 60)
    
    conn = psycopg2.connect(**DB_CONFIG)
    
    # Buscar CNPJs para atualizar (sem limite)
    cnpjs = buscar_cnpjs_para_atualizar(conn)
    total = len(cnpjs)
    
    log(f"📊 Total de CNPJs para atualizar: {total}")
    
    if total == 0:
        log("✅ Todos os CNPJs estão atualizados!")
        conn.close()
        return
    
    # Processar em lotes
    lote_tamanho = 50
    atualizados = 0
    
    for i in range(0, total, lote_tamanho):
        lote = cnpjs[i:i+lote_tamanho]
        log(f"\n📌 Processando lote {i//lote_tamanho + 1}: {len(lote)} CNPJs")
        
        resultados = processar_lote(lote, batch_size=5)
        
        for dados in resultados:
            if atualizar_ou_inserir_cnpj(conn, dados):
                atualizados += 1
                log(f"   ✅ {dados['cnpj']}: R$ {dados['capital_social']:,.2f} | {dados['socio_majoritario'][:30] if dados['socio_majoritario'] else 'N/A'}")
        
        conn.commit()
        log(f"   📊 Progresso: {atualizados}/{total} atualizados")
        
        # Pausa entre lotes
        time.sleep(2)
    
    conn.close()
    
    log("\n" + "=" * 60)
    log(f"✅ ATUALIZAÇÃO CONTÍNUA CONCLUÍDA!")
    log(f"📊 Total atualizados: {atualizados}")
    log(f"📅 Fim: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    log("=" * 60)

if __name__ == "__main__":
    atualizacao_continua()
