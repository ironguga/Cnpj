"""Layouts posicionais oficiais dos arquivos de dados abertos do CNPJ.

Fonte: dicionário de dados da Receita Federal. Os CSVs vêm sem cabeçalho,
delimitados por ';', com aspas duplas, encoding latin-1, decimal com vírgula
e datas em YYYYMMDD.
"""

EMPRESAS = [
    "cnpj_basico",
    "razao_social",
    "natureza_juridica",
    "qualificacao_responsavel",
    "capital_social",
    "porte_empresa",
    "ente_federativo",
]

ESTABELECIMENTOS = [
    "cnpj_basico",
    "cnpj_ordem",
    "cnpj_dv",
    "matriz_filial",
    "nome_fantasia",
    "situacao_cadastral",
    "data_situacao_cadastral",
    "motivo_situacao",
    "cidade_exterior",
    "pais",
    "data_inicio_atividade",
    "cnae_principal",
    "cnae_secundaria",
    "tipo_logradouro",
    "logradouro",
    "numero",
    "complemento",
    "bairro",
    "cep",
    "uf",
    "municipio",
    "ddd1",
    "telefone1",
    "ddd2",
    "telefone2",
    "ddd_fax",
    "fax",
    "email",
    "situacao_especial",
    "data_situacao_especial",
]

SOCIOS = [
    "cnpj_basico",
    "identificador_socio",   # 1=PJ, 2=PF, 3=estrangeiro
    "nome_socio",
    "cpf_cnpj_socio",        # já vem mascarado pela Receita; não vai para exports
    "qualificacao_socio",
    "data_entrada",
    "pais",
    "representante_legal",
    "nome_representante",
    "qualificacao_representante",
    "faixa_etaria",          # 1=0-12 ... 9=80+, 0=não se aplica
]

SIMPLES = [
    "cnpj_basico",
    "opcao_simples",
    "data_opcao_simples",
    "data_exclusao_simples",
    "opcao_mei",
    "data_opcao_mei",
    "data_exclusao_mei",
]

DIMENSAO = ["codigo", "descricao"]

# Colunas por tabela lógica
COLUNAS = {
    "empresas": EMPRESAS,
    "estabelecimentos": ESTABELECIMENTOS,
    "socios": SOCIOS,
    "simples": SIMPLES,
    "cnaes": DIMENSAO,
    "municipios": DIMENSAO,
    "naturezas": DIMENSAO,
    "qualificacoes": DIMENSAO,
    "motivos": DIMENSAO,
    "paises": DIMENSAO,
}

# Zips publicados pela Receita, por tabela lógica
ZIPS = {
    "empresas": [f"Empresas{i}.zip" for i in range(10)],
    "estabelecimentos": [f"Estabelecimentos{i}.zip" for i in range(10)],
    "socios": [f"Socios{i}.zip" for i in range(10)],
    "simples": ["Simples.zip"],
    "cnaes": ["Cnaes.zip"],
    "municipios": ["Municipios.zip"],
    "naturezas": ["Naturezas.zip"],
    "qualificacoes": ["Qualificacoes.zip"],
    "motivos": ["Motivos.zip"],
    "paises": ["Paises.zip"],
}

TODOS_ZIPS = [z for zips in ZIPS.values() for z in zips]

# Arquivo usado como sentinela na detecção de competência
SENTINELA = "Empresas0.zip"


def nome_csv(nome_zip: str) -> str:
    """Empresas3.zip -> empresas3.csv (nome normalizado do CSV extraído)."""
    return nome_zip.removesuffix(".zip").lower() + ".csv"
