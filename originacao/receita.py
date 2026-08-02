"""Acesso ao repositório de dados abertos do CNPJ (Nextcloud/SERPRO da Receita).

A Receita publica a base num share público de Nextcloud. O acesso é via
WebDAV: {host}/public.php/webdav/{AAAA-MM}/{arquivo}, com HTTP Basic auth
usando o token do share como usuário e senha vazia.
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET

import requests

log = logging.getLogger(__name__)

_NS = {"d": "DAV:"}


def criar_sessao(share_token: str) -> requests.Session:
    s = requests.Session()
    s.auth = (share_token, "")
    s.headers["User-Agent"] = "originacao-cnpj/0.1 (dados abertos)"
    return s


def url_webdav(host: str, *partes: str) -> str:
    caminho = "/".join(p.strip("/") for p in partes if p)
    return f"{host.rstrip('/')}/public.php/webdav/{caminho}"


def listar(sessao: requests.Session, host: str, pasta: str = "",
           timeout: int = 60) -> dict[str, int]:
    """Lista uma pasta do share via PROPFIND (Depth 1).

    Retorna {nome: tamanho_em_bytes}; subpastas vêm com tamanho -1 e nome
    sem a barra final.
    """
    url = url_webdav(host, pasta) + "/"
    r = sessao.request("PROPFIND", url, headers={"Depth": "1"}, timeout=timeout)
    r.raise_for_status()
    raiz = ET.fromstring(r.content)
    resultado: dict[str, int] = {}
    for resp in raiz.findall("d:response", _NS):
        href = resp.findtext("d:href", "", _NS)
        nome = href.rstrip("/").rsplit("/", 1)[-1]
        if not nome or nome == "webdav" or href.rstrip("/").endswith("/webdav"):
            continue  # a própria pasta consultada
        eh_pasta = resp.find(".//d:resourcetype/d:collection", _NS) is not None
        if eh_pasta:
            resultado[nome] = -1
        else:
            tamanho = resp.findtext(".//d:getcontentlength", "0", _NS)
            resultado[nome] = int(tamanho or 0)
    return resultado
