import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402

from lapidarium import config, montagem  # noqa: E402
from lapidarium.leitura import pdf  # noqa: E402


@pytest.fixture
def criar(tmp_path):
    """criar(desenhar, paginas): PDF sintético; desenhar(c, n) desenha a página n."""
    def _criar(desenhar, paginas, nome="teste.pdf"):
        arquivo = tmp_path / nome
        c = canvas.Canvas(str(arquivo), pagesize=A4)
        for n in range(1, paginas + 1):
            c.setFont("Helvetica", 11)
            desenhar(c, n)
            c.showPage()
        c.save()
        return arquivo
    return _criar


@pytest.fixture
def converter():
    def _converter(arquivo, **opcoes):
        o = {**config.padroes(), **opcoes}
        doc = pdf.ler(arquivo, o, cancelar=threading.Event())
        return montagem.montar(doc, arquivo.name, o)[0]
    return _converter
