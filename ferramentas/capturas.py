"""Capturas de tela do manual, nos dois temas, com documentos inventados e pastas fictícias.

Uso: capturas.py PASTA_DE_TRABALHO [TELA ...]. Sem o nome das telas, refaz todas. A pasta vira a unidade L: durante a captura, para não mostrar endereço real."""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]
TRABALHO = Path(sys.argv[1]).resolve()
IMAGENS = RAIZ / "docs" / "manual" / "imagens"
if Path("L:/").exists():
    raise SystemExit("A unidade L: já está em uso.")
TRABALHO.mkdir(parents=True, exist_ok=True)
subprocess.run(["subst", "L:", str(TRABALHO)], check=True)
os.environ["LAPIDARIUM_DADOS"] = r"L:\dados"
os.makedirs(r"L:\dados", exist_ok=True)
Path(r"L:\dados\config.json").write_text(json.dumps({"pasta_saida": r"L:\Documentos\Lapidarium"}), "utf-8")

import openpyxl  # noqa: E402
import webview  # noqa: E402
from apoio import BASE, imagem, paragrafo  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402

from lapidarium import app, config  # noqa: E402


def documento(nome, paginas, digitalizadas=()):
    c = canvas.Canvas(rf"L:\{nome}", pagesize=A4)
    for n in range(1, paginas + 1):
        if n in digitalizadas:
            c.drawImage(imagem(["CUIDADOS COM AS PEDRAS", ""] + ["A coleção reúne vinte pedras raras da oficina."] * 14), 0, 0, 595, 842)
        else:
            c.setFont("Helvetica-Bold", 13)
            c.drawString(70, 760, f"{n}. Etapa da lapidação")
            paragrafo(c, BASE * 5)
        c.showPage()
    c.save()
    return rf"L:\{nome}"


def main(janela, api):
    from System import Action
    from System.IO import FileAccess, FileMode, FileStream
    from Microsoft.Web.WebView2.Core import CoreWebView2CapturePreviewImageFormat as Formato
    js, fila = janela.evaluate_js, api._fila

    def foto(nome):
        time.sleep(0.7)
        arquivo, fim = str(IMAGENS / f"{nome}.png"), threading.Event()

        def capturar():
            saida = FileStream(arquivo, FileMode.Create, FileAccess.Write)
            tarefa = janela.native.webview.CoreWebView2.CapturePreviewAsync(Formato.Png, saida)
            tarefa.GetAwaiter().OnCompleted(Action(lambda: (saida.Close(), fim.set())))
        janela.native.BeginInvoke(Action(capturar))
        fim.wait(20)

    def temas(nome):
        if sys.argv[2:] and nome not in sys.argv[2:]:
            return
        for tema in ("claro", "escuro"):
            js(f"alterar('tema', '{tema}')")
            foto(f"{nome}-{tema}")

    def esperar(condicao):
        fim = time.time() + 60
        while time.time() < fim and not condicao(fila.estado()):
            time.sleep(0.1)

    try:
        time.sleep(2)
        temas("converter")
        livro = openpyxl.Workbook()
        livro.active.title = "Estoque"
        for n in range(1, 80):
            livro.active.append(["Pedra", "Peso"] if n == 1 else [f"Peça {n}", n / 2])
        livro.save(r"L:\Estoque da oficina.xlsx")
        Path(r"L:\Contrato antigo.pdf").write_bytes(b"isto nao e um pdf")
        longos = [documento("Caderno da oficina.pdf", 60, range(3, 60)), documento("Catálogo de pedras.pdf", 12, (4, 5)), r"L:\Estoque da oficina.xlsx"]
        fila.adicionar(longos)
        esperar(lambda i: i[0]["pagina"] >= 12)
        temas("fila")
        fila.cancelar(1)
        esperar(lambda i: all(x["estado"] not in ("aguardando", "convertendo") for x in i))
        fila.limpar()
        config.limpar_recentes()
        for gerado in Path(r"L:\Documentos\Lapidarium").glob("*.md"):
            gerado.unlink()
        fila.adicionar(longos[1:])
        esperar(lambda i: len(i) == 2 and all(x["estado"] == "pronto" for x in i))
        time.sleep(1)
        temas("pronto")
        fila.limpar()
        fila.adicionar([r"L:\Contrato antigo.pdf"])
        esperar(lambda i: i and i[0]["estado"] == "erro")
        time.sleep(1)
        temas("erro")
        js("irPara('configuracoes')")
        temas("configuracoes")
        js("document.querySelector('main').scrollTop = 9999")
        temas("configuracoes2")
        js("irPara('tutorial')")
        temas("tutorial")
        js("irPara('sobre')")
        temas("sobre")
    finally:
        janela.destroy()


iniciar, criar = webview.start, webview.create_window
guardada = {}
webview.create_window = lambda *a, **k: guardada.setdefault("j", criar(*a, **k, ))
webview.start = lambda **k: iniciar(lambda: main(guardada["j"], guardada["j"]._js_api), **k)
try:
    app.abrir()
finally:
    subprocess.run(["subst", "L:", "/D"])
