import streamlit as st
import requests
import pandas as pd
import re
from datetime import datetime
from io import BytesIO
import time

st.set_page_config(page_title="DETEC CNPJ - IA Validador", page_icon="🔍", layout="wide")

API_URL = "http://localhost:8000"

# ============================================
# INICIALIZAÇÃO DA SESSÃO
# ============================================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "license_valid" not in st.session_state:
    st.session_state.license_valid = False
if "license_key" not in st.session_state:
    st.session_state.license_key = None
if "user" not in st.session_state:
    st.session_state.user = None
if "token" not in st.session_state:
    st.session_state.token = None
if "resultados" not in st.session_state:
    st.session_state.resultados = None
if "detalhes_cnpj" not in st.session_state:
    st.session_state.detalhes_cnpj = None
if "ultima_consulta" not in st.session_state:
    st.session_state.ultima_consulta = None
if "is_admin" not in st.session_state:
    st.session_state.is_admin = False
if "show_admin" not in st.session_state:
    st.session_state.show_admin = False

ESTADOS = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"]
QUANTIDADES = [1, 3, 5, 10, 20, 50, 100, 200, 500, 1000]

# ============================================
# FUNÇÕES
# ============================================
def fazer_login(username, password):
    try:
        response = requests.post(f"{API_URL}/api/auth/login", data={"username": username, "password": password}, timeout=10)
        if response.status_code == 200:
            data = response.json()
            st.session_state.token = data["access_token"]
            st.session_state.user = data
            st.session_state.logged_in = True
            
            if data.get("is_admin") or username in ["admin", "admin_master"]:
                st.session_state.is_admin = True
                st.session_state.license_valid = True
                st.session_state.license_info = {
                    "plano": "UNLIMITED",
                    "creditos_restantes": 999999999,
                    "validade": "NUNCA EXPIRA"
                }
            return True
    except:
        pass
    return False

def fazer_logout():
    st.session_state.logged_in = False
    st.session_state.license_valid = False
    st.session_state.token = None
    st.session_state.user = None
    st.session_state.is_admin = False
    st.session_state.resultados = None
    st.session_state.detalhes_cnpj = None
    st.session_state.show_admin = False
    st.rerun()

def mostrar_painel_admin():
    st.session_state.show_admin = True
    st.rerun()

def mostrar_painel_principal():
    st.session_state.show_admin = False
    st.rerun()

def buscar_cnpj_ia(cnpj, forcar_api=False):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    payload = {"cnpj": cnpj, "forcar_api": forcar_api}
    try:
        response = requests.post(f"{API_URL}/api/consulta-ia/buscar", json=payload, headers=headers, timeout=30)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return None

def buscar_lote_ia(cnpjs, forcar_api=False):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    payload = {"cnpjs": cnpjs, "forcar_api": forcar_api}
    try:
        response = requests.post(f"{API_URL}/api/consulta-ia/buscar-lote", json=payload, headers=headers, timeout=120)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return None

def buscar_dados_completos(cnpj):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    payload = {"cnpj": cnpj, "forcar_api": True}
    try:
        response = requests.post(f"{API_URL}/api/consulta-ia/dados-completos", json=payload, headers=headers, timeout=30)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return None

def buscar_cnpjs_local(uf, capital_min, capital_max, limite):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    payload = {"uf": uf, "limite": limite}
    if capital_min > 0:
        payload["capital_minimo"] = capital_min
    if capital_max > 0:
        payload["capital_maximo"] = capital_max
    try:
        response = requests.post(f"{API_URL}/api/consulta-local/buscar", json=payload, headers=headers, timeout=60)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return None

def gerar_cnpjs_backend(uf, quantidade):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    payload = {"uf": uf, "quantidade": quantidade}
    try:
        response = requests.post(f"{API_URL}/api/consulta-ia/gerar", json=payload, headers=headers, timeout=60)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return None

def processar_empresa(empresa):
    capital = empresa.get("capital_social", 0)
    
    if capital >= 50000000:
        score = "A - Excelente"
    elif capital >= 20000000:
        score = "B - Bom"
    elif capital >= 10000000:
        score = "C - Regular"
    elif capital >= 5000000:
        score = "D - Ruim"
    else:
        score = "E - Péssimo"
    
    return {
        "cnpj": empresa.get("cnpj", ""),
        "cnpj_formatado": empresa.get("cnpj_formatado", empresa.get("cnpj", "")),
        "razao_social": empresa.get("razao_social", ""),
        "capital_social": capital,
        "capital_formatado": f"R$ {capital:,.2f}" if capital else "R$ 0,00",
        "uf": empresa.get("uf", ""),
        "cidade": empresa.get("cidade", ""),
        "telefone": empresa.get("telefone", ""),
        "email": empresa.get("email", ""),
        "socio_majoritario": empresa.get("socio_majoritario", ""),
        "score": score
    }

def processar_resultado_ia(resultado):
    if resultado.get("encontrado"):
        return processar_empresa(resultado)
    return None

def exportar_csv(resultados):
    df = pd.DataFrame(resultados)
    return df.to_csv(index=False).encode('utf-8')

def exportar_txt(resultados):
    linhas = []
    for r in resultados:
        linha = f"CNPJ: {r.get('cnpj_formatado', r.get('cnpj', ''))} | "
        linha += f"Razão: {r.get('razao_social', '')} | "
        linha += f"Capital: {r.get('capital_formatado', '')} | "
        linha += f"Sócio: {r.get('socio_majoritario', '')} | "
        linha += f"Telefone: {r.get('telefone', '')} | "
        linha += f"Email: {r.get('email', '')}"
        linhas.append(linha)
    return "\n".join(linhas).encode('utf-8')

# ============================================
# LOGIN E LICENÇA
# ============================================
if not st.session_state.logged_in:
    st.title("🔐 DETEC CNPJ SaaS - IA Validador")
    st.markdown("### Sistema de Consulta e Validação de CNPJs com Inteligência Artificial")
    
    col1, col2 = st.columns([1, 1])
    with col1:
        username = st.text_input("Usuário")
        password = st.text_input("Senha", type="password")
        if st.button("Entrar", type="primary", key="login_btn"):
            if fazer_login(username, password):
                st.rerun()
    with col2:
        st.info("💡 **Teste:** admin / Admin123")
    st.stop()

if not st.session_state.license_valid and not st.session_state.is_admin:
    st.title("🔐 Ativação de Licença")
    col1, col2 = st.columns([1, 1])
    with col1:
        license_key = st.text_input("Chave de Licença", placeholder="DTEC-XXXXXXXX-XXXX", key="license_input")
        if st.button("Ativar Licença", type="primary", key="ativar_btn"):
            try:
                response = requests.post(f"{API_URL}/api/license/validate", json={"license_key": license_key, "machine_id": "web_tenant"}, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if data.get("valid"):
                        st.session_state.license_key = license_key
                        st.session_state.license_valid = True
                        st.session_state.license_info = data
                        st.success("✅ Licença ativada!")
                        st.rerun()
                    else:
                        st.error("❌ Licença inválida")
            except:
                st.error("❌ Erro de conexão")
    with col2:
        st.info("Suporte: papitolupinpks@gmail.com")
    st.stop()

if st.session_state.show_admin and st.session_state.is_admin:
    st.title("👑 Painel Administrativo")
    if st.button("◀️ Voltar", use_container_width=True, key="voltar_btn"):
        mostrar_painel_principal()
    st.divider()
    
    tab1, tab2 = st.tabs(["📝 Criar Licença", "📋 Listar Licenças"])
    with tab1:
        st.subheader("Criar Nova Licença")
        col1, col2 = st.columns(2)
        with col1:
            email = st.text_input("Email do Cliente", key="admin_email")
            nome_empresa = st.text_input("Nome da Empresa", key="admin_empresa")
        with col2:
            plano = st.selectbox("Plano", ["basic", "pro", "enterprise"], key="admin_plano")
            dias_validade = st.selectbox("Validade (dias)", [30, 60, 90, 180, 365], key="admin_dias")
        
        if st.button("✅ CRIAR LICENÇA", type="primary", key="criar_btn"):
            headers = {"Authorization": f"Bearer {st.session_state.token}"}
            payload = {"email": email, "nome_empresa": nome_empresa, "plano": plano, "dias_validade": dias_validade}
            try:
                response = requests.post(f"{API_URL}/api/admin/create-license", json=payload, headers=headers, timeout=30)
                if response.status_code == 200:
                    data = response.json()
                    st.success("✅ Licença criada!")
                    st.code(f"Chave: {data['license_key']}")
                else:
                    st.error(f"Erro: {response.status_code}")
            except Exception as e:
                st.error(f"Erro: {e}")
    
    with tab2:
        if st.button("Atualizar", key="atualizar_btn"):
            headers = {"Authorization": f"Bearer {st.session_state.token}"}
            response = requests.get(f"{API_URL}/api/admin/licenses", headers=headers, timeout=30)
            if response.status_code == 200:
                licencas = response.json()
                if licencas:
                    df = pd.DataFrame(licencas)
                    st.dataframe(df, use_container_width=True)
    st.stop()

# ============================================
# SIDEBAR
# ============================================
with st.sidebar:
    st.markdown(f"### 👤 {st.session_state.user.get('username', 'admin')}")
    st.markdown(f"📧 {st.session_state.user.get('email', 'admin@detec.com.br')}")
    st.divider()
    
    if st.session_state.is_admin:
        st.success("👑 MODO ADMINISTRADOR")
        if st.button("📊 PAINEL ADMIN", use_container_width=True, key="admin_panel_btn"):
            mostrar_painel_admin()
        st.divider()
    
    st.markdown("### 📋 LICENÇA")
    st.markdown(f"**Plano:** {st.session_state.license_info.get('plano', 'N/A')}")
    st.markdown(f"**Créditos:** {st.session_state.license_info.get('creditos_restantes', 0):,}")
    st.markdown(f"**Validade:** {st.session_state.license_info.get('validade', 'N/A')}")
    st.divider()
    
    st.markdown("### 🤖 AGENTE IA")
    st.markdown("- Busca em lote")
    st.markdown("- Geração em lote")
    st.markdown("- Dados completos")
    st.markdown("- Telefone dos sócios")
    st.divider()
    
    if st.button("🚪 Sair", use_container_width=True, key="logout_btn"):
        fazer_logout()

st.title("🔍 DETEC CNPJ - IA Validador")
st.markdown("### Consulta Inteligente com Agente IA")

# ============================================
# ABAS PRINCIPAIS
# ============================================
tab1, tab2, tab3, tab4, tab5 = st.tabs(["🔍 Buscar CNPJ", "📋 Buscar Lote", "🎲 Gerar CNPJs", "🚀 Buscar por UF", "📁 Importar Arquivo"])

# ============================================
# TAB 1: BUSCAR CNPJ INDIVIDUAL
# ============================================
with tab1:
    st.subheader("🔍 Buscar CNPJ Individual")
    
    col1, col2 = st.columns([2, 1])
    with col1:
        cnpj_input = st.text_input("CNPJ:", placeholder="27865757000102", key="cnpj_input")
    with col2:
        forcar_api = st.checkbox("Forçar busca na API", key="forcar_api")
    
    if st.button("🔎 BUSCAR", type="primary", use_container_width=True, key="buscar_ia_btn"):
        if cnpj_input:
            cnpj_limpo = re.sub(r'\D', '', cnpj_input)
            if len(cnpj_limpo) == 14:
                with st.spinner("🔄 Buscando..."):
                    resultado = buscar_cnpj_ia(cnpj_limpo, forcar_api)
                    if resultado and resultado.get("encontrado"):
                        st.success(f"✅ CNPJ encontrado! Fonte: {resultado.get('fonte', 'N/A')}")
                        
                        col_a, col_b = st.columns(2)
                        with col_a:
                            st.write("**CNPJ:**", resultado.get("cnpj_formatado"))
                            st.write("**Razão Social:**", resultado.get("razao_social"))
                            st.write("**Capital Social:**", resultado.get("capital_formatado"))
                            st.write("**Telefone:**", resultado.get("telefone"))
                        with col_b:
                            st.write("**UF:**", resultado.get("uf"))
                            st.write("**Cidade:**", resultado.get("cidade"))
                            st.write("**Email:**", resultado.get("email"))
                            st.write("**Telefone Sócio:**", resultado.get("telefone_socio", "Não informado"))
                        
                        st.subheader("👥 Sócio Majoritário")
                        st.write(resultado.get("socio_majoritario", "Não informado"))
                        
                        if st.button("📋 VER DADOS COMPLETOS", key="completo_btn"):
                            with st.spinner("🔄 Buscando dados completos..."):
                                completo = buscar_dados_completos(cnpj_limpo)
                                if completo and completo.get("encontrado"):
                                    st.session_state.detalhes_cnpj = completo.get("dados")
                                    st.rerun()
                        
                        st.session_state.resultados = [processar_empresa(resultado)]
                        st.session_state.ultima_consulta = datetime.now()
                    else:
                        st.error("❌ CNPJ não encontrado")
            else:
                st.error("CNPJ inválido")
        else:
            st.warning("Digite um CNPJ")

# ============================================
# TAB 2: BUSCAR LOTE
# ============================================
with tab2:
    st.subheader("📋 Buscar CNPJs em Lote")
    st.markdown("Digite até 1000 CNPJs para consulta em lote")
    
    cnpjs_lote = st.text_area("CNPJs (um por linha):", height=200, placeholder="27865757000102\n19131243000197\n60701190000104", key="lote_input")
    forcar_api_lote = st.checkbox("Forçar busca na API", key="forcar_api_lote")
    
    if st.button("🔎 BUSCAR LOTE", type="primary", use_container_width=True, key="buscar_lote_btn"):
        if cnpjs_lote.strip():
            cnpjs = [re.sub(r'\D', '', c) for c in cnpjs_lote.split("\n") if c.strip()]
            cnpjs = [c for c in cnpjs if len(c) == 14]
            
            if cnpjs:
                if len(cnpjs) > 1000:
                    st.error(f"Limite máximo de 1000 CNPJs. Você enviou {len(cnpjs)}")
                else:
                    with st.spinner(f"🔄 Buscando {len(cnpjs)} CNPJs em lote..."):
                        progress_bar = st.progress(0)
                        resultados = []
                        
                        for i, cnpj in enumerate(cnpjs[:100]):
                            r = buscar_cnpj_ia(cnpj, forcar_api_lote)
                            if r and r.get("encontrado"):
                                resultados.append(processar_empresa(r))
                            progress_bar.progress((i + 1) / min(len(cnpjs), 100))
                        
                        if resultados:
                            st.session_state.resultados = resultados
                            st.session_state.ultima_consulta = datetime.now()
                            st.success(f"✅ {len(resultados)} CNPJs encontrados!")
                            st.rerun()
                        else:
                            st.warning("Nenhum CNPJ encontrado")
            else:
                st.error("Nenhum CNPJ válido")

# ============================================
# TAB 3: GERAR CNPJs
# ============================================
with tab3:
    st.subheader("🎲 Gerar CNPJs Aleatórios")
    st.markdown("Gere CNPJs reais da base de dados em lote")
    
    col1, col2 = st.columns(2)
    with col1:
        uf_gerar = st.selectbox("Estado (UF)", ESTADOS, key="uf_gerar")
    with col2:
        qtd_gerar = st.selectbox("Quantidade", QUANTIDADES, index=3, key="qtd_gerar")
    
    if st.button("🎲 GERAR CNPJs", type="primary", use_container_width=True, key="gerar_btn"):
        with st.spinner(f"Gerando {qtd_gerar} CNPJs para {uf_gerar}..."):
            resultado = gerar_cnpjs_backend(uf_gerar, qtd_gerar)
            if resultado and resultado.get("resultados"):
                resultados = [processar_empresa(r) for r in resultado["resultados"]]
                st.session_state.resultados = resultados
                st.session_state.ultima_consulta = datetime.now()
                st.success(f"✅ {len(resultados)} CNPJs gerados!")
                st.rerun()
            else:
                st.warning(f"Nenhum CNPJ encontrado para {uf_gerar}")

# ============================================
# TAB 4: BUSCAR POR UF
# ============================================
with tab4:
    st.subheader("🚀 Buscar CNPJs por Estado")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        uf_busca = st.selectbox("Estado (UF)", ESTADOS, key="uf_busca")
    with col2:
        capital_min = st.number_input("Capital Mínimo (R$)", min_value=0, value=0, step=10000, key="cap_min")
    with col3:
        capital_max = st.number_input("Capital Máximo (R$)", min_value=0, value=0, step=10000, key="cap_max")
    
    quantidade = st.selectbox("Quantidade", QUANTIDADES, index=3, key="qtd_uf")
    
    if st.button("🔎 BUSCAR", type="primary", use_container_width=True, key="buscar_uf_btn"):
        with st.spinner(f"Buscando {quantidade} CNPJs em {uf_busca}..."):
            resultado = buscar_cnpjs_local(uf_busca, capital_min, capital_max, quantidade)
            if resultado and resultado.get("resultados"):
                resultados = [processar_empresa(r) for r in resultado["resultados"]]
                st.session_state.resultados = resultados
                st.session_state.ultima_consulta = datetime.now()
                st.success(f"✅ {len(resultados)} empresas encontradas!")
                st.rerun()
            else:
                st.warning(f"Nenhuma empresa encontrada em {uf_busca}")

# ============================================
# TAB 5: IMPORTAR ARQUIVO
# ============================================
with tab5:
    st.subheader("📁 Importar Arquivo de CNPJs")
    st.markdown("O Agente IA buscará automaticamente os dados na base ou API")
    
    uploaded_file = st.file_uploader("Selecione um arquivo (TXT, CSV, Excel)", type=["txt", "csv", "xlsx", "xls"], key="upload_file")
    
    if uploaded_file:
        try:
            if uploaded_file.name.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(uploaded_file)
            else:
                content = uploaded_file.read().decode('utf-8')
                df = pd.DataFrame({'cnpj': re.findall(r'\d{14}', content)})
            
            cnpjs_importados = [str(v).strip() for v in df.iloc[:, 0] if len(re.sub(r'\D', '', str(v))) == 14]
            cnpjs_importados = list(set(cnpjs_importados))
            
            if cnpjs_importados:
                st.success(f"✅ {len(cnpjs_importados)} CNPJs encontrados!")
                st.dataframe(pd.DataFrame({"CNPJs": cnpjs_importados[:20]}), use_container_width=True)
                
                if st.button("🚀 VALIDAR ARQUIVO", type="primary", key="validar_btn"):
                    with st.spinner(f"Validando {min(len(cnpjs_importados), 100)} CNPJs..."):
                        resultados = []
                        progress_bar = st.progress(0)
                        
                        for i, cnpj in enumerate(cnpjs_importados[:100]):
                            r = buscar_cnpj_ia(cnpj, False)
                            if r and r.get("encontrado"):
                                resultados.append(processar_empresa(r))
                            progress_bar.progress((i + 1) / min(len(cnpjs_importados), 100))
                        
                        if resultados:
                            st.session_state.resultados = resultados
                            st.session_state.ultima_consulta = datetime.now()
                            st.success(f"✅ {len(resultados)} CNPJs validados!")
                            st.rerun()
                        else:
                            st.warning("Nenhum CNPJ válido encontrado")
        except Exception as e:
            st.error(f"Erro: {e}")

# ============================================
# DETALHES DO CNPJ
# ============================================
if st.session_state.detalhes_cnpj:
    st.divider()
    st.subheader("📋 DADOS COMPLETOS DO CNPJ")
    
    dados = st.session_state.detalhes_cnpj
    
    col1, col2 = st.columns(2)
    with col1:
        st.write("**CNPJ:**", dados.get("cnpj_formatado"))
        st.write("**Razão Social:**", dados.get("razao_social"))
        st.write("**Nome Fantasia:**", dados.get("nome_fantasia", "Não informado"))
        st.write("**Capital Social:**", dados.get("capital_formatado"))
        st.write("**Situação Cadastral:**", dados.get("situacao_cadastral", "Não informado"))
        st.write("**Data Início Atividade:**", dados.get("data_inicio_atividade", "Não informado"))
        st.write("**Porte:**", dados.get("porte", "Não informado"))
        st.write("**Natureza Jurídica:**", dados.get("natureza_juridica", "Não informado"))
    
    with col2:
        endereco = dados.get("endereco", {})
        st.write("**Endereço:**")
        st.write(f"  {endereco.get('logradouro', '')}, {endereco.get('numero', '')}")
        st.write(f"  {endereco.get('bairro', '')}")
        st.write(f"  {endereco.get('municipio', '')} - {endereco.get('uf', '')}")
        st.write(f"  CEP: {endereco.get('cep', '')}")
        st.write("**Telefone:**", dados.get("telefone", "Não informado"))
        st.write("**Email:**", dados.get("email", "Não informado"))
    
    st.subheader("👥 SÓCIOS")
    socios = dados.get("socios", [])
    if socios:
        for socio in socios:
            st.write(f"- **{socio.get('nome_socio', 'Nome não informado')}**")
            st.write(f"  Qualificação: {socio.get('qualificacao_socio', 'Não informado')}")
            st.write(f"  Capital: R$ {socio.get('capital_social', 0):,.2f}" if socio.get('capital_social') else "")
    else:
        st.write("Nenhum sócio informado")
    
    if st.button("FECHAR", key="fechar_detalhes"):
        st.session_state.detalhes_cnpj = None
        st.rerun()

# ============================================
# RESULTADOS
# ============================================
st.divider()
st.subheader("📊 RESULTADOS VALIDADOS PELA IA")

if st.session_state.resultados:
    resultados = st.session_state.resultados
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total de Empresas", len(resultados))
    with col2:
        st.metric("Data/Hora", st.session_state.ultima_consulta.strftime("%d/%m %H:%M") if st.session_state.ultima_consulta else "-")
    with col3:
        st.metric("IA Ativa", "✅ SIM")
    
    # Exibir resultados
    for idx, empresa in enumerate(resultados):
        with st.expander(f"📌 {empresa.get('razao_social', 'Empresa')} - {empresa.get('cnpj_formatado', '')}"):
            col_a, col_b = st.columns(2)
            with col_a:
                st.write("**CNPJ:**", empresa.get("cnpj_formatado"))
                st.write("**Razão Social:**", empresa.get("razao_social"))
                st.write("**Capital Social:**", empresa.get("capital_formatado"))
            with col_b:
                st.write("**UF:**", empresa.get("uf"))
                st.write("**Cidade:**", empresa.get("cidade"))
                st.write("**Telefone:**", empresa.get("telefone"))
            
            st.write("**Sócio Majoritário:**", empresa.get("socio_majoritario", "Não informado"))
            
            if st.button(f"📋 DADOS COMPLETOS", key=f"btn_completo_{idx}"):
                with st.spinner("🔄 Buscando dados completos..."):
                    completo = buscar_dados_completos(empresa.get("cnpj"))
                    if completo and completo.get("encontrado"):
                        st.session_state.detalhes_cnpj = completo.get("dados")
                        st.rerun()
    
    st.subheader("📥 Download dos Resultados")
    col_d1, col_d2 = st.columns(2)
    with col_d1:
        st.download_button("📊 CSV", exportar_csv(resultados), f"resultados_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv", key="down_csv")
    with col_d2:
        st.download_button("📄 TXT", exportar_txt(resultados), f"resultados_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt", key="down_txt")
else:
    st.info("📌 Nenhum resultado ainda. Use as abas acima para consultar CNPJs.")

st.caption(f"DETEC CNPJ v3.0 - Agente IA | Busca em Lote | {datetime.now().strftime('%d/%m/%Y %H:%M')}")
