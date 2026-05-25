#!/usr/bin/env python3
"""Monitora o progresso da atualização"""

import psycopg2
from datetime import datetime

DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'detec_cnpj',
    'user': 'detec_user',
    'password': 'detec_pass'
}

conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()

print("=" * 60)
print("📊 STATUS DA BASE DE CNPJs")
print("=" * 60)

# Total de CNPJs
cursor.execute("SELECT COUNT(*) FROM cnpj_cadastro")
total = cursor.fetchone()[0]
print(f"\n📌 Total de CNPJs: {total:,}")

# CNPJs com capital social
cursor.execute("SELECT COUNT(*) FROM cnpj_cadastro WHERE capital_social > 0")
com_capital = cursor.fetchone()[0]
print(f"💰 CNPJs com Capital Social: {com_capital:,} ({com_capital/total*100:.1f}%)")

# CNPJs com sócio
cursor.execute("SELECT COUNT(*) FROM cnpj_cadastro WHERE socio_majoritario != '' AND socio_majoritario IS NOT NULL")
com_socio = cursor.fetchone()[0]
print(f"👥 CNPJs com Sócio: {com_socio:,} ({com_socio/total*100:.1f}%)")

# CNPJs com telefone
cursor.execute("SELECT COUNT(*) FROM cnpj_cadastro WHERE telefone != '' AND telefone IS NOT NULL")
com_telefone = cursor.fetchone()[0]
print(f"📞 CNPJs com Telefone: {com_telefone:,} ({com_telefone/total*100:.1f}%)")

# CNPJs com email
cursor.execute("SELECT COUNT(*) FROM cnpj_cadastro WHERE email != '' AND email IS NOT NULL")
com_email = cursor.fetchone()[0]
print(f"📧 CNPJs com Email: {com_email:,} ({com_email/total*100:.1f}%)")

# Última atualização
cursor.execute("SELECT MAX(data_atualizacao) FROM cnpj_cadastro")
ultima = cursor.fetchone()[0]
print(f"\n📅 Última atualização: {ultima.strftime('%d/%m/%Y %H:%M:%S') if ultima else 'Nunca'}")

# Por estado
print("\n📊 POR ESTADO:")
cursor.execute("""
    SELECT uf, COUNT(*) as total, 
           SUM(CASE WHEN capital_social > 0 THEN 1 ELSE 0 END) as com_capital,
           SUM(CASE WHEN socio_majoritario != '' THEN 1 ELSE 0 END) as com_socio
    FROM cnpj_cadastro 
    GROUP BY uf 
    ORDER BY uf
""")
for row in cursor.fetchall():
    print(f"   {row[0]}: {row[1]:,} CNPJs | Capital: {row[2]:,} | Sócio: {row[3]:,}")

cursor.close()
conn.close()

print("\n" + "=" * 60)
