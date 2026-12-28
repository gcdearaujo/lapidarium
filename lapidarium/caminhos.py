"""Único lugar com caminhos de disco."""
import ctypes
import os
import shutil
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UI = RAIZ / "ui"
ASSETS = RAIZ / "assets"
LICENCAS = RAIZ / "LICENCAS-DE-TERCEIROS.md"

DADOS = Path(os.environ.get("LAPIDARIUM_DADOS")
             or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Lapidarium")
CONFIG = DADOS / "config.json"
RECENTES = DADOS / "recentes.json"
TESSDATA = DADOS / "tessdata"


def documentos():
    """Pasta Documentos do Windows, mesmo quando redirecionada para outro lugar."""
    try:
        guid = (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID("FDD39AD0-238F-46AF-ADB4-6C85480369C7").bytes_le)
        ponteiro = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(ponteiro)) == 0:
            return Path(ponteiro.value)
    except (AttributeError, OSError):
        pass
    return Path.home() / "Documents"


def saida_padrao():
    return documentos() / "Lapidarium"


def tesseract():
    """Endereço do tesseract.exe, ou None."""
    for base in ("ProgramFiles", "ProgramFiles(x86)"):
        exe = Path(os.environ.get(base) or "C:/") / "Tesseract-OCR" / "tesseract.exe"
        if exe.is_file():
            return exe
    exe = Path(os.environ.get("LOCALAPPDATA") or "C:/") / "Programs" / "Tesseract-OCR" / "tesseract.exe"
    if exe.is_file():
        return exe
    achado = shutil.which("tesseract")
    return Path(achado) if achado else None
