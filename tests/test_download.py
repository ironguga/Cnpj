"""Retomada de download (Range) e skip de arquivo completo, sem rede real."""

from originacao.config import Config
from originacao.download import baixar_arquivo

CONTEUDO = b"0123456789" * 1000  # 10 KB


class RespostaFalsa:
    def __init__(self, status, corpo=b"", total=None):
        self.status_code = status
        self.headers = {"Content-Length": str(total if total is not None else len(corpo))}
        self._corpo = corpo

    def raise_for_status(self):
        if self.status_code >= 400 and self.status_code != 416:
            raise IOError(f"HTTP {self.status_code}")

    def iter_content(self, chunk):
        for i in range(0, len(self._corpo), chunk):
            yield self._corpo[i:i + chunk]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class SessaoFalsa:
    """Serve CONTEUDO com suporte a Range; registra os Ranges pedidos."""

    def __init__(self):
        self.ranges = []

    def head(self, url, timeout=None, allow_redirects=True):
        return RespostaFalsa(200, total=len(CONTEUDO))

    def get(self, url, stream=True, timeout=None, headers=None):
        headers = headers or {}
        if "Range" in headers:
            inicio = int(headers["Range"].removeprefix("bytes=").removesuffix("-"))
            self.ranges.append(inicio)
            if inicio >= len(CONTEUDO):
                return RespostaFalsa(416, total=len(CONTEUDO))
            return RespostaFalsa(206, CONTEUDO[inicio:], total=len(CONTEUDO))
        return RespostaFalsa(200, CONTEUDO, total=len(CONTEUDO))


def test_download_simples(tmp_path):
    destino = tmp_path / "arquivo.zip"
    baixar_arquivo(SessaoFalsa(), "http://x/arquivo.zip", destino, Config())
    assert destino.read_bytes() == CONTEUDO


def test_retomada_do_ponto_onde_parou(tmp_path):
    destino = tmp_path / "arquivo.zip"
    parcial = tmp_path / "arquivo.zip.part"
    parcial.write_bytes(CONTEUDO[:4000])  # download interrompido
    sessao = SessaoFalsa()
    baixar_arquivo(sessao, "http://x/arquivo.zip", destino, Config())
    assert sessao.ranges == [4000]  # pediu exatamente o restante
    assert destino.read_bytes() == CONTEUDO
    assert not parcial.exists()


def test_arquivo_completo_nao_rebaixa(tmp_path):
    destino = tmp_path / "arquivo.zip"
    destino.write_bytes(CONTEUDO)
    sessao = SessaoFalsa()
    baixar_arquivo(sessao, "http://x/arquivo.zip", destino, Config())
    assert sessao.ranges == []  # nenhum GET foi necessário
    assert destino.read_bytes() == CONTEUDO
