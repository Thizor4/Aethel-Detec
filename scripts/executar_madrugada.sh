#!/bin/bash
# Execução noturna - Roda todas as madrugadas

LOG_FILE="/home/usuario/detec-cnpj/logs/atualizacao_$(date +%Y%m%d).log"

echo "==========================================" >> $LOG_FILE
echo "🔄 ATUALIZAÇÃO NOTURNA - $(date)" >> $LOG_FILE
echo "==========================================" >> $LOG_FILE

cd /home/usuario/detec-cnpj
source backend/venv/bin/activate

# Executar atualização contínua
python scripts/atualizacao_continua.py >> $LOG_FILE 2>&1

# Registrar estatísticas
echo "" >> $LOG_FILE
echo "📊 ESTATÍSTICAS PÓS-ATUALIZAÇÃO:" >> $LOG_FILE
sudo -u postgres psql -d detec_cnpj -c "SELECT COUNT(*) as total_cnpjs, SUM(CASE WHEN capital_social > 0 THEN 1 ELSE 0 END) as com_capital FROM cnpj_cadastro;" >> $LOG_FILE

echo "==========================================" >> $LOG_FILE
echo "✅ ATUALIZAÇÃO NOTURNA CONCLUÍDA - $(date)" >> $LOG_FILE
echo "==========================================" >> $LOG_FILE
