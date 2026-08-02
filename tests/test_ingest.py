"""Ingestão fim a fim sobre as fixtures: parsing, tipos, dedup e idempotência."""

from datetime import date

from originacao import ingest
from originacao.fixtures import COMPETENCIA_FIXTURE


def test_contagens(base):
    con, _ = base
    assert con.execute("SELECT count(*) FROM p_empresas").fetchone()[0] == 12
    assert con.execute("SELECT count(*) FROM p_estabelecimentos").fetchone()[0] == 14
    assert con.execute("SELECT count(*) FROM p_simples").fetchone()[0] == 3


def test_socios_deduplicados(base):
    con, _ = base
    # 17 linhas brutas, 1 duplicata exata -> 16 no parquet
    assert con.execute("SELECT count(*) FROM v_socios").fetchone()[0] == 17
    assert con.execute("SELECT count(*) FROM p_socios").fetchone()[0] == 16


def test_capital_social_decimal_com_virgula(base):
    con, _ = base
    capital = con.execute(
        "SELECT capital_social FROM p_empresas WHERE cnpj_basico = '00000010'"
    ).fetchone()[0]
    assert capital == 1234.56


def test_encoding_acentos_preservados(base):
    con, _ = base
    razao = con.execute(
        "SELECT razao_social FROM p_empresas WHERE cnpj_basico = '00000010'"
    ).fetchone()[0]
    assert razao == "AÇÃO & GESTÃO LTDA"


def test_datas_yyyymmdd(base):
    con, _ = base
    inicio = con.execute(
        "SELECT data_inicio_atividade FROM p_estabelecimentos "
        "WHERE cnpj_basico = '00000001' AND cnpj_ordem = '0001'"
    ).fetchone()[0]
    assert inicio == date(1990, 1, 2)


def test_datas_zeradas_viram_null(base):
    con, _ = base
    # data_situacao_especial vem como '0' (e '00000000' no caso 00000003)
    nulos = con.execute(
        "SELECT count(*) FROM p_estabelecimentos WHERE data_situacao_especial IS NULL"
    ).fetchone()[0]
    assert nulos == 14


def test_delimitador_dentro_de_aspas(base):
    con, _ = base
    logradouro = con.execute(
        "SELECT logradouro FROM p_estabelecimentos WHERE cnpj_basico = '00000010'"
    ).fetchone()[0]
    assert logradouro == "AV BRASIL; KM 2"


def test_particionamento_por_uf(base):
    _, dir_parquet = base
    ufs = {p.name for p in (dir_parquet / "estabelecimentos").iterdir()}
    assert "uf=RS" in ufs and "uf=SP" in ufs


def test_competencia_carimbada(base):
    con, _ = base
    comps = con.execute("SELECT DISTINCT competencia FROM p_socios").fetchall()
    assert comps == [(COMPETENCIA_FIXTURE,)]


def test_cpf_mascarado_nao_expandido(base):
    con, _ = base
    cpfs = [r[0] for r in con.execute(
        "SELECT cpf_cnpj_socio FROM p_socios WHERE identificador_socio = '2'"
    ).fetchall()]
    assert all(c.startswith("***") for c in cpfs)


def test_idempotente_reconversao_nao_duplica(base, cfg):
    con, dir_parquet = base
    antes = con.execute("SELECT count(*) FROM p_socios").fetchone()[0]
    ingest.converter_parquet(con, cfg, COMPETENCIA_FIXTURE)
    ingest.registrar_parquet(con, dir_parquet)
    depois = con.execute("SELECT count(*) FROM p_socios").fetchone()[0]
    assert antes == depois


def test_casos_fase2_presentes(base):
    """Garante que cada regra de exclusão da Fase 2 tem um caso na fixture."""
    con, _ = base
    q = lambda sql: con.execute(sql).fetchone()[0]
    assert q("SELECT count(*) FROM p_estabelecimentos WHERE situacao_cadastral = '08'") == 1
    assert q("SELECT count(*) FROM p_simples WHERE opcao_mei = 'S'") == 1
    assert q("SELECT count(*) FROM p_socios WHERE faixa_etaria = '4'") == 1
    assert q("SELECT count(*) FROM p_empresas WHERE natureza_juridica LIKE '1%'") == 1
    assert q("SELECT count(*) FROM p_socios WHERE identificador_socio = '1'") == 1
    assert q("SELECT count(*) FROM p_socios WHERE data_entrada >= DATE '2024-01-01'") == 1
    assert q("SELECT count(*) FROM p_socios WHERE faixa_etaria = '0' AND identificador_socio = '2'") == 1
    assert q(
        "SELECT count(*) FROM p_socios WHERE nome_representante <> '' AND faixa_etaria = '8'"
    ) == 1
