"""
DETEC CNPJ SaaS - Agente IA
Leitor inteligente de planilhas Excel e enriquecimento de dados
"""

import pandas as pd
import re
import os
from typing import Dict, List, Optional, Any
from loguru import logger
from sqlalchemy.orm import Session
from fuzzywuzzy import fuzz, process

class AgenteIA:
    """
    Agente Inteligente que lê planilhas, entende os dados e complementa informações
    """
    
    def __init__(self, db_session: Session = None):
        self.db = db_session
        self.colunas_mapeadas = {}
        self.cnpjs_processados = set()
        self.planilha_cache = None
    
    def detectar_colunas(self, df: pd.DataFrame) -> Dict[str, str]:
        """
        Detecta automaticamente qual coluna contém qual informação
        """
        colunas = {col: col.lower() for col in df.columns}
        
        # Palavras-chave para cada tipo de dado
        padroes = {
            'cnpj': ['cnpj', 'cnpJ', 'cnp', 'inscricao', 'inscrição'],
            'razao_social': ['razao', 'razaosocial', 'razao_social', 'empresa', 'nome_empresa'],
            'nome_fantasia': ['fantasia', 'nome_fantasia', 'nome_fantasia'],
            'capital_social': ['capital', 'capital_social', 'capitalsocial', 'valor_capital'],
            'uf': ['uf', 'estado', 'sigla_uf', 'sigla'],
            'cidade': ['cidade', 'municipio', 'município', 'city'],
            'bairro': ['bairro', 'district', 'neighborhood'],
            'logradouro': ['logradouro', 'endereco', 'address', 'rua', 'avenida'],
            'numero': ['numero', 'número', 'number'],
            'cep': ['cep', 'zip', 'codigo_postal', 'postal_code'],
            'telefone': ['telefone', 'fone', 'phone', 'celular', 'contato'],
            'email': ['email', 'e-mail', 'mail', 'correio'],
            'socio': ['socio', 'sócio', 'proprietario', 'responsavel', 'owner'],
            'cpf_socio': ['cpf', 'cpf_socio', 'documento', 'doc_socio'],
            'situacao': ['situacao', 'status', 'situação', 'ativo']
        }
        
        mapeamento = {}
        for campo, palavras in padroes.items():
            for col, col_lower in colunas.items():
                for palavra in palavras:
                    if palavra in col_lower:
                        mapeamento[campo] = col
                        break
                if campo in mapeamento:
                    break
        
        logger.info(f"🔍 Mapeamento detectado: {mapeamento}")
        return mapeamento
    
    def carregar_planilha(self, caminho_arquivo: str) -> pd.DataFrame:
        """
        Carrega e interpreta a planilha automaticamente
        """
        try:
            if caminho_arquivo.endswith('.xlsx'):
                df = pd.read_excel(caminho_arquivo, engine='openpyxl')
            elif caminho_arquivo.endswith('.csv'):
                df = pd.read_csv(caminho_arquivo, encoding='utf-8')
            else:
                raise ValueError(f"Formato não suportado: {caminho_arquivo}")
            
            logger.info(f"📊 Planilha carregada: {len(df)} linhas, {len(df.columns)} colunas")
            
            # Detectar colunas automaticamente
            self.colunas_mapeadas = self.detectar_colunas(df)
            self.planilha_cache = df
            
            return df
            
        except Exception as e:
            logger.error(f"❌ Erro ao carregar planilha: {e}")
            raise
    
    def extrair_cnpjs(self, df: pd.DataFrame = None) -> List[str]:
        """
        Extrai e valida todos os CNPJs da planilha
        """
        if df is None:
            df = self.planilha_cache
        
        coluna_cnpj = self.colunas_mapeadas.get('cnpj')
        if not coluna_cnpj:
            # Tentar encontrar qualquer coluna que pareça ter CNPJ
            for col in df.columns:
                amostra = str(df[col].iloc[0]) if len(df) > 0 else ""
                if re.search(r'\d{14}', amostra):
                    coluna_cnpj = col
                    break
        
        if not coluna_cnpj:
            logger.error("❌ Não foi possível encontrar coluna de CNPJ")
            return []
        
        cnpjs = []
        for val in df[coluna_cnpj].astype(str):
            cnpj_limpo = re.sub(r'\D', '', val)
            if len(cnpj_limpo) == 14:
                cnpjs.append(cnpj_limpo)
        
        logger.info(f"✅ Extraídos {len(cnpjs)} CNPJs válidos")
        return list(set(cnpjs))  # Remove duplicatas
    
    async def buscar_informacoes_faltantes(self, cnpj: str, api_service=None) -> Dict:
        """
        Busca informações faltantes via API
        """
        dados = {}
        
        # Tentar buscar via API se disponível
        if api_service:
            try:
                resultado = await api_service.consultar_cnpj(cnpj)
                if resultado:
                    dados = resultado
                    logger.info(f"📡 API complementou dados para {cnpj}")
            except Exception as e:
                logger.warning(f"⚠️ API falhou para {cnpj}: {e}")
        
        return dados
    
    def preparar_para_banco(self, df: pd.DataFrame = None) -> List[Dict]:
        """
        Prepara os dados para inserção no banco
        """
        if df is None:
            df = self.planilha_cache
        
        registros = []
        colunas = self.colunas_mapeadas
        
        for idx, row in df.iterrows():
            registro = {
                'cnpj': self._limpar_cnpj(row.get(colunas.get('cnpj', ''))) if colunas.get('cnpj') else '',
                'razao_social': self._limpar_texto(row.get(colunas.get('razao_social', ''))) if colunas.get('razao_social') else '',
                'nome_fantasia': self._limpar_texto(row.get(colunas.get('nome_fantasia', ''))) if colunas.get('nome_fantasia') else '',
                'capital_social': self._extrair_numero(row.get(colunas.get('capital_social', ''))) if colunas.get('capital_social') else 0,
                'uf': self._limpar_texto(row.get(colunas.get('uf', ''))) if colunas.get('uf') else '',
                'cidade': self._limpar_texto(row.get(colunas.get('cidade', ''))) if colunas.get('cidade') else '',
                'bairro': self._limpar_texto(row.get(colunas.get('bairro', ''))) if colunas.get('bairro') else '',
                'logradouro': self._limpar_texto(row.get(colunas.get('logradouro', ''))) if colunas.get('logradouro') else '',
                'numero': self._limpar_texto(row.get(colunas.get('numero', ''))) if colunas.get('numero') else '',
                'cep': self._limpar_texto(row.get(colunas.get('cep', ''))) if colunas.get('cep') else '',
                'telefone': self._limpar_telefone(row.get(colunas.get('telefone', ''))) if colunas.get('telefone') else '',
                'email': self._limpar_email(row.get(colunas.get('email', ''))) if colunas.get('email') else '',
                'socio_majoritario': self._limpar_texto(row.get(colunas.get('socio', ''))) if colunas.get('socio') else '',
                'cpf_socio': self._limpar_cpf(row.get(colunas.get('cpf_socio', ''))) if colunas.get('cpf_socio') else '',
                'situacao_cadastral': self._limpar_texto(row.get(colunas.get('situacao', ''))) if colunas.get('situacao') else 'ATIVA',
                'fonte': 'planilha_importada'
            }
            
            # Só adiciona se tiver CNPJ
            if registro['cnpj'] and len(registro['cnpj']) == 14:
                registros.append(registro)
        
        logger.info(f"📝 Preparados {len(registros)} registros para banco")
        return registros
    
    def _limpar_cnpj(self, valor: Any) -> str:
        """Limpa e valida CNPJ"""
        if pd.isna(valor):
            return ""
        return re.sub(r'\D', '', str(valor))
    
    def _limpar_cpf(self, valor: Any) -> str:
        """Limpa e valida CPF"""
        if pd.isna(valor):
            return ""
        cpf = re.sub(r'\D', '', str(valor))
        return cpf if len(cpf) == 11 else ""
    
    def _limpar_telefone(self, valor: Any) -> str:
        """Limpa telefone"""
        if pd.isna(valor):
            return ""
        return re.sub(r'\D', '', str(valor))
    
    def _limpar_email(self, valor: Any) -> str:
        """Limpa email"""
        if pd.isna(valor):
            return ""
        return str(valor).strip().lower()
    
    def _limpar_texto(self, valor: Any) -> str:
        """Limpa texto"""
        if pd.isna(valor):
            return ""
        return str(valor).strip()
    
    def _extrair_numero(self, valor: Any) -> float:
        """Extrai número de texto"""
        if pd.isna(valor):
            return 0
        numeros = re.findall(r'[\d,]+', str(valor))
        if numeros:
            num = numeros[0].replace(',', '.')
            try:
                return float(num)
            except:
                return 0
        return 0

agente_ia = AgenteIA()
