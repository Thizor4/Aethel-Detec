#!/bin/bash

echo "🔄 REINICIANDO DETEC CNPJ..."
echo "===================================="

# Parar tudo
echo "1. Parando processos..."
pkill -9 -f uvicorn 2>/dev/null
pkill -9 -f streamlit 2>/dev/null
fuser -k 8000/tcp 2>/dev/null
fuser -k 8501/tcp 2>/dev/null
sleep 2

# Verificar portas
echo "2. Verificando portas..."
lsof -i :8000 || echo "   Porta 8000 livre"
lsof -i :8501 || echo "   Porta 8501 livre"

# Iniciar API
echo "3. Iniciando API..."
cd /home/usuario/detec-cnpj/backend
source venv/bin/activate
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload > api.log 2>&1 &
API_PID=$!
echo "   API PID: $API_PID"
sleep 5

# Testar API
echo "4. Testando API..."
if curl -s http://localhost:8000/health > /dev/null; then
    echo "   ✅ API rodando!"
else
    echo "   ❌ API falhou. Verificando logs..."
    tail -10 api.log
    exit 1
fi

# Iniciar Streamlit
echo "5. Iniciando Streamlit..."
cd /home/usuario/detec-cnpj/frontend
source ../backend/venv/bin/activate
nohup streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true > streamlit.log 2>&1 &
STREAMLIT_PID=$!
echo "   Streamlit PID: $STREAMLIT_PID"
sleep 3

echo ""
echo "✅ SISTEMA REINICIADO COM SUCESSO!"
echo "===================================="
echo "🌐 URL: http://$(curl -4 -s ifconfig.me):8501"
echo "🔐 Login: admin / Admin123"
echo "===================================="
