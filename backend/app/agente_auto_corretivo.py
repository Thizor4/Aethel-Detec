"""
DETEC CNPJ SaaS - Agente IA Autocorretivo
Lê qualquer planilha e se adapta automaticamente
"""

import pandas as pd
import re
import os
from sqlalchemy import text, inspect
from typing import Dict, List, Any
from loguru import logger
from fuzzywuzzy import fuzz

class AgenteAutoCorretivo:
    """
    Agente que lê qualquer planilha e se adapta dinamicamente
    """
    
    def __init__(self, db_session):
        self.db = db_session
        self.engine = db_session.bind
        self.mapeamento = {}
        self.nome_tabela = "cnpj_cadastro"
    
    def identificar_colunas(self, df: pd.DataFrame) -> Dict[str, str]:
        """Identifica automaticamente cada coluna"""
        mapeamento = {}
        
        # Palavras-chave para cada campo
        palavras = {
            'cnpj': ['cnpj', 'cnpJ', 'cnp', 'inscricao', 'documento'],
            'razao_social': ['razao', 'razaosocial', 'razao_social', 'empresa', 'nome_empresa'],
            'nome_fantasia': ['fantasia', 'nome_fantasia'],
            'capital_social': ['capital', 'capital_social', 'capitalsocial', 'equity'],
            'telefone': ['telefone', 'fone', 'phone', 'celular', 'contato'],
            'email': ['email', 'e-mail', 'mail', 'correio'],
            'socio': ['socio', 'sócio', 'proprietario', 'responsavel', 'owner'],
            'uf': ['uf', 'estado', 'state'],
            'municipio': ['cidade', 'municipio', 'município', 'city'],
            'bairro': ['bairro', 'district', 'neighborhood'],
            'logradouro': ['logradouro', 'endereco', 'address', 'rua'],
            'numero': ['numero', 'número', 'number'],
            'cep': ['cep', 'zip', 'postal_code'],
            'situacao': ['situacao', 'status', 'situação', 'cadastral'],
            'porte': ['porte', 'size', 'tamanho']
        }
        
        for coluna in df.columns:
            nome_lower = str(coluna).lower()
            for campo, chaves in palavras.items():
                for chave in chaves:
                    if chave in nome_lower or fuzz.ratio(chave, nome_lower) > 80:
                        if campo not in mapeamento:
                            mapeamento[campo] = coluna
                        break
        
        return mapeamento
    
    def limpar_cnpj(self, valor) -> str:
        if pd.isna(valor):
            return ""
        numeros = re.sub(r'\D', '', str(valor))
        return numeros if len(numeros) == 14 else ""
    
    def limpar_telefone(self, valor) -> str:
        if pd.isna(valor):
            return ""
        return re.sub(r'\D', '', str(valor))
    
    def extrair_capital(self, valor) -> float:
        if pd.isna(valor):
            return 0
        try:
            if isinstance(valor, (int, float)):
                return float(valor)
            valor_str = str(valor).replace('R$', '').replace('.', '').replace(',', '.').strip()
            return float(valor_str) if valor_str else 0
        except:
            return 0
    
    def sincronizar_tabela(self, df: pd.DataFrame):
        """Sincroniza a tabela do banco com as colunas identificadas"""
        inspector = inspect(self.engine)
        colunas_existentes = [c['name'] for c in inspector.get_columns(self.nome_tabela)]
        
        # Colunas que queremos no banco
        colunas_necessarias = {
            'cnpj': 'VARCHAR(14)',
            'razao_social': 'VARCHAR(300)',
            'nome_fantasia': 'VARCHAR(200)',
            'capital_social': 'FLOAT',
            'uf': 'VARCHAR(2)',
            'municipio': 'VARCHAR(100)',
            'bairro': 'VARCHAR(100)',
            'logradouro': 'VARCHAR(200)',
            'numero': 'VARCHAR(20)',
            'cep': 'VARCHAR(10)',
            'telefone': 'VARCHAR(50)',
            'email': 'VARCHAR(100)',
            'socio_majoritario': 'VARCHAR(200)',
            'situacao_cadastral': 'VARCHAR(50)',
            'porte': 'VARCHAR(50)',
            'fonte': 'VARCHAR(50)',
            'data_atualizacao': 'TIMESTAMP'
        }
        
        with self.engine.connect() as conn:
            for coluna, tipo in colunas_necessarias.items():
                if coluna not in colunas_existentes:
                    try:
                        conn.execute(text(f"ALTER TABLE {self.nome_tabela} ADD COLUMN {coluna} {tipo}"))
                        logger.info(f"✅ Coluna adicionada: {coluna}")
                    except Exception as e:
                        logger.warning(f"Erro ao adicionar {coluna}: {e}")
            conn.commit()
    
    def processar_planilha(self, caminho_arquivo: str, uf_origem: str = None) -> int:
        """Processa a planilha e insere no banco"""
        logger.info(f"📊 Processando: {caminho_arquivo}")
        
        # Ler arquivo
        df = None
        for sep in [',', ';', '\t']:
            try:
                df = pd.read_csv(caminho_arquivo, encoding='utf-8', sep=sep, low_memory=False)
                if len(df.columns) > 1:
                    break
            except:
                continue
        
        if df is None:
            try:
                df = pd.read_excel(caminho_arquivo, engine='openpyxl')
            except:
                logger.error(f"Não foi possível ler: {caminho_arquivo}")
                return 0
        
        # Identificar colunas
        mapeamento = self.identificar_colunas(df)
        logger.info(f"📋 Mapeamento: {mapeamento}")
        
        # Sincronizar tabela
        self.sincronizar_tabela(df)
        
        if 'cnpj' not in mapeamento:
            logger.warning(f"Coluna CNPJ não encontrada em {caminho_arquivo}")
            return 0
        
        # Processar e inserir
        inseridos = 0
        for idx, row in df.iterrows():
            cnpj = self.limpar_cnpj(row.get(mapeamento.get('cnpj')))
            if not cnpj:
                continue
            
            # Verificar se já existe
            with self.engine.connect() as conn:
                result = conn.execute(text(f"SELECT id FROM {self.nome_tabela} WHERE cnpj = :cnpj"), {"cnpj": cnpj})
                if result.first():
                    continue
            
            # Construir dados
            dados = {
                'cnpj': cnpj,
                'razao_social': str(row.get(mapeamento.get('razao_social', '')))[:300] if not pd.isna(row.get(mapeamento.get('razao_social', ''))) else '',
                'uf': uf_origem[:2] if uf_origem else '',
                'municipio': str(row.get(mapeamento.get('municipio', '')))[:100] if not pd.isna(row.get(mapeamento.get('municipio', ''))) else '',
                'telefone': self.limpar_telefone(row.get(mapeamento.get('telefone', ''))),
                'email': str(row.get(mapeamento.get('email', '')))[:100] if not pd.isna(row.get(mapeamento.get('email', ''))) else '',
                'socio_majoritario': str(row.get(mapeamento.get('socio', '')))[:200] if not pd.isna(row.get(mapeamento.get('socio', ''))) else '',
                'capital_social': self.extrair_capital(row.get(mapeamento.get('capital_social', 0))),
                'situacao_cadastral': str(row.get(mapeamento.get('situacao', 'ATIVA')))[:50] if not pd.isna(row.get(mapeamento.get('situacao', 'ATIVA'))) else 'ATIVA',
                'porte': str(row.get(mapeamento.get('porte', '')))[:50] if not pd.isna(row.get(mapeamento.get('porte', ''))) else '',
                'fonte': 'importacao_ia',
                'data_atualizacao': pd.Timestamp.now()
            }
            
            # Inserir
            try:
                cols = ', '.join(dados.keys())
                placeholders = ', '.join([f":{k}" for k in dados.keys()])
                with self.engine.connect() as conn:
                    conn.execute(text(f"INSERT INTO {self.nome_tabela} ({cols}) VALUES ({placeholders})"), dados)
                    conn.commit()
                    inseridos += 1
            except Exception as e:
                logger.error(f"Erro ao inserir {cnpj}: {e}")
            
            if inseridos % 5000 == 0:
                logger.info(f"  Progresso: {inseridos} inseridos...")
        
        logger.info(f"✅ {os.path.basename(caminho_arquivo)}: {inseridos} CNPJs")
        return inseridos

def processar_todos_arquivos(db_session):
    """Processa todos os arquivos na pasta data/estados"""
    BASE_DIR = "/home/usuario/detec-cnpj/data/estados"
    agente = AgenteAutoCorretivo(db_session)
    total = 0
    
    for uf_pasta in sorted(os.listdir(BASE_DIR)):
        caminho_uf = os.path.join(BASE_DIR, uf_pasta)
        if not os.path.isdir(caminho_uf):
            continue
        
        logger.info(f"\n📌 Processando: {uf_pasta}")
        
        for arquivo in os.listdir(caminho_uf):
            if arquivo.endswith('.csv') or arquivo.endswith('.xlsx'):
                caminho = os.path.join(caminho_uf, arquivo)
                total += agente.processar_planilha(caminho, uf_pasta)
    
    return total
