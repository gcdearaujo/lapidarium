from urllib.parse import unquote

from lapidarium.app import Soltos


def test_arquivo_solto_com_codigo_no_nome():
    original = ("ficha%20da pedra #1.pdf", r"C:\Pasta%20nova\ficha%20da pedra #1.pdf")
    soltos = Soltos()
    soltos += [original]
    assert tuple(map(unquote, soltos[0])) == original
