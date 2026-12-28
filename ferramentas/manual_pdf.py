"""Gera o manual em PDF (A4), pelo Microsoft Edge em modo sem janela, em duas passagens:
a primeira descobre em que página cada título cai; a segunda escreve esses números no sumário."""
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pypdfium2 as pdfium

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from lapidarium import VERSAO, caminhos, manual  # noqa: E402

ESTILO = """
@page { size: A4 portrait; margin: 22mm 20mm 20mm; @bottom-center { content: counter(page); font: 9pt "Segoe UI"; color: #66635B; } }
@page :first { margin: 0; @bottom-center { content: ""; } }
@font-face { font-family: Marcellus; src: url("ASSETS/Marcellus-Regular.ttf"); }
body { margin: 0; font: 10.5pt/1.55 "Segoe UI", sans-serif; color: #202024; }
.capa { height: 296mm; display: flex; flex-direction: column; align-items: center; justify-content: center; background: #FAF9F5; break-after: page; -webkit-print-color-adjust: exact; }
.capa img { width: 38mm; } .capa .nome { font: 44pt Marcellus, serif; margin: 8mm 0 2mm; } .capa p { margin: 1mm; color: #66635B; font-size: 13pt; }
.sumario { break-after: page; } .sumario a { display: flex; color: inherit; text-decoration: none; padding: .45mm 0; }
.sumario a.h2 { font-weight: 600; margin-top: 2mm; } .sumario a.h3 { padding-left: 6mm; }
.sumario i { flex: 1; border-bottom: 1px dotted #A9A69E; margin: 0 2mm 1.3mm; }
h1 { font-size: 20pt; font-weight: 600; margin: 0 0 6mm; } .capitulo { break-before: page; } .sumario + .capitulo { break-before: auto; }
h2 { font-size: 13pt; margin: 7mm 0 2mm; } h1, h2 { break-after: avoid; } p, li { orphans: 3; widows: 3; }
figure { margin: 5mm 0; break-inside: avoid; } figure img, figure svg { display: block; width: 100%; height: auto; } figure img { border: 1px solid #E6E3DA; border-radius: 3mm; }
figcaption { font-size: 9pt; color: #66635B; margin-top: 1.5mm; } .escuro { display: none !important; }
code, pre { font-family: Consolas, monospace; font-size: 9.5pt; background: #F3F1EA; border-radius: 1mm; -webkit-print-color-adjust: exact; } code { padding: 0 1mm; }
pre { padding: 3mm 4mm; white-space: pre-wrap; break-inside: avoid; } a { color: #178055; }
table { width: 100%; border-collapse: collapse; font-size: 9.5pt; } td, th { text-align: left; vertical-align: top; padding: 2mm; border-bottom: 1px solid #E6E3DA; } tr { break-inside: avoid; }
blockquote { margin: 4mm 0; padding: 2mm 4mm; border-left: 1mm solid #178055; background: #F3F1EA; break-inside: avoid; -webkit-print-color-adjust: exact; }
"""


def pagina_html(paginas):
    capitulos = manual.capitulos(caminhos.MANUAL.as_uri() + "/")
    linha = lambda x, c: f'<a class="{c}" href="#{x["ancora"]}"><span>{html.escape(x["titulo"], False)}</span><i></i><span>{paginas.get(x["ancora"], "")}</span></a>'
    sumario = "".join(linha(c, "h2") + "".join(linha(s, "h3") for s in c["secoes"]) for c in capitulos)
    corpo = "".join(
        f'<div class="capitulo"><h1 id="{c["ancora"]}">{html.escape(c["titulo"], False)}</h1>{c["abertura"]}'
        + "".join(f'<h2 id="{s["ancora"]}">{html.escape(s["titulo"], False)}</h2>{s["html"]}' for s in c["secoes"]) + "</div>"
        for c in capitulos)
    ativos = caminhos.ASSETS.as_uri()
    return (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Lapidarium: Manual do Usuário</title>'
            f'<style>{ESTILO.replace("ASSETS", ativos)}</style></head><body><div class="capa"><img src="{ativos}/simbolo.svg" alt="">'
            f'<div class="nome">Lapidarium</div><p>Manual do Usuário</p><p>Versão {VERSAO}</p></div>'
            f'<div class="sumario"><h1>Sumário</h1>{sumario}</div>{corpo}</body></html>')


def imprimir(conteudo, destino, pasta):
    origem = pasta / "manual.html"
    origem.write_text(conteudo, "utf-8")
    destino.unlink(missing_ok=True)
    subprocess.run([str(caminhos.aplicativo("msedge.exe")), "--headless=new", "--disable-gpu", "--no-first-run",
                    f"--user-data-dir={pasta / 'perfil'}", "--no-pdf-header-footer", "--allow-file-access-from-files",
                    "--generate-pdf-document-outline", f"--print-to-pdf={destino}", origem.as_uri()],
                   check=True, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def onde_caem(arquivo):
    """{âncora: página}, pelos marcadores do PDF, que o Edge cria a partir dos títulos."""
    doc = pdfium.PdfDocument(arquivo)
    try:
        achados = {}
        for m in doc.get_toc():
            if m.get_dest():
                achados.setdefault("m-" + manual._ancora(m.get_title())[2:], m.get_dest().get_index() + 1)
        return achados, len(doc)
    finally:
        doc.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        pasta, provisorio = Path(t), Path(t) / "manual.pdf"
        imprimir(pagina_html({}), provisorio, pasta)
        paginas, _ = onde_caem(provisorio)
        imprimir(pagina_html(paginas), provisorio, pasta)
        depois, total = onde_caem(provisorio)
        todas = [x["ancora"] for c in manual.capitulos() for x in (c, *c["secoes"])]
        if len(todas) != len(set(todas)):
            raise SystemExit("Há títulos repetidos no manual.")
        esperadas = {x["ancora"] for c in manual.capitulos() for x in (c, *c["secoes"])}
        if depois != paginas or not esperadas <= set(paginas):
            raise SystemExit(f"O sumário do manual não conferiu: {esperadas - set(paginas)}")
        caminhos.MANUAL_PDF.write_bytes(provisorio.read_bytes())
    print(f"Manual em PDF: {total} páginas")
