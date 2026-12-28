"""Desenvolvimento: gera o .ico e os .png do logotipo a partir dos SVG desta pasta.

Os desenhos só têm polígonos e um retângulo de cantos redondos, então o Pillow basta."""
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent


def poligonos(caminho):
    atual, x, y = [], 0.0, 0.0
    for comando, args in re.findall(r"([MLHVZ])([^MLHVZ]*)", caminho):
        n = [float(v) for v in re.findall(r"-?[\d.]+", args)]
        if comando == "Z":
            yield atual
            atual = []
            continue
        if comando in "ML":
            x, y = n
        elif comando == "H":
            x = n[0]
        else:
            y = n[0]
        atual.append((x, y))


def desenhar(svg, altura):
    texto = (AQUI / svg).read_text("utf-8")
    vx, vy, vl, va = map(float, re.search(r'viewBox="([^"]+)"', texto)[1].split())
    escala = max(8, 1024 // altura) * altura / va
    img = Image.new("RGBA", (round(vl * escala), round(va * escala)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = re.search(r'<rect x="(\S+)" y="(\S+)" width="(\S+)" height="(\S+)" rx="(\S+)" fill="(\S+)"', texto)
    if r:
        x, y, l, a, raio = (float(v) * escala for v in r.groups()[:5])
        d.rounded_rectangle((x, y, x + l, y + a), raio, fill=r[6])
    for forma, cor in re.findall(r'<path d="([^"]+)" fill="([^"]+)"', texto):
        for p in poligonos(forma):
            d.polygon([((x - vx) * escala, (y - vy) * escala) for x, y in p], fill=cor)
    return img.resize((round(altura * vl / va), altura), Image.LANCZOS)


def logotipo(cor, saida):
    simbolo = desenhar("simbolo.svg", 160)
    fonte = ImageFont.truetype(str(AQUI / "Marcellus-Regular.ttf"), 132)
    largura = simbolo.width + 44 + round(fonte.getlength("Lapidarium")) + 12
    img = Image.new("RGBA", (largura, 176), (0, 0, 0, 0))
    img.paste(simbolo, (0, 8), simbolo)
    ImageDraw.Draw(img).text((simbolo.width + 44, 88), "Lapidarium", font=fonte, fill=cor, anchor="lm")
    img.save(AQUI / saida, optimize=True)


if __name__ == "__main__":
    quadros = [desenhar("icone-pequeno.svg" if t <= 32 else "icone.svg", t) for t in (16, 32, 48, 64, 128, 256)]
    quadros[-1].save(AQUI / "icone-256.png", optimize=True)
    quadros[-1].save(AQUI / "lapidarium.ico", sizes=[q.size for q in quadros], append_images=quadros[:-1])
    logotipo("#202024", "logotipo-claro.png")
    logotipo("#F3EFE8", "logotipo-escuro.png")
