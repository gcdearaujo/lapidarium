"""O leitor sem janela, usado por outros programas, e a ordem das linhas que saem do OCR."""
import math
import random

from PIL import Image, ImageDraw, ImageFont

from lapidarium import estrutura, motor
from lapidarium.leitura import Palavra

FRASES = ["Relação das pedras entregues ao mestre", "na oficina do segundo andar, em ordem", "de chegada, com o peso de cada uma",
          "e a assinatura do encarregado da mesa", "que conferiu as medidas no recebimento", "e guardou a primeira via no armário"]


def _folha():
    img = Image.new("L", (1654, 2339), 255)
    d, fonte = ImageDraw.Draw(img), ImageFont.truetype("arial.ttf", 34)
    for i in range(18):
        d.text((200, 300 + i * 62), FRASES[i % 6], font=fonte, fill=0)
    return img


def _perto(ponto, certo, folga=14):
    return math.dist(ponto, certo) <= folga


def test_posicao_volta_para_a_imagem_recebida():
    for giro in (0, 2, 90):
        img = _folha().rotate(giro, Image.BICUBIC, expand=giro == 90, fillcolor=255)
        folha = motor.ler_imagem(img, 200)
        assert folha.texto.count("Relação das pedras entregues ao mestre") == 3 and not folha.falta, giro
        primeira = next(l for l in folha.linhas if l.texto.startswith("Relação"))
        # começo da base da primeira linha: (202, 331) na folha reta, girado em torno do centro
        s, c = math.sin(math.radians(giro)), math.cos(math.radians(giro))
        dx, dy = 202 - 827, 331 - 1169.5
        assert _perto(primeira.base[0], (img.width / 2 + c * dx + s * dy, img.height / 2 - s * dx + c * dy)), giro
        for _, x0, y0, x1, y1 in primeira.palavras:
            assert 0 <= x0 < x1 <= img.width and 0 <= y0 < y1 <= img.height


def test_folha_deitada_para_qualquer_lado():
    certo = motor.ler_imagem(_folha(), 200).texto
    for giro in (90, 180, 270):
        assert motor.ler_imagem(_folha().rotate(giro, expand=True), 200).texto == certo, giro


def test_folha_em_branco(monkeypatch):
    from lapidarium.leitura import ocr
    monkeypatch.setattr(ocr, "_tesseract", lambda *a: (_ for _ in ()).throw(AssertionError("não há o que ler")))
    folha = motor.ler_imagem(Image.new("RGB", (1000, 1400), "white"), 120)
    assert folha.linhas == [] and not folha.falta


def test_tabela_sem_moldura_nao_se_divide_em_colunas():
    itens = []
    for i in range(20):
        for x, t in ((60, "01/03/2026"), (150, "Compra"), (190, "de"), (205, "lixa"), (330, "1037"), (420, "120,01"), (500, "8.949,10")):
            itens.append(Palavra(t, x, 100 + 18 * i, x + 5 * len(t), 110 + 18 * i, 10))
    linhas = [b.texto for b in estrutura.linhas(itens)]
    assert linhas == ["01/03/2026   Compra de lixa   1037   120,01   8.949,10"] * 20


def test_linhas_curvas_da_fotografia_nao_se_misturam():
    itens = []
    for i in range(12):         # cada linha desce 20 pontos ao longo da página, mais do que a distância entre as linhas
        for j in range(9):
            y = 100 + 16 * i + 20 * (j / 8) ** 2
            x = 60 + 50 * j + 9 * (i % 4)
            itens.append(Palavra(f"l{i}p{j}", x, y, x + 40, y + 10, 10, linha=2 * i + (j > 4) + 1))
    assert [b.texto for b in estrutura.linhas(itens)] == [" ".join(f"l{i}p{j}" for j in range(9)) for i in range(12)]


def test_justificado_nao_vira_tabela_e_coluna_centralizada_vira():
    justificado, sorteio = [], random.Random(5)
    for i in range(40):         # palavras de tamanhos variados e vãos largos, iguais dentro de cada linha
        tamanhos = [5 * sorteio.randint(1, 9) for _ in range(11)]
        vao, x = (475 - sum(tamanhos)) / 10, 60
        for t in tamanhos:
            justificado.append(Palavra("p" * (t // 5), x, 100 + 15 * i, x + t, 110 + 15 * i, 10))
            x += t + vao
    assert {b.tipo for b in estrutura.linhas(justificado)} == {"linha"}
    centro = [Palavra(t, c - 3 * len(t), 100 + 15 * i, c + 3 * len(t), 110 + 15 * i, 10)
              for i, par in enumerate((("Fulano", "Beltrana"), ("Mestre", "Encarregada"), ("Oficina", "Loja"))) for c, t in zip((150, 420), par)]
    assert [b.texto for b in estrutura.linhas(centro)] == ["Fulano   Beltrana", "Mestre   Encarregada", "Oficina   Loja"]


def test_extrato_sai_linha_a_linha_no_md(criar, converter):
    def desenhar(c, n):
        for i in range(25):
            for x, t in ((60, f"{i + 1:02d}/03/2026"), (140, "Compra de lixa"), (330, str(1000 + i)), (430, f"{i * 37},10")):
                c.drawString(x, 780 - 16 * i, t)
    md = converter(criar(desenhar, 1), indice=False)
    assert "\n02/03/2026   Compra de lixa   1001   37,10\n03/03/2026   Compra de lixa   1002   74,10\n" in md
