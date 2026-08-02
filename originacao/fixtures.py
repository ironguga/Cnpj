"""Fixtures sintéticas nos layouts oficiais da Receita.

Cada empresa exercita uma regra de exclusão ou um caso de parsing isolado,
para os testes falharem pelo motivo certo. Usadas pelo smoke test (sem baixar
os 85 GB reais) e pelos testes automatizados.

Empresas geradas (cnpj_basico → caso):
  00000001  alvo perfeito (ativa, madura, sócios 61-80, contabilidade, 2 filiais)
  00000002  situação cadastral baixada (08)        → filtro duro
  00000003  MEI                                    → filtro duro
  00000004  sócio PF faixa 4 (31-40, sucessor)     → filtro duro
  00000005  natureza jurídica pública (1031)       → filtro duro
  00000006  sócio PJ (holding) no quadro           → penalidade/descarte
  00000007  empresa jovem (< 15 anos)              → penalidade maturidade
  00000008  cadastro zumbi (> 60 anos)             → penalidade maturidade
  00000009  quadro grande (5 sócios)               → penalidade concentração
  00000010  parsing: acentos, ';' em campo, capital decimal, sócio duplicado,
            faixa 0, representante legal de sócio idoso
  00000011  entrada de sócio novo em 2024          → penalidade estabilidade
  00000012  CNAE fora do perfil (supermercado)     → fora do escopo
"""

from __future__ import annotations

import csv
from pathlib import Path

COMPETENCIA_FIXTURE = "0000-00"


def _emp(cnpj, razao, nat="2062", qual="49", capital="100000,00", porte="05", ente=""):
    return [cnpj, razao, nat, qual, capital, porte, ente]


def _est(cnpj, ordem="0001", dv="81", mf="1", fantasia="", sit="02",
         dsit="20050101", motivo="00", dini="19900102", cnae="6920601",
         cnae_sec="", log="DAS FLORES", uf="RS", mun="0001",
         sit_esp="", dsit_esp="0"):
    return [
        cnpj, ordem, dv, mf, fantasia, sit, dsit, motivo,
        "", "",  # cidade_exterior, pais
        dini, cnae, cnae_sec,
        "RUA", log, "100", "", "CENTRO", "90000000", uf, mun,
        "51", "32000000", "", "", "", "", "contato@exemplo.com.br",
        sit_esp, dsit_esp,
    ]


def _soc(cnpj, nome, faixa, ident="2", cpf="***123456**", qual="49",
         entrada="19950101", rep_cpf="", rep_nome="", rep_qual=""):
    return [cnpj, ident, nome, cpf, qual, entrada, "", rep_cpf, rep_nome, rep_qual, faixa]


EMPRESAS = [
    _emp("00000001", "CONTABILIDADE HORIZONTE LTDA", capital="500000,00"),
    _emp("00000002", "COMERCIO BAIXADO LTDA"),
    _emp("00000003", "MEI DO BAIRRO", nat="2135", capital="5000,00", porte="01"),
    _emp("00000004", "SUCESSOR PRESENTE LTDA"),
    _emp("00000005", "MUNICIPIO DE EXEMPLO", nat="1031", qual="05", capital="0,00", ente="MUNICIPIO DE EXEMPLO - RS"),
    _emp("00000006", "OPERADORA COM HOLDING LTDA"),
    _emp("00000007", "EMPRESA JOVEM LTDA", porte="03"),
    _emp("00000008", "CADASTRO ZUMBI SA", nat="2046"),
    _emp("00000009", "QUADRO GRANDE LTDA"),
    _emp("00000010", "AÇÃO & GESTÃO LTDA", capital="1234,56", porte="03"),
    _emp("00000011", "ENTRADA RECENTE LTDA"),
    _emp("00000012", "SUPERMERCADO FORA DO PERFIL LTDA"),
]

ESTABELECIMENTOS = [
    _est("00000001"),
    _est("00000001", ordem="0002", mf="2", uf="SP", mun="0002"),
    _est("00000001", ordem="0003", mf="2", uf="RS"),
    _est("00000002", sit="08", dsit="20150101"),
    _est("00000003", cnae="8121400", dini="20180101", dsit_esp="00000000"),
    _est("00000004"),
    _est("00000005", cnae="8411600"),
    _est("00000006", cnae="5250802", uf="SP", mun="0002"),
    _est("00000007", dini="20210301"),
    _est("00000008", dini="19500101"),
    _est("00000009"),
    _est("00000010", cnae="6920601", cnae_sec="7120100,4930202",
         log="AV BRASIL; KM 2", uf="SP", mun="0002"),
    _est("00000011"),
    _est("00000012", cnae="4711302"),
]

SOCIOS = [
    _soc("00000001", "JOAO DA SILVA", "7"),
    _soc("00000001", "MARIA DA SILVA", "8", cpf="***654321**", qual="22"),
    _soc("00000004", "PEDRO FUNDADOR", "7"),
    _soc("00000004", "LUCAS SUCESSOR", "4", cpf="***222222**", qual="22"),
    _soc("00000006", "HOLDING PARTICIPACOES SA", "0", ident="1", cpf="11222333000181", qual="22"),
    _soc("00000006", "RUI FUNDADOR", "7", cpf="***333333**"),
    _soc("00000009", "SOCIO UM", "6"),
    _soc("00000009", "SOCIO DOIS", "6", cpf="***444444**", qual="22"),
    _soc("00000009", "SOCIO TRES", "7", cpf="***555555**", qual="22"),
    _soc("00000009", "SOCIO QUATRO", "7", cpf="***666666**", qual="22"),
    _soc("00000009", "SOCIO CINCO", "6", cpf="***777777**", qual="22"),
    # 00000010: linha duplicada de propósito (a base real tem duplicatas),
    # sócia com faixa 0 e sócio idoso com representante legal (procuração)
    _soc("00000010", "JOSÉ AÇORIANO", "8",
         rep_cpf="***888888**", rep_nome="CARLOS FILHO", rep_qual="05"),
    _soc("00000010", "JOSÉ AÇORIANO", "8",
         rep_cpf="***888888**", rep_nome="CARLOS FILHO", rep_qual="05"),
    _soc("00000010", "ANA SEM IDADE", "0", cpf="***999999**", qual="22"),
    _soc("00000011", "SOCIO ANTIGO", "7"),
    _soc("00000011", "SOCIO NOVO ENTRANTE", "6", cpf="***101010**", qual="22", entrada="20240501"),
    _soc("00000012", "DONO DO MERCADO", "7"),
]

SIMPLES = [
    ["00000001", "N", "0", "0", "N", "0", "0"],
    ["00000003", "S", "20180101", "0", "S", "20180101", "0"],
    ["00000007", "S", "20210301", "0", "N", "0", "0"],
]

CNAES = [
    ["6920601", "Atividades de contabilidade"],
    ["8121400", "Limpeza em prédios e em domicílios"],
    ["5250802", "Atividades de despachantes aduaneiros"],
    ["4711302", "Comércio varejista - supermercados"],
    ["8411600", "Administração pública em geral"],
    ["7120100", "Testes e análises técnicas"],
    ["4930202", "Transporte rodoviário de carga"],
]

MUNICIPIOS = [["0001", "PORTO ALEGRE"], ["0002", "SÃO PAULO"]]
NATUREZAS = [
    ["2062", "Sociedade Empresária Limitada"],
    ["2046", "Sociedade Anônima Fechada"],
    ["2135", "Empresário (Individual)"],
    ["1031", "Órgão Público do Poder Executivo Municipal"],
]
QUALIFICACOES = [
    ["49", "Sócio-Administrador"],
    ["22", "Sócio"],
    ["05", "Administrador"],
]
MOTIVOS = [["00", "SEM MOTIVO"], ["01", "EXTINCAO POR ENCERRAMENTO LIQUIDACAO VOLUNTARIA"]]
PAISES = [["105", "BRASIL"]]


def _escrever(caminho: Path, linhas: list[list[str]]) -> None:
    with open(caminho, "w", encoding="latin-1", newline="") as f:
        w = csv.writer(f, delimiter=";", quoting=csv.QUOTE_ALL, lineterminator="\r\n")
        w.writerows(linhas)


def gerar(dir_csv: Path) -> Path:
    """Gera os CSVs sintéticos no diretório dado, fragmentados como na base real."""
    dir_csv.mkdir(parents=True, exist_ok=True)
    _escrever(dir_csv / "empresas0.csv", EMPRESAS[:7])
    _escrever(dir_csv / "empresas1.csv", EMPRESAS[7:])
    _escrever(dir_csv / "estabelecimentos0.csv", ESTABELECIMENTOS[:8])
    _escrever(dir_csv / "estabelecimentos1.csv", ESTABELECIMENTOS[8:])
    _escrever(dir_csv / "socios0.csv", SOCIOS[:9])
    _escrever(dir_csv / "socios1.csv", SOCIOS[9:])
    _escrever(dir_csv / "simples.csv", SIMPLES)
    _escrever(dir_csv / "cnaes.csv", CNAES)
    _escrever(dir_csv / "municipios.csv", MUNICIPIOS)
    _escrever(dir_csv / "naturezas.csv", NATUREZAS)
    _escrever(dir_csv / "qualificacoes.csv", QUALIFICACOES)
    _escrever(dir_csv / "motivos.csv", MOTIVOS)
    _escrever(dir_csv / "paises.csv", PAISES)
    return dir_csv
