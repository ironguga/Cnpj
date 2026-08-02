"""Valida que as fixtures respeitam os layouts posicionais oficiais."""

import csv

from originacao import layouts


def _linhas(caminho):
    with open(caminho, encoding="latin-1", newline="") as f:
        return list(csv.reader(f, delimiter=";"))


def test_colunas_por_tabela(dir_csv):
    esperado = {t: len(c) for t, c in layouts.COLUNAS.items()}
    for arquivo in sorted(dir_csv.glob("*.csv")):
        tabela = "".join(ch for ch in arquivo.stem if not ch.isdigit())
        for i, linha in enumerate(_linhas(arquivo)):
            assert len(linha) == esperado[tabela], (
                f"{arquivo.name} linha {i}: {len(linha)} colunas, esperado {esperado[tabela]}"
            )


def test_encoding_latin1(dir_csv):
    bruto = (dir_csv / "empresas1.csv").read_bytes()
    assert "AÇÃO & GESTÃO LTDA".encode("latin-1") in bruto


def test_socios_tem_duplicata_proposital(dir_csv):
    linhas = _linhas(dir_csv / "socios0.csv") + _linhas(dir_csv / "socios1.csv")
    assert len(linhas) == 17
    unicas = {tuple(l) for l in linhas}
    assert len(unicas) == 16  # exatamente uma duplicata
