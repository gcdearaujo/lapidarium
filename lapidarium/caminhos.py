"""Único lugar com caminhos de disco."""
import ctypes
import os
import shutil
import uuid
import winreg
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UI = RAIZ / "ui"
ASSETS = RAIZ / "assets"
LICENCAS = RAIZ / "LICENCAS-DE-TERCEIROS.md"

DADOS = Path(os.environ.get("LAPIDARIUM_DADOS")
             or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Lapidarium")
CONFIG = DADOS / "config.json"
RECENTES = DADOS / "recentes.json"
RECURSOS = RAIZ / "recursos"          # vai no instalador; fora do git
MODELO = RECURSOS / "modelo"
PASTA_DE_LICENCAS = RECURSOS / "licencas"
TESSDATA = RECURSOS / "tessdata"
if os.environ.get("LAPIDARIUM_TESSDATA"):        # quem usa só o leitor (motor.py) indica o endereço
    TESSDATA = Path(os.environ["LAPIDARIUM_TESSDATA"])
elif not (TESSDATA / "osd.traineddata").is_file():    # sem os recursos: os idiomas são baixados para a pasta de dados
    TESSDATA = DADOS / "tessdata"
MANUAL = RAIZ / "docs" / "manual"
MANUAL_PDF = RECURSOS / "Manual-do-Lapidarium.pdf"
SCRIPT_OFFICE = Path(__file__).resolve().parent / "leitura" / "office.ps1"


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


def do_sistema(nome):
    """Endereço completo de um programa do Windows, sem depender do caminho de busca."""
    return str(Path(os.environ.get("SystemRoot") or "C:/Windows") / "System32" / nome)


def aplicativo(exe):
    """Endereço de um aplicativo do Office, pelo registro do Windows, ou None."""
    for raiz in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            achado = Path(winreg.QueryValue(raiz, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe}").strip('"'))
            if achado.is_file():
                return achado
        except OSError:
            pass
    return None


def libreoffice():
    """Endereço do soffice.exe, ou None."""
    for base in ("ProgramFiles", "ProgramFiles(x86)"):
        exe = Path(os.environ.get(base) or "C:/") / "LibreOffice" / "program" / "soffice.exe"
        if exe.is_file():
            return exe
    return aplicativo("soffice.exe")


def tesseract():
    """Endereço do tesseract.exe: primeiro o que acompanha o programa. Ou None."""
    for exe in (Path(os.environ.get("LAPIDARIUM_TESSERACT") or "?"), RECURSOS / "tesseract" / "tesseract.exe"):
        if exe.is_file():
            return exe
    for base in ("ProgramFiles", "ProgramFiles(x86)"):
        exe = Path(os.environ.get(base) or "C:/") / "Tesseract-OCR" / "tesseract.exe"
        if exe.is_file():
            return exe
    exe = Path(os.environ.get("LOCALAPPDATA") or "C:/") / "Programs" / "Tesseract-OCR" / "tesseract.exe"
    if exe.is_file():
        return exe
    achado = shutil.which("tesseract")
    return Path(achado) if achado else None
