"""Textos e apresentações: um PDF temporário, feito pelo Office ou pelo LibreOffice, e o leitor de PDF."""
import ctypes
import re
import shutil
import subprocess
import tempfile
import threading
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from .. import caminhos
from . import Cancelado, ErroLeitura, pdf

TEMPO_MAXIMO = 600          # segundos por arquivo
TEXTOS = (".docx", ".doc", ".odt", ".rtf")
APRESENTACOES = (".pptx", ".ppt", ".odp")
APLICATIVO = {"texto": ("WINWORD.EXE", "Word"), "slides": ("POWERPNT.EXE", "PowerPoint"), "planilha": ("EXCEL.EXE", "Excel")}
_SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class _Falhou(Exception):
    pass


# ---------- execução ----------

def _tem_janela(pid):
    """O processo mostra alguma janela? Então o usuário pode estar usando, e ele não é encerrado."""
    achou, dono = [], ctypes.c_ulong()
    u = ctypes.windll.user32

    @ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
    def ver(janela, _):
        u.GetWindowThreadProcessId(ctypes.c_void_p(janela), ctypes.byref(dono))
        if dono.value == pid and u.IsWindowVisible(ctypes.c_void_p(janela)):
            achou.append(janela)
        return 1
    u.EnumWindows(ver, 0)
    return bool(achou)


def _encerrar(pid):
    subprocess.run([caminhos.do_sistema("taskkill.exe"), "/T", "/F", "/PID", str(pid)], creationflags=_SEM_JANELA,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _executar(comando, prazo, cancelar, controle=None):
    p = subprocess.Popen(comando, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=_SEM_JANELA)
    while True:
        try:
            return p.wait(0.2)
        except subprocess.TimeoutExpired:
            if not cancelar.is_set() and time.monotonic() < prazo:
                continue
            anotado = controle / "pid" if controle else None
            for _ in range(75):     # o aplicativo está abrindo: espera saber qual é, para não o deixar aberto
                if not anotado or p.poll() is not None or anotado.is_file() and anotado.read_text():
                    break
                time.sleep(0.2)
            _encerrar(p.pid)
            p.wait()
            if anotado and anotado.is_file():
                pid = int(anotado.read_text() or 0)
                if pid and not _tem_janela(pid):
                    _encerrar(pid)
            if cancelar.is_set():
                raise Cancelado from None
            raise ErroLeitura("O aplicativo do Office demorou demais para abrir este arquivo. Veja se ele abre "
                              "normalmente e se não tem senha.") from None


# ---------- Office da Microsoft ----------

def _microsoft(modo, copia, pasta, extensao, prazo, cancelar, compartilhar=False):
    saida, controle = pasta / f"ms{extensao}", pasta / "controle"
    shutil.rmtree(controle, ignore_errors=True)
    controle.mkdir()
    codigo = _executar([caminhos.do_sistema("WindowsPowerShell/v1.0/powershell.exe"), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                        str(caminhos.SCRIPT_OFFICE), "-Modo", modo, "-Entrada", str(copia), "-Saida", str(saida),
                        "-Controle", str(controle), "-Compartilhar", "sim" if compartilhar else "nao"],
                       prazo, cancelar, controle)
    if codigo or not saida.is_file():
        raise _Falhou
    titulos = controle / "titulos"
    return saida, [l[1:] for l in titulos.read_text("utf-8").splitlines()] if titulos.is_file() else []


# ---------- LibreOffice ----------

def _soffice(copia, formato, pasta, prazo, cancelar):
    destino = pasta / "lo"
    destino.mkdir(exist_ok=True)
    saida = destino / f"{copia.stem}.{formato.split(':')[0]}"
    saida.unlink(missing_ok=True)
    _executar([str(caminhos.libreoffice()), "--headless", "--norestore", "--nolockcheck", "--nodefault",
               f"-env:UserInstallation={(pasta / 'perfil').as_uri()}", "--convert-to", formato,
               "--outdir", str(destino), str(copia)], prazo, cancelar)
    if not saida.is_file():
        raise _Falhou
    return saida


def _versao_final(copia, pasta, prazo, cancelar):
    """O LibreOffice exporta as marcas de revisão; por isso o que foi excluído sai antes."""
    if copia.suffix == ".docx":
        with zipfile.ZipFile(copia) as z:
            if not re.search(rb"<w:(?:del|moveFrom) ", z.read("word/document.xml")):
                return copia
    elif copia.suffix == ".rtf" and b"\\deleted" not in copia.read_bytes():
        return copia
    odt = copia if copia.suffix == ".odt" else _soffice(copia, "odt", pasta, prazo, cancelar)
    with zipfile.ZipFile(odt) as z:
        conteudo = z.read("content.xml")
        if b"<text:tracked-changes" not in conteudo:
            return copia
        conteudo = re.sub(rb"<text:tracked-changes.*?</text:tracked-changes>|<text:change(?:-start|-end)?\s[^>]*/>", b"",
                          conteudo, flags=re.S)
        limpo = pasta / "final.odt"
        with zipfile.ZipFile(limpo, "w", zipfile.ZIP_DEFLATED) as novo:
            for i in z.infolist():
                novo.writestr(i, conteudo if i.filename == "content.xml" else z.read(i))
    return limpo


def _titulos_odp(arquivo):
    with zipfile.ZipFile(arquivo) as z:
        raiz = ElementTree.fromstring(z.read("content.xml"))
    saida = []
    for pagina in raiz.iter("{urn:oasis:names:tc:opendocument:xmlns:drawing:1.0}page"):
        quadro = next((q for q in pagina if q.get("{urn:oasis:names:tc:opendocument:xmlns:presentation:1.0}class") == "title"
                       and q.get("{urn:oasis:names:tc:opendocument:xmlns:presentation:1.0}placeholder") != "true"), None)
        linhas = [] if quadro is None else ["".join(p.itertext()) for p in quadro.iter("{urn:oasis:names:tc:opendocument:xmlns:text:1.0}p")]
        saida.append(" ".join(" ".join(linhas).split()))
    return saida


def _livre(modo, copia, pasta, prazo, cancelar):
    if modo == "planilha":
        return _soffice(copia, "xlsx:Calc MS Excel 2007 XML", pasta, prazo, cancelar), []
    if modo == "slides":
        odp = copia if copia.suffix == ".odp" else _soffice(copia, "odp", pasta, prazo, cancelar)
        filtro = 'pdf:impress_pdf_Export:{"ExportHiddenSlides":{"type":"boolean","value":"true"}}'
        return _soffice(copia, filtro, pasta, prazo, cancelar), _titulos_odp(odp)
    filtro = 'pdf:writer_pdf_Export:{"ExportBookmarks":{"type":"boolean","value":"true"},"ExportNotes":{"type":"boolean","value":"false"}}'
    return _soffice(_versao_final(copia, pasta, prazo, cancelar), filtro, pasta, prazo, cancelar), []


# ---------- escolha do aplicativo ----------

def _protegido(caminho):
    with open(caminho, "rb") as f:
        inicio = f.read(8)
    if caminho.suffix.lower() in (".docx", ".pptx", ".xlsx"):
        return inicio.startswith(b"\xd0\xcf\x11\xe0")       # o Office guarda assim o arquivo com senha
    if caminho.suffix.lower() in (".odt", ".odp", ".ods"):
        try:
            with zipfile.ZipFile(caminho) as z:
                return b"encryption-data" in z.read("META-INF/manifest.xml")
        except (zipfile.BadZipFile, KeyError):
            return False
    return False


def verificar(caminho):
    if not caminho.is_file():
        raise ErroLeitura("Arquivo não encontrado.")
    if caminho.stat().st_size == 0:
        raise ErroLeitura("O arquivo está vazio.")
    if _protegido(caminho):
        raise ErroLeitura("O arquivo está protegido por senha. Salve uma cópia sem senha e tente de novo.")


def converter(caminho, modo, pasta, cancelar):
    """Converte uma cópia do arquivo dentro de `pasta`. Devolve (PDF ou .xlsx, títulos dos slides)."""
    verificar(caminho)
    copia = pasta / f"documento{caminho.suffix.lower()}"
    shutil.copyfile(caminho, copia)                         # só o conteúdo: o original não é tocado
    prazo, extensao = time.monotonic() + TEMPO_MAXIMO, ".xlsx" if modo == "planilha" else ".pdf"
    exe, nome = APLICATIVO[modo]
    ms, lo = caminhos.aplicativo(exe), caminhos.libreoffice()
    meios = [lambda: _microsoft(modo, copia, pasta, extensao, prazo, cancelar)] if ms else []
    if lo:
        meios.insert(0 if copia.suffix in (".odt", ".odp", ".ods") else len(meios),
                     lambda: _livre(modo, copia, pasta, prazo, cancelar))
    if ms and modo == "slides":     # último recurso: o PowerPoint que o usuário já tem aberto, sem mexer no que é dele
        meios.append(lambda: _microsoft(modo, copia, pasta, extensao, prazo, cancelar, True))
    if not meios:
        raise ErroLeitura(f"Para este formato é preciso ter o {nome} ou o LibreOffice instalado neste computador. "
                          "O LibreOffice é gratuito. Outra saída é salvar o documento em "
                          f"{'.xlsx' if modo == 'planilha' else 'PDF'} e converter esse arquivo.")
    for meio in meios:
        try:
            return meio()
        except (_Falhou, FileNotFoundError, zipfile.BadZipFile, KeyError, ElementTree.ParseError):
            continue
    raise ErroLeitura("Não foi possível abrir este arquivo. Veja se ele abre normalmente e se não tem senha.")


class pasta_temporaria:
    """Pasta apagada ao fim, mesmo em caso de erro; o Office às vezes demora um instante a soltar os arquivos."""

    def __enter__(self):
        self.pasta = Path(tempfile.mkdtemp(prefix="lapidarium-"))
        return self.pasta

    def __exit__(self, *_):
        for _ in range(20):
            shutil.rmtree(self.pasta, ignore_errors=True)
            if not self.pasta.exists():
                return
            time.sleep(0.25)


def ler(caminho, opcoes, andamento=lambda feitas, total: None, cancelar=None):
    caminho, cancelar = Path(caminho), cancelar or threading.Event()
    slides = caminho.suffix.lower() in APRESENTACOES
    with pasta_temporaria() as pasta:
        arquivo, titulos = converter(caminho, "slides" if slides else "texto", pasta, cancelar)
        doc = pdf.ler(arquivo, opcoes, andamento, cancelar)
    if slides:
        if len(titulos) != doc.total:
            raise ErroLeitura("O número de slides não conferiu com o do original. O resultado não foi gravado.")
        doc.unidade = "slide"
        doc.marcadores = [(1, t, n) for n, t in enumerate(titulos, 1) if t]
    return doc
