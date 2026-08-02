"""Extração dos zips em streaming, sem carregar o CSV inteiro na memória."""

from __future__ import annotations

import logging
import shutil
import zipfile
from pathlib import Path

from . import layouts
from .config import Config
from .util import carregar_manifest, fmt_bytes, salvar_manifest

log = logging.getLogger(__name__)


def extrair_zip(caminho_zip: Path, destino_csv: Path) -> None:
    """Extrai o único membro do zip da Receita para destino_csv, em streaming."""
    with zipfile.ZipFile(caminho_zip) as z:
        membros = [m for m in z.infolist() if not m.is_dir()]
        if len(membros) != 1:
            raise ValueError(f"{caminho_zip.name}: esperado 1 membro, achei {len(membros)}")
        tmp = destino_csv.with_suffix(destino_csv.suffix + ".tmp")
        with z.open(membros[0]) as origem, open(tmp, "wb") as saida:
            shutil.copyfileobj(origem, saida, 4 * 1024 * 1024)
        tmp.replace(destino_csv)


def extrair_todos(cfg: Config, competencia: str) -> Path:
    """Extrai todos os zips baixados para data/<comp>/csv. Idempotente."""
    dir_comp = cfg.dir_competencia(competencia)
    dir_zips = cfg.dir_zips(competencia)
    dir_csv = cfg.dir_csv(competencia)
    dir_csv.mkdir(parents=True, exist_ok=True)
    manifest = carregar_manifest(dir_comp)

    total = len(layouts.TODOS_ZIPS)
    for i, nome_zip in enumerate(layouts.TODOS_ZIPS, start=1):
        nome_csv = layouts.nome_csv(nome_zip)
        destino = dir_csv / nome_csv
        info = manifest["extracao"].get(nome_csv, {})
        if info.get("ok") and destino.exists() and destino.stat().st_size == info.get("tamanho"):
            continue
        origem = dir_zips / nome_zip
        if not origem.exists():
            raise FileNotFoundError(f"{origem} não existe; rode o download antes")
        log.info("extraindo %d/%d: %s", i, total, nome_zip)
        extrair_zip(origem, destino)
        manifest["extracao"][nome_csv] = {"ok": True, "tamanho": destino.stat().st_size}
        salvar_manifest(dir_comp, manifest)
        log.info("extraído: %s (%s)", nome_csv, fmt_bytes(destino.stat().st_size))
        if cfg.ingestao.remover_zip_apos_extracao:
            origem.unlink()
    return dir_csv
