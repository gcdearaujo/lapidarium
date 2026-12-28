"""Preparo da página digitalizada: endireita, tira carimbo e sombra do fundo e aponta o que ficou sem ler."""
import numpy as np
from PIL import Image, ImageFilter

INCLINACAO_MAXIMA = 6.0     # graus: acima disso, a foto exige outro tratamento
ESCURO = 90                 # depois de igualado o fundo, letra impressa fica abaixo; carimbo e marca-d'água, acima


def endireitar(imagem):
    """Mede a inclinação das linhas e gira a página. Sem isso, trechos de uma mesma linha saem trocados.
    Devolve a imagem e os graus do giro."""
    r = imagem.resize((max(1, imagem.width // 4), max(1, imagem.height // 4)), Image.BOX)
    a = np.asarray(r, np.int16)
    tinta = Image.fromarray(((a < np.asarray(r.filter(ImageFilter.BoxBlur(15)), np.int16) - 15) * 255).astype(np.uint8))

    def nitidez(graus):     # com as linhas na horizontal, a soma de cada fileira alterna entre cheia e vazia
        somas = np.asarray(tinta.rotate(graus, Image.BILINEAR), np.float64).sum(1)
        return float((np.diff(somas) ** 2).sum())
    melhor = max(np.arange(-INCLINACAO_MAXIMA, INCLINACAO_MAXIMA + 0.01, 0.5), key=nitidez)
    melhor = max(np.arange(melhor - 0.5, melhor + 0.51, 0.1), key=nitidez)
    if abs(melhor) < 0.25 or abs(melhor) > INCLINACAO_MAXIMA or nitidez(melhor) < 1.1 * nitidez(0):
        return imagem, 0.0
    return imagem.rotate(float(melhor), Image.BICUBIC, fillcolor=int(np.median(a))), float(melhor)


def limpar(imagem):
    """Iguala o fundo e apaga o que é mais claro que a letra impressa."""
    if np.median(np.asarray(imagem.resize((64, 64)))) < 110:       # letra clara em fundo escuro (tela de celular)
        imagem = Image.eval(imagem, lambda v: 255 - v)
    p = imagem.resize((max(1, imagem.width // 8), max(1, imagem.height // 8)), Image.BOX)
    fundo = p.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MedianFilter(9)).resize(imagem.size, Image.BILINEAR)
    a = np.asarray(imagem, np.float32) * 255 / np.maximum(np.asarray(fundo, np.float32), 40)
    return Image.fromarray(np.clip((a - 40) * 255 / (ESCURO - 40), 0, 255).astype(np.uint8))


def _pecas(tinta):
    """Caixas (x0, y0, x1, y1) das manchas ligadas de uma imagem de verdadeiro e falso."""
    borda = np.zeros((tinta.shape[0], 1), bool)
    muda = np.diff(np.hstack([borda, tinta, borda]).astype(np.int8), axis=1)
    ys, ini = np.nonzero(muda == 1)
    fim = np.nonzero(muda == -1)[1]
    if len(ys) > 80000:             # fotografia ou trama, e não texto
        return []
    caixas, pai, anterior, atual, linha = [], [], [], [], -1

    def raiz(i):
        while pai[i] != i:
            pai[i] = pai[pai[i]]
            i = pai[i]
        return i
    for y, a, b in zip(ys.tolist(), ini.tolist(), fim.tolist()):
        if y != linha:
            anterior, atual, linha, k = atual if y == linha + 1 else [], [], y, 0
        dono = None
        while k < len(anterior) and anterior[k][1] < a:
            k += 1
        j = k
        while j < len(anterior) and anterior[j][0] <= b:
            r = raiz(anterior[j][2])
            if dono is None:
                dono = r
            elif r != dono:
                p, q = caixas[dono], caixas[r]
                caixas[dono] = [min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3])]
                pai[r] = dono
            j += 1
        if dono is None:
            dono = len(pai)
            pai.append(dono)
            caixas.append([a, y, b, y + 1])
        else:
            c = caixas[dono]
            caixas[dono] = [min(c[0], a), c[1], max(c[2], b), y + 1]
        atual.append((a, b, dono))
    return [caixas[i] for i in range(len(pai)) if pai[i] == i]


def sem_ler(limpa, palavras, dpi):
    """(quantidade, proporção) de sinais do tamanho de letra que nenhuma palavra lida cobre."""
    meia = np.asarray(limpa.resize((max(1, limpa.width // 2), max(1, limpa.height // 2)), Image.BOX))
    k = dpi / 600                   # a imagem foi reduzida à metade
    coberta = np.zeros(meia.shape, bool)
    for p in palavras:
        x0, y0, x1, y1 = (v // 2 for v in p[1:5])
        coberta[max(0, y0 - 3):y1 + 4, max(0, x0 - 3):x1 + 4] = True
    fora = total = 0
    for x0, y0, x1, y1 in _pecas(meia < 110):
        if 12 * k <= y1 - y0 <= 90 * k and 3 * k <= x1 - x0 <= 120 * k:
            total += 1
            fora += not coberta[(y0 + y1) // 2, (x0 + x1) // 2]
    return fora, fora / total if total else 0.0
