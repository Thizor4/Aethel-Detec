import requests
import json

cnpj = "27865757000102"
url = f"https://publica.cnpj.ws/cnpj/{cnpj}"

try:
    response = requests.get(url)
    if response.status_code == 200:
        dados = response.json()
        
        print(f"✅ CNPJ: {dados.get('cnpj', 'N/A')}")
        print(f"📌 Razão Social: {dados.get('razao_social', 'N/A')}")
        
        # Tratamento seguro do capital social
        capital = dados.get('capital_social')
        if capital and isinstance(capital, (int, float)):
            print(f"💰 Capital Social: R$ {capital:,.2f}")
        else:
            print(f"💰 Capital Social: {capital}")
        
        socios = dados.get('socios', [])
        if socios:
            primeiro_socio = socios[0]
            print(f"👤 Sócio Majoritário: {primeiro_socio.get('nome', 'N/A')}")
            print(f"   Qualificação: {primeiro_socio.get('qualificacao', 'N/A')}")
        else:
            print("👤 Sócio Majoritário: Não informado")
    else:
        print(f"❌ Erro: {response.status_code}")
except Exception as e:
    print(f"❌ Falha na conexão: {e}")
