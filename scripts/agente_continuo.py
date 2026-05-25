#!/usr/bin/env python3
"""
Agente IA - Execução Contínua
Atualiza CNPJs em lotes até completar todos os estados
"""

import subprocess
import time
from datetime import datetime

def log(mensagem):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {mensagem}")

def main():
    log("=" * 60)
    log("🔄 AGENTE IA - EXECUÇÃO CONTÍNUA")
    log("=" * 60)
    
    # Estados para processar
    estados = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", 
               "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", 
               "RS", "RO", "RR", "SC", "SP", "SE", "TO"]
    
    for uf in estados:
        log(f"\n📌 Processando estado: {uf}")
        
        # Executar atualização para o estado
        cmd = f'python3 -c "
import psycopg2
import requests
import time
import re

DB_CONFIG = {{\'host\': \'localhost\', \'database\': \'detec_cnpj\', \'user\': \'detec_user\', \'password\': \'detec_pass\'}}

def buscar_dados(cnpj):
    try:
        r = requests.get(f\'https://brasilapi.com.br/api/cnpj/v1/{cnpj}\', timeout=10)
        if r.status_code == 200:
            d = r.json()
            socio = d.get(\'qsa\', [{}])[0].get(\'nome_socio\', \'\') if d.get(\'qsa\') else \'\'
            return {{
                \'capital\': float(d.get(\'capital_social\', 0) or 0),
                \'socio\': socio,
                \'telefone\': d.get(\'ddd_telefone_1\', \'\'),
                \'email\': d.get(\'email\', \'\')
            }}
    except:
        pass
    return None

conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()

cursor.execute(\'\'\'
    SELECT id, cnpj FROM cnpj_cadastro 
    WHERE uf = \\\'{uf}\\\' 
    AND (capital_social = 0 OR capital_social IS NULL 
         OR socio_majoritario = \\\'\\\' OR socio_majoritario IS NULL)
    LIMIT 20
\'\'\')

cnpjs = cursor.fetchall()
atualizados = 0

for id_cnpj, cnpj in cnpjs:
    dados = buscar_dados(cnpj)
    if dados:
        cursor.execute(\'\'\'
            UPDATE cnpj_cadastro 
            SET capital_social = %s,
                socio_majoritario = %s,
                telefone = %s,
                email = %s,
                data_atualizacao = NOW()
            WHERE id = %s
        \'\'\', (dados[\'capital\'], dados[\'socio\'], dados[\'telefone\'], dados[\'email\'], id_cnpj))
        atualizados += 1
        print(f\'   ✅ {cnpj}: {dados[\"socio\"][:30] if dados[\"socio\"] else \"N/A\"}\')
    time.sleep(0.3)
    conn.commit()

conn.close()
print(f\'   📊 {uf}: {atualizados} CNPJs atualizados\')
"'
        
        subprocess.run(cmd, shell=True)
        time.sleep(2)
    
    log("\n" + "=" * 60)
    log("✅ AGENTE IA - EXECUÇÃO CONTÍNUA CONCLUÍDA")
    log("=" * 60)

if __name__ == "__main__":
    main()
