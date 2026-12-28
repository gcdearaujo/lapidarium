import threading

from apoio import BASE, imagem, paragrafo, texto_da_pagina

from lapidarium.leitura import ocr


def test_cabecalho_e_rodape_suprimidos(criar, converter):
    def desenhar(c, n):
        c.drawString(70, 805, "Oficina de Lapidação Aurora")
        c.drawString(70, 40, "Caderno de estudos")
        c.drawRightString(525, 40, f"Página {n}")
        paragrafo(c, f"Relato{n} da oficina. " + BASE)
    arquivo = criar(desenhar, 6)
    md = converter(arquivo)
    assert "Lapidação Aurora" not in md and "Caderno de estudos" not in md and "Página 3" not in md
    assert "[p. 3 | impressa: 3]" in md
    for n in range(1, 7):
        assert f"Relato{n} da oficina." in texto_da_pagina(md, n) and "prepara o disco." in texto_da_pagina(md, n)
    assert converter(arquivo, suprimir_repetidos=False).count("Oficina de Lapidação Aurora") >= 6


def test_duas_colunas(criar, converter):
    def desenhar(c, n):
        c.drawCentredString(297, 760, "Notas sobre o corte das pedras, em duas colunas de texto corrido e contínuo")
        paragrafo(c, "Inicioesquerda " + BASE * 2 + "Fimesquerda.", x=60, largura=220)
        paragrafo(c, "Iniciodireita " + BASE * 2 + "Fimdireita.", x=315, largura=220, y=717)
    md = converter(criar(desenhar, 1))
    pos = [md.index(p) for p in ("Notas sobre", "Inicioesquerda", "Fimesquerda", "Iniciodireita", "Fimdireita")]
    assert pos == sorted(pos)
    assert BASE.strip() in md


def test_letra_desenhada_duas_vezes(criar, converter):
    def desenhar(c, n):
        for desvio in (0, 0.4):
            c.drawString(70 + desvio, 700, "Topázio imperial, passo a passo")
    assert "\nTopázio imperial, passo a passo\n" in converter(criar(desenhar, 1))


def test_itens_de_lista_separados(criar, converter):
    def desenhar(c, n):
        for i, l in enumerate(["• primeira lavagem", "• segunda lavagem", "a) polimento fino"]):
            c.drawString(90, 700 - 15 * i, l)
    assert "\n\n- primeira lavagem\n\n- segunda lavagem\n\na) polimento fino\n" in converter(criar(desenhar, 1))


def test_ocr_e_pagina_mista(criar, converter):
    def desenhar(c, n):
        if n == 1:
            c.drawImage(imagem(["A coleção reúne vinte pedras raras", "guardadas no armário da oficina",
                                "e descritas no inventário antigo"]), 0, 0, 595, 842)
        else:
            paragrafo(c, "Granada vermelha no texto nativo. " + BASE)
            c.drawImage(imagem(["Turmalina azul dentro da imagem", "com legenda escrita à mão livre"], 1400, 500),
                        70, 300, 450, 160)
            c.drawString(90, 320, "Carimbo sobreposto")
    md = converter(criar(desenhar, 2))
    p1, p2 = texto_da_pagina(md, 1), texto_da_pagina(md, 2)
    assert "vinte pedras raras" in p1 and "inventário antigo" in p1
    assert "Turmalina azul" in p2
    for trecho in ("Granada vermelha", "prepara o disco", "Carimbo sobreposto", "Turmalina"):
        assert p2.count(trecho) == 1
    assert "paginas_com_ocr: 2 (1-2)" in md


def test_palavra_com_confianca_zero_e_conservada(monkeypatch):
    topo = "level page_num block_num par_num line_num word_num left top width height conf text".split()
    linhas = [["5", *"1 1 1 1 1 10 10 50 12".split(), conf, t] for conf, t in (("0.0", "AB144x"), ("95.0", "rubi"), ("0.0", "~"))]
    monkeypatch.setattr(ocr, "_tesseract", lambda *a: "\n".join("\t".join(l) for l in [topo, *linhas]))
    assert [p[0] for p in ocr._palavras(None, "por", 300, threading.Event())[0]] == ["AB144x", "rubi"]


def test_titulos_em_maiusculas_e_por_fonte(criar, converter):
    def desenhar(c, n):
        if n == 1:
            y = paragrafo(c, BASE)
            c.drawString(70, y - 10, "VISÃO GERAL")
            y = paragrafo(c, BASE * 6, y=y - 30)
            c.setFont("Times-Roman", 11)
            c.drawString(70, y - 10, "Cadastro das pedras")
            c.setFont("Helvetica", 11)
            y = paragrafo(c, BASE, y=y - 30)
            for i, l in enumerate(["ANA TOPÁZIO", "BRUNO RUBI", "CARLA SAFIRA"]):
                c.drawCentredString(297, y - 40 - 15 * i, l)
        else:
            c.drawImage(imagem(["A coleção reúne vinte pedras raras guardadas na oficina.", "", "CADASTRO DE PEÇAS", "",
                                "O armário fica fechado durante a noite inteira, e o", "mestre guarda a chave no caderno."],
                               letra=40), 0, 0, 595, 842)
    md = converter(criar(desenhar, 2))
    sumario = md[md.index("## Sumário"):md.index("## Texto")]
    for titulo in ("VISÃO GERAL (p. 1", "Cadastro das pedras (p. 1", "CADASTRO DE PEÇAS (p. 2"):
        assert titulo in sumario
    assert "TOPÁZIO" not in sumario and "SAFIRA" not in sumario and sumario.count("\n- ") == 3
