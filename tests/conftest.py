from __future__ import annotations

from pathlib import Path

import pytest

from originacao import fixtures, ingest
from originacao.config import Config
from originacao.fixtures import COMPETENCIA_FIXTURE


@pytest.fixture(scope="session")
def cfg(tmp_path_factory) -> Config:
    cfg = Config()
    cfg.dados = tmp_path_factory.mktemp("dados")
    return cfg


@pytest.fixture(scope="session")
def dir_csv(cfg) -> Path:
    return fixtures.gerar(cfg.dir_csv(COMPETENCIA_FIXTURE))


@pytest.fixture(scope="session")
def base(cfg, dir_csv):
    """Pipeline de fixtures convertido para Parquet; retorna (con, dir_parquet)."""
    con = ingest.conectar(cfg)
    ingest.criar_views(con, dir_csv, cfg)
    dir_parquet = ingest.converter_parquet(con, cfg, COMPETENCIA_FIXTURE)
    ingest.registrar_parquet(con, dir_parquet)
    return con, dir_parquet
