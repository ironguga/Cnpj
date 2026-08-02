"""Utilitários: manifest de idempotência e formatação."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def carregar_manifest(dir_competencia: Path) -> dict[str, Any]:
    caminho = dir_competencia / "manifest.json"
    if caminho.exists():
        return json.loads(caminho.read_text(encoding="utf-8"))
    return {"download": {}, "extracao": {}, "parquet": {}}


def salvar_manifest(dir_competencia: Path, manifest: dict[str, Any]) -> None:
    dir_competencia.mkdir(parents=True, exist_ok=True)
    caminho = dir_competencia / "manifest.json"
    tmp = caminho.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(caminho)


def fmt_bytes(n: float) -> str:
    for unidade in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024:
            return f"{n:.1f} {unidade}"
        n /= 1024
    return f"{n:.1f} PB"
