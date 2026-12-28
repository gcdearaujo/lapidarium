"""Confere a pasta montada em dist/. Sem ela, os testes são pulados."""
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
PACOTE = RAIZ / "dist" / "Lapidarium"
pytestmark = pytest.mark.skipif(not PACOTE.is_dir(), reason="pacote ainda não montado")
# contas das máquinas públicas em que os componentes de terceiros são compilados
CONTAS_PUBLICAS = {"runneradmin", "vssadministrator", "vssadmin~1", "runner", "public", "default", "<nome>", "containeradministrator"}
CAMINHO = re.compile(rb"[a-z]:[\\/]{1,2}users[\\/]{1,2}([^\\/\x00\r\n\"'|:*?]{1,40})[\\/]", re.I)


def _arquivos():
    return [p for p in PACOTE.rglob("*") if p.is_file()]


def test_nenhum_componente_proibido_no_pacote():
    proibidos = re.compile(r"jbig|fitz|mupdf|ghostscript|gsdll|ocrmypdf|(?:^|[\\/])(?:pytest|reportlab|tkinter)(?:[\\/]|$)", re.I)
    achados = [str(p.relative_to(PACOTE)) for p in _arquivos() if proibidos.search(str(p.relative_to(PACOTE)))]
    assert not achados
    interno = PACOTE / "_internal" / "recursos"
    tesseract = {p.name for p in (interno / "tesseract").iterdir()}
    assert "tesseract.exe" in tesseract
    relacao = (interno / "licencas" / "tesseract" / "RELACAO.txt").read_text("utf-8")
    assert all(n in relacao for n in tesseract)
    for licenca in re.findall(r"licença: (.*)", relacao):
        assert not re.search(r"(?<!L)GPL", licenca.split(" (")[0]), licenca
    for nome in ("modelo/tokenizer.json", "tessdata/por.traineddata", "tessdata/eng.traineddata", "tessdata/osd.traineddata",
                 "Manual-do-Lapidarium.pdf", "licencas/python/LICENSE.txt"):
        assert (interno / nome).is_file(), nome


def _caminhos_pessoais(dados):
    contas = {m.lower() for m in CAMINHO.findall(dados)} | {m.lower() for m in CAMINHO.findall(dados.replace(b"\x00", b""))}
    return {c.decode("latin-1") for c in contas} - CONTAS_PUBLICAS


def test_nenhum_caminho_pessoal_no_pacote():
    from PyInstaller.archive.readers import CArchiveReader
    achados = {}
    for p in _arquivos():
        if contas := _caminhos_pessoais(p.read_bytes()):
            achados[str(p.relative_to(PACOTE))] = contas
    # os módulos do Python vão comprimidos dentro do executável
    exe = CArchiveReader(str(PACOTE / "Lapidarium.exe"))
    modulos = exe.open_embedded_archive("PYZ.pyz" if "PYZ.pyz" in exe.toc else next(n for n in exe.toc if n.startswith("PYZ")))
    for nome in modulos.toc:
        if contas := _caminhos_pessoais(modulos.extract(nome, raw=True) or b""):
            achados[nome] = contas
    assert not achados
