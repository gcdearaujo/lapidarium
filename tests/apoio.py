"""Peças dos PDFs sintéticos."""
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader

BASE = ("A pedra bruta chega ao ateliê coberta de terra e recebe a primeira lavagem. O mestre examina cada face "
        "com paciência e anota as medidas no caderno. Depois escolhe o ângulo do corte e prepara o disco. ")


def paragrafo(c, texto, x=70, y=720, largura=455, tamanho=11, passo=15):
    linha = ""
    for p in texto.split():
        if c.stringWidth(f"{linha} {p}", "Helvetica", tamanho) > largura:
            c.drawString(x, y, linha.strip())
            y, linha = y - passo, ""
        linha += " " + p
    c.drawString(x, y, linha.strip())
    return y - passo


def imagem(linhas, largura=1654, altura=2339, letra=44):
    img = Image.new("L", (largura, altura), 255)
    d, fonte = ImageDraw.Draw(img), ImageFont.truetype("arial.ttf", letra)
    for i, l in enumerate(linhas):
        d.text((120, 120 + i * letra * 1.6), l, font=fonte, fill=0)
    return ImageReader(img)


def texto_da_pagina(md, n):
    """Trecho do .md entre a marca da página n e a seguinte."""
    fim = md.find(f"\n[p. {n + 1}")
    return md[md.index(f"\n[p. {n}"):fim if fim > 0 else md.find("\n## Índice remissivo")]
