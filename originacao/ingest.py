"""Ingestão com DuckDB: views sobre os CSVs e conversão tipada para Parquet.

Os CSVs são lidos direto do disco via read_csv (sem carga em banco relacional).
A conversão para Parquet particiona estabelecimentos por UF; as consultas
seguintes rodam ordens de grandeza mais rápido que sobre o CSV.
"""

from __future__ import annotations

import logging
from pathlib import Path

import duckdb

from . import layouts
from .config import Config
from .util import carregar_manifest, salvar_manifest

log = logging.getLogger(__name__)


def _sql_data(col: str) -> str:
    """Converte data YYYYMMDD em DATE, tratando '0', '00000000' e vazio como NULL."""
    return (
        f"CAST(try_strptime(nullif(nullif(nullif(trim({col}), ''), '0'), '00000000'), "
        f"'%Y%m%d') AS DATE) AS {col}"
    )


# Transformações de tipo por coluna; colunas ausentes passam como VARCHAR.
_TRANSFORMS: dict[str, dict[str, str]] = {
    "empresas": {
        "capital_social": (
            "TRY_CAST(REPLACE(capital_social, ',', '.') AS DOUBLE) AS capital_social"
        ),
    },
    "estabelecimentos": {
        "data_situacao_cadastral": _sql_data("data_situacao_cadastral"),
        "data_inicio_atividade": _sql_data("data_inicio_atividade"),
        "data_situacao_especial": _sql_data("data_situacao_especial"),
        # partição não aceita valor nulo/vazio
        "uf": "coalesce(nullif(trim(uf), ''), 'NA') AS uf",
    },
    "socios": {
        "data_entrada": _sql_data("data_entrada"),
    },
    "simples": {
        "data_opcao_simples": _sql_data("data_opcao_simples"),
        "data_exclusao_simples": _sql_data("data_exclusao_simples"),
        "data_opcao_mei": _sql_data("data_opcao_mei"),
        "data_exclusao_mei": _sql_data("data_exclusao_mei"),
    },
}

# Tabelas com registros duplicados na base bruta da Receita
_DEDUP = {"socios"}


def conectar(cfg: Config) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    cfg.dir_tmp().mkdir(parents=True, exist_ok=True)
    con.execute(f"SET memory_limit = '{cfg.duckdb.memory_limit}'")
    con.execute(f"SET threads = {cfg.duckdb.threads}")
    con.execute(f"SET temp_directory = '{cfg.dir_tmp().as_posix()}'")
    con.execute("SET preserve_insertion_order = false")
    return con


def criar_views(con: duckdb.DuckDBPyConnection, dir_csv: Path, cfg: Config) -> None:
    """Cria uma view v_<tabela> por tabela lógica, sobre os CSVs no layout oficial."""
    ignorar = "true" if cfg.ingestao.ignorar_linhas_invalidas else "false"
    for tabela, colunas in layouts.COLUNAS.items():
        arquivos = sorted(dir_csv.glob(f"{tabela}*.csv"))
        if not arquivos:
            raise FileNotFoundError(f"nenhum CSV de '{tabela}' em {dir_csv}")
        lista = "[" + ", ".join(f"'{p.as_posix()}'" for p in arquivos) + "]"
        cols = "{" + ", ".join(f"'{c}': 'VARCHAR'" for c in colunas) + "}"
        con.execute(
            f"""
            CREATE OR REPLACE VIEW v_{tabela} AS
            SELECT * FROM read_csv(
                {lista},
                delim = ';',
                quote = '"',
                escape = '"',
                header = false,
                encoding = 'latin-1',
                columns = {cols},
                null_padding = true,
                ignore_errors = {ignorar}
            )
            """
        )


def _select_tipado(tabela: str, competencia: str) -> str:
    transforms = _TRANSFORMS.get(tabela, {})
    exprs = [transforms.get(col, col) for col in layouts.COLUNAS[tabela]]
    exprs.append(f"'{competencia}' AS competencia")
    distinct = "DISTINCT " if tabela in _DEDUP else ""
    return f"SELECT {distinct}" + ",\n       ".join(exprs) + f"\nFROM v_{tabela}"


def converter_parquet(con: duckdb.DuckDBPyConnection, cfg: Config,
                      competencia: str) -> Path:
    """Converte cada tabela para Parquet tipado. Sobrescreve — idempotente."""
    dir_comp = cfg.dir_competencia(competencia)
    dir_parquet = cfg.dir_parquet(competencia)
    dir_parquet.mkdir(parents=True, exist_ok=True)
    manifest = carregar_manifest(dir_comp)

    for tabela in layouts.COLUNAS:
        select = _select_tipado(tabela, competencia)
        if tabela == "estabelecimentos":
            destino = dir_parquet / "estabelecimentos"
            log.info("parquet: %s (particionado por uf)...", tabela)
            con.execute(
                f"COPY ({select}) TO '{destino.as_posix()}' "
                f"(FORMAT PARQUET, PARTITION_BY (uf), OVERWRITE)"
            )
            linhas = con.execute(
                f"SELECT count(*) FROM read_parquet('{destino.as_posix()}/**/*.parquet')"
            ).fetchone()[0]
        else:
            destino = dir_parquet / f"{tabela}.parquet"
            log.info("parquet: %s...", tabela)
            con.execute(f"COPY ({select}) TO '{destino.as_posix()}' (FORMAT PARQUET)")
            linhas = con.execute(
                f"SELECT count(*) FROM read_parquet('{destino.as_posix()}')"
            ).fetchone()[0]
        manifest["parquet"][tabela] = {"ok": True, "linhas": linhas}
        salvar_manifest(dir_comp, manifest)
        log.info("parquet ok: %s (%s linhas)", tabela, f"{linhas:,}".replace(",", "."))

    if cfg.ingestao.remover_csv_apos_parquet:
        for csv in cfg.dir_csv(competencia).glob("*.csv"):
            csv.unlink()
        log.info("CSVs removidos após conversão (remover_csv_apos_parquet: true)")
    return dir_parquet


def registrar_parquet(con: duckdb.DuckDBPyConnection, dir_parquet: Path) -> None:
    """Cria views p_<tabela> sobre os Parquet gerados, para consulta."""
    for tabela in layouts.COLUNAS:
        if tabela == "estabelecimentos":
            fonte = f"read_parquet('{(dir_parquet / tabela).as_posix()}/**/*.parquet', hive_partitioning = true)"
        else:
            fonte = f"read_parquet('{(dir_parquet / f'{tabela}.parquet').as_posix()}')"
        con.execute(f"CREATE OR REPLACE VIEW p_{tabela} AS SELECT * FROM {fonte}")


def resumo(con: duckdb.DuckDBPyConnection, dir_parquet: Path) -> str:
    """Resumo em texto da base convertida (contagens e recortes principais)."""
    registrar_parquet(con, dir_parquet)
    linhas = ["", "=== Resumo da base convertida ==="]
    for tabela in layouts.COLUNAS:
        n = con.execute(f"SELECT count(*) FROM p_{tabela}").fetchone()[0]
        linhas.append(f"  {tabela:<18} {n:>14,}".replace(",", "."))

    linhas.append("")
    linhas.append("  Estabelecimentos ativos (situação 02) por UF — top 10:")
    for uf, n in con.execute(
        """
        SELECT uf, count(*) AS n FROM p_estabelecimentos
        WHERE situacao_cadastral = '02'
        GROUP BY uf ORDER BY n DESC LIMIT 10
        """
    ).fetchall():
        linhas.append(f"    {uf:<4} {n:>12,}".replace(",", "."))

    linhas.append("")
    linhas.append("  Sócios PF por faixa etária:")
    for faixa, n in con.execute(
        """
        SELECT faixa_etaria, count(*) AS n FROM p_socios
        WHERE identificador_socio = '2'
        GROUP BY faixa_etaria ORDER BY faixa_etaria
        """
    ).fetchall():
        linhas.append(f"    faixa {faixa}: {n:,}".replace(",", "."))

    comp = con.execute("SELECT DISTINCT competencia FROM p_empresas").fetchall()
    linhas.append("")
    linhas.append(f"  Competência: {', '.join(c[0] for c in comp)}")
    return "\n".join(linhas)
