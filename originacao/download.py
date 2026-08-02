"""Download dos zips da Receita com retomada (Range), paralelismo e verificação.

A conexão do servidor da Receita cai com frequência; cada arquivo tem retry
com backoff exponencial e retomada do ponto onde parou via header Range.
"""

from __future__ import annotations

import logging
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from tqdm import tqdm

from . import layouts, receita
from .config import Config
from .util import carregar_manifest, fmt_bytes, salvar_manifest

log = logging.getLogger(__name__)

CHUNK = 1024 * 1024


def tamanho_remoto(sessao: requests.Session, url: str, timeout: int) -> int:
    r = sessao.head(url, timeout=timeout, allow_redirects=True)
    r.raise_for_status()
    return int(r.headers.get("Content-Length", 0))


def _baixar_uma_vez(sessao: requests.Session, url: str, destino: Path,
                    timeout: int, barra: tqdm | None) -> None:
    total = tamanho_remoto(sessao, url, timeout)
    if destino.exists() and total > 0 and destino.stat().st_size == total:
        return
    parcial = destino.with_suffix(destino.suffix + ".part")
    pos = parcial.stat().st_size if parcial.exists() else 0
    if total > 0 and pos > total:
        parcial.unlink()
        pos = 0
    headers = {"Range": f"bytes={pos}-"} if pos > 0 else {}
    with sessao.get(url, stream=True, timeout=timeout, headers=headers) as r:
        if r.status_code == 416 and total > 0 and pos == total:
            parcial.replace(destino)
            return
        r.raise_for_status()
        modo = "ab" if r.status_code == 206 else "wb"
        if modo == "wb" and pos > 0 and barra is not None:
            barra.update(-pos)  # servidor ignorou o Range; recomeça do zero
        with open(parcial, modo) as f:
            for chunk in r.iter_content(CHUNK):
                f.write(chunk)
                if barra is not None:
                    barra.update(len(chunk))
    if total > 0 and parcial.stat().st_size != total:
        raise IOError(
            f"{destino.name}: tamanho final {parcial.stat().st_size} != esperado {total}"
        )
    parcial.replace(destino)


def baixar_arquivo(sessao: requests.Session, url: str, destino: Path,
                   cfg: Config, barra: tqdm | None = None) -> None:
    ultimo_erro: Exception | None = None
    for tentativa in range(cfg.download.tentativas):
        try:
            _baixar_uma_vez(sessao, url, destino, cfg.download.timeout_s, barra)
            return
        except Exception as exc:
            ultimo_erro = exc
            espera = min(2 ** tentativa, 60)
            log.warning(
                "%s: tentativa %d/%d falhou (%s); aguardando %ds",
                destino.name, tentativa + 1, cfg.download.tentativas, exc, espera,
            )
            time.sleep(espera)
    raise RuntimeError(f"download de {url} falhou após {cfg.download.tentativas} tentativas") from ultimo_erro


def verificar_zip(caminho: Path) -> None:
    """Testa o CRC do zip inteiro; levanta exceção se corrompido."""
    with zipfile.ZipFile(caminho) as z:
        ruim = z.testzip()
        if ruim is not None:
            raise IOError(f"{caminho.name}: membro corrompido ({ruim})")


def baixar_todos(cfg: Config, competencia: str) -> Path:
    """Baixa todos os zips da competência para data/<comp>/zips. Idempotente."""
    dir_comp = cfg.dir_competencia(competencia)
    dir_zips = cfg.dir_zips(competencia)
    dir_zips.mkdir(parents=True, exist_ok=True)
    manifest = carregar_manifest(dir_comp)
    manifest["competencia"] = competencia
    sessao = receita.criar_sessao(cfg.receita.share_token)

    pendentes: list[str] = []
    for nome in layouts.TODOS_ZIPS:
        info = manifest["download"].get(nome, {})
        destino = dir_zips / nome
        if info.get("ok") and destino.exists() and destino.stat().st_size == info.get("tamanho"):
            continue
        pendentes.append(nome)

    if not pendentes:
        log.info("download: todos os %d arquivos já estão completos", len(layouts.TODOS_ZIPS))
        return dir_zips

    log.info("download: %d/%d arquivos pendentes", len(pendentes), len(layouts.TODOS_ZIPS))
    try:
        # um único PROPFIND traz o tamanho de todos os arquivos da pasta
        remotos = receita.listar(sessao, cfg.receita.host, competencia,
                                 timeout=cfg.download.timeout_s)
    except Exception as exc:
        log.warning("não consegui listar tamanhos remotos (%s); barra sem total", exc)
        remotos = {}
    tamanhos = {nome: max(remotos.get(nome, 0), 0) for nome in pendentes}
    total = sum(tamanhos.values())
    log.info("download: %s a baixar", fmt_bytes(total))

    barra = tqdm(total=total, unit="B", unit_scale=True, desc="download", mininterval=1.0)

    def _um(nome: str) -> str:
        url = receita.url_webdav(cfg.receita.host, competencia, nome)
        destino = dir_zips / nome
        sess = receita.criar_sessao(cfg.receita.share_token)  # sessão por thread
        baixar_arquivo(sess, url, destino, cfg, barra)
        if cfg.download.verificar_zip:
            verificar_zip(destino)
        return nome

    erros: list[str] = []
    with ThreadPoolExecutor(max_workers=cfg.download.paralelismo) as pool:
        futuros = {pool.submit(_um, nome): nome for nome in pendentes}
        for fut in as_completed(futuros):
            nome = futuros[fut]
            try:
                fut.result()
                destino = dir_zips / nome
                manifest["download"][nome] = {"ok": True, "tamanho": destino.stat().st_size}
                salvar_manifest(dir_comp, manifest)
                log.info("download ok: %s (%s)", nome, fmt_bytes(destino.stat().st_size))
            except Exception as exc:
                erros.append(nome)
                log.error("download falhou: %s (%s)", nome, exc)
    barra.close()

    if erros:
        raise RuntimeError(f"download incompleto; falharam: {erros}. Rode de novo para retomar.")
    return dir_zips
