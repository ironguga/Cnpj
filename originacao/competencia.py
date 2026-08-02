"""Detecção da competência (AAAA-MM) mais recente disponível no share da Receita.

A Receita publica a base com atraso e às vezes com a pasta do mês incompleta.
A estratégia: listar as pastas AAAA-MM do share (um único PROPFIND), da mais
recente para a mais antiga, e escolher a primeira que contiver TODOS os
arquivos esperados.
"""

from __future__ import annotations

import logging
import re

from . import layouts, receita

log = logging.getLogger(__name__)

_PADRAO_COMPETENCIA = re.compile(r"^\d{4}-\d{2}$")


def detectar(sessao, host: str, timeout: int = 60) -> str:
    """Retorna a competência mais recente cuja pasta está completa no share."""
    raiz = receita.listar(sessao, host, timeout=timeout)
    pastas = sorted(
        (nome for nome, tam in raiz.items() if tam == -1 and _PADRAO_COMPETENCIA.match(nome)),
        reverse=True,
    )
    if not pastas:
        raise RuntimeError(f"nenhuma pasta AAAA-MM encontrada no share em {host}")

    for comp in pastas:
        arquivos = receita.listar(sessao, host, comp, timeout=timeout)
        faltando = [z for z in layouts.TODOS_ZIPS if z not in arquivos]
        if faltando:
            log.warning(
                "competência %s existe mas está incompleta (faltam %d arquivos, ex.: %s); "
                "tentando a anterior", comp, len(faltando), faltando[:3],
            )
            continue
        log.info("competência detectada: %s", comp)
        return comp
    raise RuntimeError(f"nenhuma competência completa encontrada no share em {host}")
