"""Detecção de competência com share WebDAV simulado (sem rede)."""

import pytest

from originacao import layouts
from originacao.competencia import detectar
from originacao.receita import listar, url_webdav

HOST = "https://exemplo"


def _xml(pasta: str, itens: dict[str, int]) -> bytes:
    """Monta uma resposta PROPFIND Depth 1 no formato do Nextcloud."""
    base = f"/public.php/webdav/{pasta}".rstrip("/")
    partes = [
        '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:">',
        f"<d:response><d:href>{base}/</d:href><d:propstat><d:prop>"
        "<d:resourcetype><d:collection/></d:resourcetype>"
        "</d:prop></d:propstat></d:response>",
    ]
    for nome, tamanho in itens.items():
        if tamanho == -1:
            partes.append(
                f"<d:response><d:href>{base}/{nome}/</d:href><d:propstat><d:prop>"
                "<d:resourcetype><d:collection/></d:resourcetype>"
                "</d:prop></d:propstat></d:response>"
            )
        else:
            partes.append(
                f"<d:response><d:href>{base}/{nome}</d:href><d:propstat><d:prop>"
                f"<d:resourcetype/><d:getcontentlength>{tamanho}</d:getcontentlength>"
                "</d:prop></d:propstat></d:response>"
            )
    partes.append("</d:multistatus>")
    return "".join(partes).encode()


class SessaoFalsa:
    """request('PROPFIND') responde com o conteúdo cadastrado por pasta."""

    def __init__(self, pastas: dict[str, dict[str, int]]):
        self.pastas = pastas  # "" = raiz

    def request(self, metodo, url, headers=None, timeout=None):
        assert metodo == "PROPFIND"
        pasta = url.split("/public.php/webdav/", 1)[1].strip("/")

        class R:
            status_code = 200

            def __init__(self, content):
                self.content = content

            def raise_for_status(self):
                pass

        if pasta not in self.pastas:
            raise IOError(f"404: {pasta}")
        return R(_xml(pasta, self.pastas[pasta]))


def _completa() -> dict[str, int]:
    return {z: 1000 for z in layouts.TODOS_ZIPS}


def test_url_webdav():
    assert (
        url_webdav(HOST, "2026-07", "Empresas0.zip")
        == f"{HOST}/public.php/webdav/2026-07/Empresas0.zip"
    )


def test_listar_separa_pastas_e_arquivos():
    sessao = SessaoFalsa({"": {"2026-07": -1, "cnpj.tar.gz": 123}})
    itens = listar(sessao, HOST)
    assert itens == {"2026-07": -1, "cnpj.tar.gz": 123}


def test_usa_competencia_mais_recente_completa():
    sessao = SessaoFalsa({
        "": {"2026-06": -1, "2026-07": -1, "cnpj.tar.gz": 123},
        "2026-06": _completa(),
        "2026-07": _completa(),
    })
    assert detectar(sessao, HOST) == "2026-07"


def test_cai_para_anterior_quando_incompleta():
    incompleta = _completa()
    del incompleta["Socios9.zip"]
    sessao = SessaoFalsa({
        "": {"2026-06": -1, "2026-07": -1},
        "2026-06": _completa(),
        "2026-07": incompleta,
    })
    assert detectar(sessao, HOST) == "2026-06"


def test_erro_sem_pasta_de_competencia():
    with pytest.raises(RuntimeError):
        detectar(SessaoFalsa({"": {"cnpj.tar.gz": 123}}), HOST)
