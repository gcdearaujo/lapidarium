"""Janela do programa e classe Api, chamada pela interface."""
import ctypes
import os
import re
import shutil
import subprocess
import webbrowser
import winreg
from pathlib import Path
from urllib.parse import quote

import webview
from webview.dom import DOMEventHandler, _dnd_state

from . import VERSAO, caminhos, config, manual, montagem
from .fila import Fila

REPOSITORIO = "https://github.com/gcdearaujo/lapidarium"
WEBVIEW2 = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"


def _escuro(tema):
    if tema != "sistema":
        return tema == "escuro"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False


def _tem_webview2():
    """Componente do Windows que desenha a janela. O Windows 11 já o traz; no 10, pode faltar."""
    chave = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for raiz, antes in ((winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node"), (winreg.HKEY_LOCAL_MACHINE, "SOFTWARE"),
                        (winreg.HKEY_CURRENT_USER, "Software")):
        try:
            with winreg.OpenKey(raiz, f"{antes}\\{chave}") as k:
                if winreg.QueryValueEx(k, "pv")[0] not in ("", "0.0.0.0"):
                    return True
        except OSError:
            pass
    return False


def mensagem(texto, pergunta=False):
    """Caixa de mensagem do Windows, para quando a janela do programa não pode ser aberta."""
    return ctypes.windll.user32.MessageBoxW(None, texto, "Lapidarium", 0x24 if pergunta else 0x10) == 6     # 6: Sim


class Soltos(list):
    """Endereços dos arquivos soltos na janela.

    O pywebview desfaz códigos como %20 ao ler esta lista e perderia o arquivo que os tem no nome ou na pasta.
    Guardados já codificados, eles voltam exatamente como eram."""

    def __iadd__(self, arquivos):
        self.extend((quote(nome), quote(endereco)) for nome, endereco in arquivos)
        return self


def _componentes():
    """Relação dos componentes de terceiros, lida do arquivo de licenças."""
    try:
        linhas = caminhos.LICENCAS.read_text("utf-8").splitlines()
    except OSError:
        return []
    tabela = [[c.strip().replace("`", "") for c in l.strip("| ").split(" | ")] for l in linhas if l.startswith("| ")]
    return [dict(zip(("nome", "versao", "titular", "licenca", "endereco", "uso"), t))
            for t in tabela if len(t) == 6 and t[0] != "Componente"]


class Api:
    def __init__(self):
        self._janela = None
        self._fila = Fila()

    def inicio(self):
        return {"versao": VERSAO, "config": config.carregar(), "recentes": self.recentes(),
                "repositorio": REPOSITORIO, "componentes": _componentes()}

    # ---- converter ----
    def escolher_arquivos(self):
        achados = self._janela.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True,
                                                  file_types=(
                                                      f"Documentos aceitos ({';'.join('*' + e for e in montagem.LEITORES)})",))
        self._adicionar(achados or ())

    def _adicionar(self, arquivos):
        aceitos = [a for a in arquivos if a and Path(a).suffix.lower() in montagem.LEITORES]
        self._fila.adicionar(aceitos)
        return len(aceitos)

    def _soltar(self, evento):
        arquivos = [a.get("pywebviewFullPath") for a in evento.get("dataTransfer", {}).get("files", [])]
        aceitos = self._adicionar(arquivos)
        if None in arquivos:
            self._janela.evaluate_js("avisar('Não foi possível localizar um dos arquivos. Clique na área para escolhê-lo.')")
        elif aceitos < len(arquivos):
            self._janela.evaluate_js("avisar('Só são aceitos PDF, textos, apresentações e planilhas.')")

    def fila(self):
        return self._fila.estado()

    def cancelar(self, ident):
        self._fila.cancelar(ident)

    def limpar_fila(self):
        self._fila.limpar()

    def recentes(self):
        return [{**r, "existe": Path(r["saida"]).is_file()} for r in config.recentes()]

    def limpar_recentes(self):
        config.limpar_recentes()

    def _conhecido(self, arquivo):
        """Só abre o que o próprio programa gerou."""
        gerados = {i["saida"] for i in self._fila.estado()} | {r["saida"] for r in config.recentes()}
        return bool(arquivo) and arquivo in gerados and Path(arquivo).is_file()

    def abrir(self, arquivo):
        if not self._conhecido(arquivo):
            return False
        try:
            os.startfile(arquivo)
        except OSError:             # nenhum programa associado a .md
            subprocess.Popen(["notepad.exe", arquivo])
        return True

    def abrir_pasta(self, arquivo):
        if not self._conhecido(arquivo):
            return False
        subprocess.Popen(f'explorer /select,"{arquivo}"')
        return True

    # ---- tutorial e licenças ----
    def manual(self):
        return manual.capitulos("../docs/manual/")

    def salvar_manual(self):
        """Copia o PDF pronto para onde o usuário escolher. Devolve a mensagem a mostrar."""
        if not caminhos.MANUAL_PDF.is_file():
            return "O manual em PDF não acompanha esta cópia do programa."
        destino = self._janela.create_file_dialog(webview.FileDialog.SAVE, directory=str(caminhos.documentos()),
                                                  save_filename=caminhos.MANUAL_PDF.name, file_types=("PDF (*.pdf)",))
        if not destino:
            return ""
        destino = Path(destino if isinstance(destino, str) else destino[0]).with_suffix(".pdf")
        try:
            shutil.copyfile(caminhos.MANUAL_PDF, destino)
        except OSError:
            return "Não foi possível gravar nesse lugar. Escolha outra pasta."
        return "Manual salvo em PDF."

    def abrir_licencas(self):
        if not caminhos.PASTA_DE_LICENCAS.is_dir():
            return False
        os.startfile(caminhos.PASTA_DE_LICENCAS)
        return True

    # ---- configurações ----
    def alterar(self, chave, valor):
        valores = config.alterar(chave, valor)
        if chave == "tema":
            self._barra_de_titulo()
        return valores

    def restaurar(self):
        valores = config.restaurar()
        self._barra_de_titulo()
        return valores

    def escolher_pasta(self):
        atual = config.carregar()["pasta_saida"]
        achada = self._janela.create_file_dialog(webview.FileDialog.FOLDER, directory=atual if Path(atual).is_dir() else "")
        return config.alterar("pasta_saida", str(achada[0])) if achada else config.carregar()

    def abrir_endereco(self, url):
        conhecidos = {REPOSITORIO, *manual.enderecos(), *(c["endereco"] for c in _componentes())}
        if url in conhecidos and re.match(r"https://", url):
            webbrowser.open(url)

    # ---- janela ----
    def _barra_de_titulo(self):
        """Só o fluxo da própria janela mexe nela: de fora, as duas partes podem esperar uma pela outra."""
        def aplicar():
            valor = ctypes.c_int(_escuro(config.carregar()["tema"]))
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(formulario.Handle.ToInt64()), 20,
                                                       ctypes.byref(valor), ctypes.sizeof(valor))
        try:
            from System import Action
            formulario = self._janela.native
            formulario.BeginInvoke(Action(aplicar))
        except Exception:           # sem a cor na barra, o programa funciona do mesmo jeito
            pass

    def _ao_carregar(self):
        _dnd_state["paths"] = Soltos()
        self._janela.dom.document.events.drop += DOMEventHandler(self._soltar, prevent_default=True)


def abrir():
    if not _tem_webview2() and mensagem(
            "O Lapidarium usa o WebView2, um componente gratuito da Microsoft, que não foi encontrado neste computador.\n\n"
            "Deseja abrir a página da Microsoft para baixá-lo? Depois de instalá-lo, abra o Lapidarium de novo.", True):
        webbrowser.open(WEBVIEW2)
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Lapidarium")
    except (AttributeError, OSError):
        pass
    api = Api()
    janela = webview.create_window(
        "Lapidarium", url=(caminhos.UI / "index.html").as_uri(), js_api=api, width=1040, height=760, min_size=(720, 520),
        background_color="#202024" if _escuro(config.carregar()["tema"]) else "#FAF9F5", text_select=True)
    api._janela = janela
    janela.events.shown += api._barra_de_titulo
    janela.events.loaded += api._ao_carregar
    janela.events.closing += api._fila.cancelar_tudo
    webview.start(gui="edgechromium", icon=str(caminhos.ASSETS / "lapidarium.ico"))
