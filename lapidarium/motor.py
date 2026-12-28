"""O leitor óptico, sem janela, para uso por outros programas: recebe a imagem de uma página e devolve as linhas lidas.

Nada é gravado em disco, nem se registra o que foi lido. O endereço do Tesseract e o dos dados de idioma podem ser
indicados nas variáveis LAPIDARIUM_TESSERACT e LAPIDARIUM_TESSDATA, antes da importação."""
import math
import threading
from dataclasses import dataclass, field

from PIL import Image

from . import VERSAO, estrutura  # noqa: F401 (a versão é lida por quem usa o motor)
from .leitura import ErroLeitura, ocr  # noqa: F401


@dataclass
class Linha:
    texto: str
    palavras: list              # (texto, x0, y0, x1, y1), em pixels da imagem recebida
    base: tuple                 # ((x, y) do começo, (x, y) do fim) da base da linha, em pixels da imagem recebida
    altura: float


@dataclass
class Folha:
    linhas: list = field(default_factory=list)      # na ordem de leitura
    confianca: float = 0.0
    falta: bool = False         # pode haver texto que não foi lido

    @property
    def texto(self):
        return "\n".join(l.texto for l in self.linhas)


def _de_volta(ponto, giros):
    """Leva um ponto da imagem lida à recebida, desfazendo os giros."""
    x, y = ponto
    for graus, antes, depois in reversed(giros):
        c, s = math.cos(math.radians(graus)), math.sin(math.radians(graus))
        dx, dy = x - depois[0] / 2, y - depois[1] / 2
        x, y = antes[0] / 2 + c * dx - s * dy, antes[1] / 2 + s * dx + c * dy
    return x, y


def ler_imagem(imagem, dpi, idioma="por", cancelar=None):
    """Lê a imagem de uma página inteira. A resolução é igualada à que o Lapidarium usa."""
    largura, altura = imagem.size
    k = min(ocr.DPI / dpi, (ocr.MAX_PIXELS / (largura * altura)) ** 0.5)
    imagem = imagem.convert("L")
    if abs(k - 1) > 0.02:
        imagem = imagem.resize((max(1, round(largura * k)), max(1, round(altura * k))), Image.LANCZOS)
    else:
        k = 1
    lidas, conf, _, falta, giros = ocr.ler(imagem, idioma, dpi * k, cancelar or threading.Event())
    if not lidas or conf < 30 and len(lidas) < 8:
        return Folha(confianca=conf)
    p = dpi * k / 72            # de pontos para pixels da imagem lida
    linhas = []
    for bloco in estrutura.linhas(lidas):
        palavras = []
        for w in bloco.palavras:
            cantos = [_de_volta((x * p, y * p), giros) for x in (w.x0, w.x1) for y in (w.y0, w.y1)]
            xs, ys = [x / k for x, _ in cantos], [y / k for _, y in cantos]
            palavras.append((w.texto, max(0, min(xs)), max(0, min(ys)), min(largura, max(xs)), min(altura, max(ys))))
        pes = sorted(w.y1 for w in bloco.palavras)
        base = pes[len(pes) // 4]           # descontada a perna de letras como "p" e "ç"
        a, b = (_de_volta((x * p, base * p), giros) for x in (bloco.x0, bloco.x1))
        linhas.append(Linha(" ".join(w.texto for w in bloco.palavras), palavras, ((a[0] / k, a[1] / k), (b[0] / k, b[1] / k)),
                            (base - bloco.y0) * p / k))
    return Folha(linhas, conf, falta)
