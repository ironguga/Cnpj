"""Carrega e valida o config.yaml único do projeto."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

log = logging.getLogger(__name__)


@dataclass
class Receita:
    host: str = "https://arquivos.receitafederal.gov.br"
    share_token: str = "YggdBLfdninEJX9"


@dataclass
class Download:
    paralelismo: int = 3
    tentativas: int = 8
    timeout_s: int = 120
    verificar_zip: bool = True


@dataclass
class DuckDb:
    memory_limit: str = "4GB"
    threads: int = 4


@dataclass
class Ingestao:
    ignorar_linhas_invalidas: bool = True
    remover_zip_apos_extracao: bool = False
    remover_csv_apos_parquet: bool = False


@dataclass
class Config:
    competencia: str = "auto"
    receita: Receita = field(default_factory=Receita)
    dados: Path = Path("./data")
    download: Download = field(default_factory=Download)
    duckdb: DuckDb = field(default_factory=DuckDb)
    ingestao: Ingestao = field(default_factory=Ingestao)
    filtros: dict[str, Any] = field(default_factory=dict)
    filtros_duros: dict[str, Any] = field(default_factory=dict)
    perfis_cnae: dict[str, list[str]] = field(default_factory=dict)
    score: dict[str, Any] = field(default_factory=dict)
    saida: dict[str, Any] = field(default_factory=dict)

    def dir_competencia(self, competencia: str) -> Path:
        return self.dados / competencia

    def dir_zips(self, competencia: str) -> Path:
        return self.dir_competencia(competencia) / "zips"

    def dir_csv(self, competencia: str) -> Path:
        return self.dir_competencia(competencia) / "csv"

    def dir_parquet(self, competencia: str) -> Path:
        return self.dir_competencia(competencia) / "parquet"

    def dir_tmp(self) -> Path:
        return self.dados / "tmp"


def _preencher(cls, dados: dict[str, Any]):
    campos = {f for f in cls.__dataclass_fields__}
    extras = set(dados) - campos
    if extras:
        raise ValueError(f"Chaves desconhecidas em {cls.__name__.lower()}: {sorted(extras)}")
    return cls(**dados)


def carregar(caminho: str | Path = "config.yaml") -> Config:
    caminho = Path(caminho)
    bruto: dict[str, Any] = {}
    if caminho.exists():
        bruto = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
    else:
        log.warning("config %s não encontrado; usando padrões", caminho)

    paths = bruto.get("paths", {})
    cfg = Config(
        competencia=str(bruto.get("competencia", "auto")),
        receita=_preencher(Receita, bruto.get("receita", {})),
        dados=Path(paths.get("dados", "./data")),
        download=_preencher(Download, bruto.get("download", {})),
        duckdb=_preencher(DuckDb, bruto.get("duckdb", {})),
        ingestao=_preencher(Ingestao, bruto.get("ingestao", {})),
        filtros=bruto.get("filtros", {}),
        filtros_duros=bruto.get("filtros_duros", {}),
        perfis_cnae=bruto.get("perfis_cnae", {}),
        score=bruto.get("score", {}),
        saida=bruto.get("saida", {}),
    )

    perfil = cfg.filtros.get("perfil_cnae")
    if perfil and cfg.perfis_cnae and perfil not in cfg.perfis_cnae:
        raise ValueError(
            f"perfil_cnae '{perfil}' não existe em perfis_cnae "
            f"(disponíveis: {sorted(cfg.perfis_cnae)})"
        )
    if cfg.competencia != "auto" and len(cfg.competencia.split("-")) != 2:
        raise ValueError(f"competencia deve ser 'auto' ou 'AAAA-MM', veio '{cfg.competencia}'")
    return cfg
