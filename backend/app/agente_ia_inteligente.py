"""
DETEC CNPJ SaaS - Agente IA Inteligente
"""

import pandas as pd
import re
from typing import Dict, List, Any
from loguru import logger
from fuzzywuzzy import fuzz

class AgenteIAInteligente:
    
    PALAVRAS_CHAVE = {
        'cnpj': ['cnpj', 'cnpJ', 'cnp', 'inscricao', 'documento'],
        'razao_social': ['razao', 'razaosocial', 'razao_social', 'empresa', 'nome_empresa', 'company'],
        'nome_fantasia': ['fantasia', 'nome_fantasia', 'trading_name'],
        'capital_social': ['capital', 'capital_social', 'capitalsocial', 'equity'],
        'telefone': ['telefone', 'fone', 'phone', 'celular', 'contato', 'ddd_telefone'],
        'email': ['email', 'e-mail', 'mail', 'correio'],
        'socio': ['socio', 'sócio', 'proprietario', 'responsavel', 'owner', 'partner'],
        'uf': ['uf', 'estado', 'state'],
        'municipio': ['cidade', 'municipio', 'município', 'city'],
        'bairro': ['bairro', 'district', 'neighborhood'],
        'logradouro': ['logradouro', 'endereco', 'address', 'rua', 'street'],
        'numero': ['numero', 'número', 'number'],
        'cep': ['cep', 'zip', 'postal_code'],
        'situacao': ['situacao', 'status', 'situação', 'cadastral'],
        'porte': ['porte', 'size', 'tamanho']
    }
    
    def __init__(self):
        self.mapeamento = {}
    
    def identificar_coluna(self, nome_coluna: str) -> str:
        nome_lower = str(nome_coluna).lower().strip()
        for tipo, palavras in self.PALAVRAS_CHAVE.items():
            for palavra in palavras:
                if palavra in nome_lower:
                    return tipo
                if fuzz.ratio(palavra, nome_lower) > 80:
                    return tipo
        return 'desconhecido'
    
    def analisar_planilha(self, df: pd.DataFrame) -> Dict[str, str]:
        mapeamento = {}
        
        for coluna in df.columns:
            tipo = self.identificar_coluna(coluna)
            
            if tipo == 'cnpj' and 'cnpj' not in mapeamento:
                mapeamento['cnpj'] = coluna
            elif tipo == 'razao_social' and 'razao_social' not in mapeamento:
                mapeamento['razao_social'] = coluna
            elif tipo == 'municipio' and 'municipio' not in mapeamento:
                mapeamento['municipio'] = coluna
            elif tipo == 'uf' and 'uf' not in mapeamento:
                mapeamento['uf'] = coluna
            elif tipo == 'telefone' and 'telefone' not in mapeamento:
                mapeamento['telefone'] = coluna
            elif tipo == 'email' and 'email' not in mapeamento:
                mapeamento['email'] = coluna
            elif tipo == 'socio' and 'socio' not in mapeamento:
                mapeamento['socio'] = coluna
            elif tipo == 'capital_social' and 'capital_social' not in mapeamento:
                mapeamento['capital_social'] = coluna
            elif tipo == 'situacao' and 'situacao' not in mapeamento:
                mapeamento['situacao'] = coluna
            elif tipo == 'porte' and 'porte' not in mapeamento:
                mapeamento['porte'] = coluna
        
        # Se não encontrou CNPJ, procurar coluna com números de 14 dígitos
        if 'cnpj' not in mapeamento:
            for coluna in df.columns:
                amostra = df[coluna].dropna().astype(str).head(10).tolist()
                for valor in amostra:
                    if re.search(r'\d{14}', str(valor)):
                        mapeamento['cnpj'] = coluna
                        break
                if 'cnpj' in mapeamento:
                    break
        
        self.mapeamento = mapeamento
        logger.info(f"📋 Mapeamento: {mapeamento}")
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
    
    def processar_planilha(self, caminho_arquivo: str, uf_origem: str = None) -> List[Dict]:
        logger.info(f"📊 Processando: {caminho_arquivo}")
        
        # Tentar ler arquivo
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
                return []
        
        self.analisar_planilha(df)
        
        if 'cnpj' not in self.mapeamento:
            logger.error(f"Coluna de CNPJ não encontrada")
            return []
        
        dados = []
        for idx, row in df.iterrows():
            cnpj = self.limpar_cnpj(row.get(self.mapeamento.get('cnpj')))
            if not cnpj:
                continue
            
            registro = {
                'cnpj': cnpj,
                'razao_social': str(row.get(self.mapeamento.get('razao_social', ''))) if not pd.isna(row.get(self.mapeamento.get('razao_social', ''))) else '',
                'uf': uf_origem[:2] if uf_origem else '',
                'municipio': str(row.get(self.mapeamento.get('municipio', ''))) if not pd.isna(row.get(self.mapeamento.get('municipio', ''))) else '',
                'telefone': self.limpar_telefone(row.get(self.mapeamento.get('telefone', ''))),
                'email': str(row.get(self.mapeamento.get('email', ''))) if not pd.isna(row.get(self.mapeamento.get('email', ''))) else '',
                'socio_majoritario': str(row.get(self.mapeamento.get('socio', ''))) if not pd.isna(row.get(self.mapeamento.get('socio', ''))) else '',
                'capital_social': self.extrair_capital(row.get(self.mapeamento.get('capital_social', 0))),
                'situacao_cadastral': str(row.get(self.mapeamento.get('situacao', 'ATIVA'))) if not pd.isna(row.get(self.mapeamento.get('situacao', 'ATIVA'))) else 'ATIVA',
                'porte': str(row.get(self.mapeamento.get('porte', ''))) if not pd.isna(row.get(self.mapeamento.get('porte', ''))) else '',
                'fonte': 'importacao_ia'
            }
            
            dados.append(registro)
            
            if len(dados) % 50000 == 0:
                logger.info(f"  Processadas {len(dados)} linhas...")
        
        logger.info(f"✅ Processado: {len(dados)} registros")
        return dados

agente_ia = AgenteIAInteligente()
