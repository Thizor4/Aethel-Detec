import streamlit as st
import requests
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="Admin - DETEC CNPJ", page_icon="👑", layout="wide")

API_URL = "http://localhost:8000"

if "token" not in st.session_state or not st.session_state.get("is_admin", False):
    st.error("🔒 Acesso negado")
    st.stop()

st.title("👑 Painel Administrativo")

tab1, tab2 = st.tabs(["📝 Criar Licença", "📋 Listar Licenças"])

with tab1:
    st.subheader("Criar Nova Licença")
    
    col1, col2 = st.columns(2)
    with col1:
        email = st.text_input("Email do Cliente")
        nome_empresa = st.text_input("Nome da Empresa")
    with col2:
        plano = st.selectbox("Plano", ["basic", "pro", "enterprise"])
        dias_validade = st.selectbox("Validade (dias)", [30, 60, 90, 180, 365])
    
    if st.button("✅ CRIAR LICENÇA", type="primary"):
        headers = {"Authorization": f"Bearer {st.session_state.token}"}
        payload = {
            "email": email,
            "nome_empresa": nome_empresa,
            "plano": plano,
            "dias_validade": dias_validade
        }
        
        response = requests.post(f"{API_URL}/api/admin/create-license", json=payload, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            st.success("✅ Licença criada!")
            st.code(f"Chave: {data['license_key']}\nEmail: {data['email']}\nPlano: {data['plano']}")
        else:
            st.error("Erro ao criar licença")

with tab2:
    st.subheader("Licenças Ativas")
    
    if st.button("Atualizar"):
        headers = {"Authorization": f"Bearer {st.session_state.token}"}
        response = requests.get(f"{API_URL}/api/admin/licenses", headers=headers)
        
        if response.status_code == 200:
            licencas = response.json()
            if licencas:
                df = pd.DataFrame(licencas)
                st.dataframe(df, use_container_width=True)
            else:
                st.info("Nenhuma licença encontrada")

st.caption(f"Painel Admin | {datetime.now().strftime('%d/%m/%Y %H:%M')}")
