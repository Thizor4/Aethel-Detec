"""
DETEC CNPJ SaaS - Gerador Automático de CNPJs
Gera CNPJs fictícios com formato válido para testes
"""

import random
import re
from typing import List, Optional

class CNPJGenerator:
    """Gerador de CNPJs fictícios (apenas para testes)"""
    
    # Bases de dados fictícias
    RAZOES_SOCIAIS = [
        "TECNOLOGIA", "CONSULTORIA", "COMERCIO", "SERVICOS", "INDUSTRIA",
        "LOGISTICA", "DISTRIBUIDORA", "REPRESENTACOES", "PARTICIPACOES",
        "HOLDING", "INVESTIMENTOS", "ENGENHARIA", "CONSTRUCAO", "AGRONEGOCIO",
        "SAUDE", "EDUCACAO", "FINANCEIRA", "SEGUROS", "TRANSPORTES", "TURISMO"
    ]
    
    SUFIXOS = ["LTDA", "SA", "MEI", "EIRELI", "ME", "EPP"]
    
    NOMES_SOCIOS = [
        "JOSE SILVA", "MARIA SANTOS", "PEDRO COSTA", "ANA OLIVEIRA",
        "CARLOS PEREIRA", "FERNANDA LIMA", "ROBERTO ALVES", "PATRICIA FERREIRA",
        "RICARDO RODRIGUES", "CAMILA GOMES", "EDUARDO MARTINS", "LUCIANA ARAUJO",
        "GABRIEL ROCHA", "BEATRIZ RIBEIRO", "THIAGO CARVALHO", "JULIANA ALMEIDA"
    ]
    
    CIDADES = [
        ("SAO PAULO", "SP"), ("RIO DE JANEIRO", "RJ"), ("BELO HORIZONTE", "MG"),
        ("PORTO ALEGRE", "RS"), ("CURITIBA", "PR"), ("BRASILIA", "DF"),
        ("SALVADOR", "BA"), ("RECIFE", "PE"), ("FORTALEZA", "CE"),
        ("GOIANIA", "GO"), ("CAMPINAS", "SP"), ("SANTOS", "SP")
    ]
    
    @staticmethod
    def calcular_digito(cnpj_parcial: str) -> int:
        """Calcula dígito verificador do CNPJ"""
        peso1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        peso2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        
        soma = sum(int(cnpj_parcial[i]) * peso1[i] for i in range(12))
        resto = soma % 11
        digito1 = 0 if resto < 2 else 11 - resto
        
        soma = digito1 * 2 + sum(int(cnpj_parcial[i]) * peso2[i+1] for i in range(12))
        resto = soma % 11
        digito2 = 0 if resto < 2 else 11 - resto
        
        return digito1 * 10 + digito2
    
    @classmethod
    def gerar_cnpj(cls, base: Optional[str] = None) -> str:
        """Gera um CNPJ válido"""
        if base and len(base) == 8:
            cnpj_base = base
        else:
            cnpj_base = ''.join(str(random.randint(0, 9)) for _ in range(8))
        
        cnpj_12 = cnpj_base + '0001'  # Matriz + filial 01
        digito = cls.calcular_digito(cnpj_12)
        return f"{cnpj_12}{digito:02d}"
    
    @classmethod
    def gerar_empresa_ficticia(cls, cnpj: str = None) -> dict:
        """Gera dados fictícios para uma empresa"""
        if not cnpj:
            cnpj = cls.gerar_cnpj()
        
        cidade, uf = random.choice(cls.CIDADES)
        capital = random.choice([5000000, 8000000, 12000000, 15000000, 20000000, 50000000])
        razao_base = random.choice(cls.RAZOES_SOCIAIS)
        sufixo = random.choice(cls.SUFIXOS)
        
        return {
            "cnpj": cnpj,
            "razao_social": f"{razao_base} {random.randint(100, 999)} {sufixo}",
            "nome_fantasia": f"{razao_base[:15]} {random.randint(1, 99)}",
            "capital_social": capital,
            "natureza_juridica": "2062" if sufixo == "LTDA" else "2053",
            "natureza_juridica_descricao": f"Sociedade Empresária {sufixo}",
            "porte": random.choice(["MICRO", "PEQUENA", "MEDIA", "GRANDE"]),
            "data_inicio_atividade": f"{random.randint(2000, 2023)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}",
            "situacao_cadastral": random.choice(["ATIVA", "ATIVA", "ATIVA", "SUSPENSA"]),
            "endereco": {
                "logradouro": f"Rua {random.choice(['A', 'B', 'C'])} {random.randint(100, 9999)}",
                "numero": str(random.randint(1, 9999)),
                "complemento": f"Sala {random.randint(1, 50)}",
                "cep": f"{random.randint(10000, 99999)}-{random.randint(100, 999)}",
                "bairro": f"Bairro {random.choice(['Central', 'Norte', 'Sul', 'Leste', 'Oeste'])}",
                "municipio": cidade,
                "uf": uf
            },
            "telefone": f"({random.choice(['11', '21', '31', '41', '51'])}) {random.randint(90000, 99999)}-{random.randint(1000, 9999)}",
            "email": f"contato@{razao_base.lower()}{random.randint(1, 99)}.com.br",
            "socios": [
                {
                    "nome": random.choice(cls.NOMES_SOCIOS),
                    "qualificacao": "SÓCIO-ADMINISTRADOR",
                    "capital_contribuido": capital if random.random() > 0.5 else capital * 0.6
                },
                {
                    "nome": random.choice(cls.NOMES_SOCIOS),
                    "qualificacao": "SÓCIO",
                    "capital_contribuido": capital * 0.4 if random.random() > 0.5 else 0
                }
            ] if random.random() > 0.3 else [{
                "nome": random.choice(cls.NOMES_SOCIOS),
                "qualificacao": "SÓCIO-ADMINISTRADOR ÚNICO",
                "capital_contribuido": capital
            }]
        }
    
    @classmethod
    def gerar_lote(cls, quantidade: int, capital_minimo: float = 0, uf_filtro: List[str] = None) -> List[dict]:
        """Gera lote de empresas fictícias com filtros"""
        empresas = []
        uf_filtro = uf_filtro or []
        
        while len(empresas) < quantidade:
            empresa = cls.gerar_empresa_ficticia()
            
            # Aplicar filtros
            if capital_minimo > 0 and empresa["capital_social"] < capital_minimo:
                continue
            if uf_filtro and empresa["endereco"]["uf"] not in uf_filtro:
                continue
            
            empresas.append(empresa)
        
        return empresas

# Instância global
generator = CNPJGenerator()
