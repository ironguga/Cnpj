"""CLI do originador: detect | ingest | smoke | resumo."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import competencia as comp_mod
from . import download, extract, fixtures, ingest, receita
from .config import Config, carregar

log = logging.getLogger("originacao")


def _resolver_competencia(cfg: Config, arg: str | None) -> str:
    escolha = arg or cfg.competencia
    if escolha != "auto":
        return escolha
    sessao = receita.criar_sessao(cfg.receita.share_token)
    return comp_mod.detectar(sessao, cfg.receita.host)


def cmd_detect(cfg: Config, args) -> int:
    print(_resolver_competencia(cfg, args.competencia))
    return 0


def cmd_ingest(cfg: Config, args) -> int:
    competencia = _resolver_competencia(cfg, args.competencia)
    log.info("ingestão da competência %s", competencia)
    if not args.pular_download:
        download.baixar_todos(cfg, competencia)
    extract.extrair_todos(cfg, competencia)
    con = ingest.conectar(cfg)
    ingest.criar_views(con, cfg.dir_csv(competencia), cfg)
    dir_parquet = ingest.converter_parquet(con, cfg, competencia)
    print(ingest.resumo(con, dir_parquet))
    return 0


def cmd_smoke(cfg: Config, args) -> int:
    """Pipeline completo sobre fixtures sintéticas — sem baixar nada."""
    competencia = fixtures.COMPETENCIA_FIXTURE
    raiz = Path(args.dir) if args.dir else cfg.dados / "smoke"
    cfg.dados = raiz
    log.info("smoke test em %s", raiz)
    fixtures.gerar(cfg.dir_csv(competencia))
    con = ingest.conectar(cfg)
    ingest.criar_views(con, cfg.dir_csv(competencia), cfg)
    dir_parquet = ingest.converter_parquet(con, cfg, competencia)
    print(ingest.resumo(con, dir_parquet))
    print("\nsmoke test OK")
    return 0


def cmd_resumo(cfg: Config, args) -> int:
    competencia = args.competencia
    if not competencia:
        pastas = sorted(p.name for p in cfg.dados.glob("[0-9]*-[0-9]*") if p.is_dir())
        if not pastas:
            print(f"nenhuma competência ingerida em {cfg.dados}", file=sys.stderr)
            return 1
        competencia = pastas[-1]
    con = ingest.conectar(cfg)
    print(ingest.resumo(con, cfg.dir_parquet(competencia)))
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )
    parser = argparse.ArgumentParser(
        prog="originacao",
        description="Originador de alvos de aquisição — base CNPJ da Receita Federal",
    )
    parser.add_argument("--config", default="config.yaml", help="caminho do config.yaml")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("detect", help="detecta a competência mais recente disponível")
    p.add_argument("--competencia", help="força AAAA-MM em vez de detectar")
    p.set_defaults(func=cmd_detect)

    p = sub.add_parser("ingest", help="download + extração + conversão para Parquet")
    p.add_argument("--competencia", help="força AAAA-MM em vez de detectar")
    p.add_argument("--pular-download", action="store_true",
                   help="usa os zips já baixados em data/<comp>/zips")
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser("smoke", help="pipeline completo com fixtures sintéticas (sem download)")
    p.add_argument("--dir", help="diretório de trabalho (padrão: <dados>/smoke)")
    p.set_defaults(func=cmd_smoke)

    p = sub.add_parser("resumo", help="resumo de uma competência já convertida")
    p.add_argument("--competencia", help="AAAA-MM (padrão: a mais recente ingerida)")
    p.set_defaults(func=cmd_resumo)

    args = parser.parse_args(argv)
    cfg = carregar(args.config)
    return args.func(cfg, args)


if __name__ == "__main__":
    sys.exit(main())
