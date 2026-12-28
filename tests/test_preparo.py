"""Página torta, texto sob carimbo e símbolos que os dados de português do OCR não têm."""
import re
from collections import Counter

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader

from apoio import texto_da_pagina
from lapidarium.leitura import ocr, preparo

LINHAS = ["O art. 5º, § 1º, trata da entrega das pedras no prazo de dez dias úteis,", "contados da assinatura do recibo pelo encarregado da oficina de lapidação.",
          "§ 2º A 1ª via do recibo fica guardada no armário maior, junto das fichas", "de entrada, e a 2ª via acompanha a pedra até a última etapa do trabalho.",
          "Nos termos dos §§ 1º e 2º, a perda da ficha obriga a uma nova conferência", "de todas as medidas, feita pelo mestre na presença de duas testemunhas."] * 3


def _folha():
    img = Image.new("L", (2480, 3508), 250)
    d, fonte = ImageDraw.Draw(img), ImageFont.truetype("arial.ttf", 46)
    for i, l in enumerate(LINHAS):
        d.text((330, 400 + i * 90), l, font=fonte, fill=20)
    return img


def test_pagina_torta_sai_em_ordem_e_com_paragrafo(criar, converter):
    torta = _folha().rotate(2.2, Image.BICUBIC, fillcolor=250)
    p = texto_da_pagina(converter(criar(lambda c, n: c.drawImage(ImageReader(torta), 0, 0, 595, 842), 1), indice=False), 1)
    corrido = " ".join(p.split())
    for trecho in ("art. 5º, § 1º, trata da entrega das pedras no prazo de dez dias úteis,", "§ 2º A 1ª via do recibo fica guardada",
                   "e a 2ª via acompanha a pedra", "Nos termos dos §§ 1º e 2º, a perda da ficha obriga"):
        assert corrido.count(trecho) == 3, trecho


def test_texto_sob_carimbo_nao_se_perde(criar, converter):
    img = _folha()
    marca = Image.new("L", img.size, 0)
    ImageDraw.Draw(marca).text((450, 900), "CÓPIA", font=ImageFont.truetype("arial.ttf", 560), fill=60)
    img = Image.composite(Image.new("L", img.size, 190), img, marca.rotate(25).point(lambda v: 255 if v > 30 else 0))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(LINHAS):
        d.text((330, 400 + i * 90), l, font=ImageFont.truetype("arial.ttf", 46), fill=20)
    for cx, cy in ((700, 500), (1300, 1100), (1700, 1500)):
        d.ellipse((cx, cy, cx + 420, cy + 420), outline=110, width=9)
    p = texto_da_pagina(converter(criar(lambda c, n: c.drawImage(ImageReader(img), 0, 0, 595, 842), 1), indice=False), 1)
    palavras = lambda s: Counter(re.findall(r"\w{3,}", s.lower()))
    esperadas = palavras(" ".join(LINHAS))
    assert (esperadas & palavras(p)).total() >= 0.85 * esperadas.total()      # na 1.0.0, cerca de metade


def test_folha_reta_e_limpa_nao_e_alterada():
    img = _folha()
    assert preparo.endireitar(img) == (img, 0.0)


def test_simbolos_so_quando_o_contexto_nao_deixa_duvida():
    casos = {"art. 5º, 8 1º, e do 8 2º": "art. 5º, § 1º, e do § 2º", "nos 88 1º e 2º": "nos §§ 1º e 2º", "do & único": "do § único",
             "art. 37, 8 10, da": "art. 37, § 10, da", "a 1º Vara e o 1º Juizado": "a 1ª Vara e o 1º Juizado",
             "folha 8 1º andar": "folha 8 1º andar", "R$ 1º lote": "R$ 1º lote", "tabela 8 10 12": "tabela 8 10 12", "custo de $ 10": "custo de $ 10"}
    for lido, certo in casos.items():
        assert " ".join(ocr._simbolos(lido.split())) == certo
