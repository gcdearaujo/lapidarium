"""Desenha os esquemas do manual. As cores acompanham o tema do programa e têm valor próprio fora dele."""
from pathlib import Path

DESTINO = Path(__file__).resolve().parent.parent / "docs" / "manual" / "imagens"
SUP, BORDA, TEXTO, FRACO, DEST, FUNDO = (f"var(--{n}, {c})" for n, c in (
    ("superficie", "#FFFFFF"), ("borda", "#D8D4C8"), ("texto", "#202024"), ("fraco", "#66635B"), ("destaque", "#178055"), ("fundo", "#FAF9F5")))


def caixa(x, y, l, a, cor=BORDA, fundo=SUP, r=12):
    return f'<rect x="{x}" y="{y}" width="{l}" height="{a}" rx="{r}" style="fill:{fundo};stroke:{cor}" stroke-width="1.5"/>'


def texto(x, y, t, tam=15, cor=TEXTO, peso=400, meio=True, fonte="Segoe UI, sans-serif"):
    t = t.replace("&", "&amp;").replace("<", "&lt;")
    return (f'<text x="{x}" y="{y}" font-size="{tam}" font-weight="{peso}" text-anchor="{"middle" if meio else "start"}" '
            f'style="fill:{cor};font-family:{fonte}">{t}</text>')


def seta(x1, y1, x2, y2):
    import math
    g = math.atan2(y2 - y1, x2 - x1)
    p = [(x2 - 9 * math.cos(g + d), y2 - 9 * math.sin(g + d)) for d in (0.5, -0.5)]
    return (f'<path d="M{x1} {y1}L{x2} {y2}M{p[0][0]:.1f} {p[0][1]:.1f}L{x2} {y2}L{p[1][0]:.1f} {p[1][1]:.1f}" '
            f'style="fill:none;stroke:{DEST}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')


def folha(x, y, rotulo, l=64, a=80):
    linhas = "".join(f'<path d="M{x + 12} {y + 34 + i * 11}h{l - 24 - (i == 2) * 14}" style="stroke:{BORDA}" stroke-width="3"/>' for i in range(3))
    return (f'<path d="M{x} {y}h{l - 16}l16 16v{a - 16}h-{l}z" style="fill:{SUP};stroke:{FRACO}" stroke-width="1.5" stroke-linejoin="round"/>'
            + texto(x + 8, y + 21, rotulo, 12, DEST, 700, False) + linhas)


def gravar(nome, altura, *partes):
    (DESTINO / f"{nome}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 {altura}" role="img">{"".join(partes)}</svg>\n', "utf-8", newline="\n")


DESTINO.mkdir(parents=True, exist_ok=True)
gravar("fluxo", 190, folha(20, 20, "PDF"), folha(60, 50, "Word"), folha(100, 80, "Excel"), seta(185, 95, 235, 95),
       caixa(250, 30, 220, 130, DEST), texto(360, 60, "Lapidarium", 17, TEXTO, 600), texto(360, 87, "lê, inclusive imagens", 13, FRACO),
       texto(360, 108, "marca as páginas", 13, FRACO), texto(360, 129, "monta sumário e índice", 13, FRACO),
       seta(485, 95, 535, 95), folha(550, 52, ".md", 68, 86), texto(668, 92, "pronto", 14, TEXTO, 600), texto(668, 111, "para a IA", 14, TEXTO, 600))

passos = (("1", "Abrir o", "instalador"), ("2", "Aviso do", "Windows"), ("3", "Escolher", "atalhos"), ("4", "Instalar", "e aguardar"), ("5", "Concluir", "e usar"))
gravar("instalacao", 150, *(caixa(10 + i * 144, 20, 122, 110) + f'<circle cx="{71 + i * 144}" cy="50" r="15" style="fill:{DEST}"/>'
       + texto(71 + i * 144, 55, n, 15, FUNDO, 700) + texto(71 + i * 144, 90, a) + texto(71 + i * 144, 110, b)
       + (seta(135 + i * 144, 75, 150 + i * 144, 75) if i < 4 else "") for i, (n, a, b) in enumerate(passos)))

gravar("aviso-windows", 200, texto(170, 22, "1. Clique em \"Mais informações\"", 14, TEXTO, 600), texto(550, 22, "2. Clique em \"Executar assim mesmo\"", 14, TEXTO, 600),
       caixa(20, 38, 300, 145), texto(40, 68, "O Windows protegeu o computador", 14, TEXTO, 600, False), texto(40, 98, "Mais informações", 13, DEST, 600, False),
       f'<path d="M40 103h104" style="stroke:{DEST}"/>', f'<ellipse cx="92" cy="94" rx="68" ry="19" style="fill:none;stroke:{DEST}" stroke-width="2.5"/>',
       caixa(200, 140, 105, 28, r=6), texto(252, 159, "Não executar", 12), seta(332, 110, 382, 110),
       caixa(395, 38, 305, 145), texto(415, 68, "O Windows protegeu o computador", 14, TEXTO, 600, False), texto(415, 98, "Aplicativo: Lapidarium (instalador)", 12, FRACO, 400, False),
       caixa(415, 140, 145, 28, DEST, r=6), texto(487, 159, "Executar assim mesmo", 12, TEXTO, 600), caixa(580, 140, 105, 28, r=6), texto(632, 159, "Não executar", 12))

mono = "Consolas, monospace"
partes = [("Ficha inicial", ["titulo: \"Caderno da oficina\"", "paginas: 48", "paginas_com_ocr: 2 (7-8)"]),
          ("Sumário", ["- Primeira lavagem (p. 2, linha 31)", "- Polimento (p. 9, linha 140)"]),
          ("Texto, com marcas", ["[p. 2 | impressa: 1]", "## Primeira lavagem", "A pedra bruta chega coberta de terra..."]),
          ("Índice remissivo", ["- disco de corte: 4, 11-12 (afins: 30)", "- esmeralda: 5, 18"])]
y, desenho = 14, []
for nome, linhas in partes:
    a = 26 + 21 * len(linhas)
    desenho += [caixa(20, y, 440, a, r=8), *(texto(38, y + 27 + i * 21, l, 13, TEXTO, 400, False, mono) for i, l in enumerate(linhas)),
                f'<path d="M468 {y + a / 2}h44" style="stroke:{DEST}" stroke-width="2"/>', texto(524, y + a / 2 + 5, nome, 15, TEXTO, 600, False)]
    y += a + 12
gravar("anatomia", y + 4, *desenho)

gravar("entrega", 150, folha(30, 32, ".md", 68, 86), seta(115, 75, 185, 75), caixa(200, 35, 200, 80), texto(300, 70, "Conversa com a IA", 15, TEXTO, 600),
       texto(300, 92, "arquivo anexado", 13, FRACO), seta(415, 75, 475, 75), caixa(490, 35, 210, 80, DEST), texto(595, 70, "Resposta que cita", 15, TEXTO, 600), texto(595, 92, "a página de cada dado", 13, FRACO))

gravar("formatos", 190, *(caixa(15 + i * 237, 15, 215, 160, c) + texto(122 + i * 237, 48, t, 16, TEXTO, 600) + texto(122 + i * 237, 76, f, 13, DEST, 600)
       + "".join(texto(122 + i * 237, 112 + j * 20, l, 13, FRACO) for j, l in enumerate(ls)) for i, (t, f, ls, c) in enumerate((
           ("Direto", "PDF, XLSX, CSV", ("Basta o Lapidarium.",), DEST),
           ("Com o Office", "DOCX, PPTX, XLS...", ("O Word, o PowerPoint ou", "o Excel já instalado", "faz a primeira etapa."), BORDA),
           ("Com o LibreOffice", "ODT, ODP, ODS...", ("Gratuito, serve também", "para os formatos do", "Office."), BORDA)))))

gravar("privacidade", 190, caixa(20, 15, 470, 160, DEST), texto(255, 42, "Seu computador", 15, TEXTO, 600), folha(50, 65, "PDF"), seta(130, 105, 175, 105),
       caixa(190, 70, 130, 70), texto(255, 110, "Lapidarium", 15, TEXTO, 600), seta(335, 105, 380, 105), folha(395, 65, ".md"),
       caixa(560, 60, 140, 80), texto(630, 105, "Internet", 15, FRACO), f'<path d="M500 100h50M514 86l22 28M536 86l-22 28" style="stroke:var(--erro, #A8402F)" stroke-width="2.5" stroke-linecap="round"/>')
