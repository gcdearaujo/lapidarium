import re

import pytest
from apoio import BASE, paragrafo, texto_da_pagina

from lapidarium import paginacao


def test_total_ordem_e_pagina_em_branco(criar, converter):
    md = converter(criar(lambda c, n: n != 3 and paragrafo(c, f"Peça{n} catalogada. " + BASE), 5))
    assert [int(n) for n in paginacao.MARCA.findall(md)] == [1, 2, 3, 4, 5]
    assert "\n[p. 3 | em branco]\n" in md
    for n in (1, 2, 4, 5):
        assert f"Peça{n}" in texto_da_pagina(md, n)
    with pytest.raises(paginacao.ErroPaginacao):
        paginacao.conferir(md.replace("[p. 4]\n", ""), 5)
    with pytest.raises(paginacao.ErroPaginacao):
        paginacao.conferir(md, 6)


def test_palavra_partida_na_virada(criar, converter):
    def desenhar(c, n):
        c.drawString(70, 700, "O artesão guardou a esme-" if n == 1 else "ralda no cofre da oficina.")
    md = converter(criar(desenhar, 2))
    assert texto_da_pagina(md, 1).strip().endswith("a esmeralda")
    assert texto_da_pagina(md, 2).strip().endswith("no cofre da oficina.") and "ralda no" not in md


def test_numeracao_impressa(criar, converter):
    romanos = ["i", "ii", "iii", "iv"]

    def desenhar(c, n):
        paragrafo(c, BASE)
        c.drawCentredString(297, 40, romanos[n - 1] if n <= 4 else str(n - 4))
    md = converter(criar(desenhar, 9))
    assert re.findall(r"^\[p\. (\d+) \| impressa: (\w+)\]$", md, re.M) == \
        [(str(n), romanos[n - 1] if n <= 4 else str(n - 4)) for n in range(1, 10)]


def test_numeracao_incoerente_e_omitida(criar, converter):
    def desenhar(c, n):
        paragrafo(c, BASE)
        c.drawCentredString(297, 40, str([7, 3, 19, 2, 40, 11][n - 1]))
    assert "impressa:" not in converter(criar(desenhar, 6))
