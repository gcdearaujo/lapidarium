"""Planilhas: abas em blocos de 50 linhas, com o número real de cada linha."""
import csv
import datetime as dt
import io
import re
import threading
import zipfile
from pathlib import Path

import openpyxl
from openpyxl.utils.exceptions import InvalidFileException

from . import Bloco, Cancelado, Documento, ErroLeitura, Pagina, office

LINHAS_POR_BLOCO = 50
SEM_VALOR = "[fórmula sem valor]"


def _escrever(valor, formato="General"):
    """O valor como texto: vírgula decimal, data brasileira; nada de arredondar ou completar."""
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "VERDADEIRO" if valor else "FALSO"
    if isinstance(valor, (int, float)):
        sinal = ""
        if "%" in re.sub(r'"[^"]*"', "", formato or ""):
            valor, sinal = valor * 100, "%"
        return (str(valor) if isinstance(valor, int) else format(valor, ".15g")).replace(".", ",") + sinal
    if isinstance(valor, dt.datetime):
        if valor.time() == dt.time():
            return valor.strftime("%d/%m/%Y")
        return valor.strftime("%d/%m/%Y %H:%M:%S" if valor.second else "%d/%m/%Y %H:%M")
    if isinstance(valor, dt.date):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, dt.time):
        return valor.strftime("%H:%M:%S" if valor.second else "%H:%M")
    if isinstance(valor, dt.timedelta):
        s = round(valor.total_seconds())
        return f"{s // 3600}:{s // 60 % 60:02}:{s % 60:02}"
    return " ".join(str(valor).split())


def _abas_xlsx(arquivo, cancelar):
    """Gera (nome, oculta, {linha: [células]}), ou None no lugar das linhas quando a aba só tem gráfico."""
    try:
        valores = openpyxl.load_workbook(arquivo, read_only=True, data_only=True)
        formulas = openpyxl.load_workbook(arquivo, read_only=True)
    except (InvalidFileException, zipfile.BadZipFile, KeyError, ValueError, TypeError, AttributeError):
        raise ErroLeitura("A planilha está corrompida ou não é um arquivo válido.") from None
    try:
        for nome in valores.sheetnames:
            v, f = valores[nome], formulas[nome]
            oculta = v.sheet_state != "visible"
            if not hasattr(v, "iter_rows"):
                yield nome, oculta, None
                continue
            v.reset_dimensions()
            f.reset_dimensions()
            linhas = {}
            for n, (lv, lf) in enumerate(zip(v.iter_rows(), f.iter_rows()), 1):
                if cancelar.is_set():
                    raise Cancelado
                celulas = [SEM_VALOR if a.value is None and b.data_type == "f" and a.data_type != "str"
                           else _escrever(a.value, a.number_format if a.value is not None else "") for a, b in zip(lv, lf)]
                if any(celulas):
                    linhas[n] = celulas
            yield nome, oculta, linhas
    finally:
        valores.close()
        formulas.close()


def _aba_csv(arquivo):
    dados = arquivo.read_bytes()
    for codificacao in (["utf-16"] if dados[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "cp1252", "latin-1"]):
        try:
            texto = dados.decode(codificacao)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ErroLeitura("Não foi possível reconhecer os caracteres deste arquivo CSV.")
    try:
        separador = csv.Sniffer().sniff(texto[:20000], ";,\t|").delimiter
    except csv.Error:
        separador = max(";,\t|", key=texto[:20000].count)
    csv.field_size_limit(2 ** 31 - 1)
    leitor = csv.reader(io.StringIO(texto, newline=""), delimiter=separador)
    linhas = {n: [" ".join(c.split()) for c in l] for n, l in enumerate(leitor, 1)}
    return {n: l for n, l in linhas.items() if any(l)}


def _cabecalho(linhas):
    """A primeira linha com cara de cabeçalho; um título solto acima da tabela não serve."""
    primeiras = list(linhas)[:10]
    cheias = {n: sum(map(bool, linhas[n])) for n in primeiras}
    maior = max(cheias.values())
    return next(n for n in primeiras if cheias[n] >= max(1, maior / 2))


def _blocos(aba, nome, oculta, linhas, primeiro):
    """Páginas (blocos de linhas) de uma aba."""
    fim_da_marca = " | oculta" if oculta else ""
    if not linhas:
        motivo = "só gráfico" if linhas is None else "vazia"
        return [Pagina(primeiro, rotulo=f"[aba {aba}: {nome} | {motivo}{fim_da_marca}]", trecho=(aba, 0, 0))]
    ultima, cab = max(linhas), _cabecalho(linhas)
    largura = max(map(len, linhas.values()))
    linhas = {n: l + [""] * (largura - len(l)) for n, l in linhas.items()}
    colunas = [c for c in range(largura) if any(l[c] for l in linhas.values())]
    celula = lambda t: t.replace("|", "\\|")
    linha_md = lambda n, l: f"| {n} | " + " | ".join(celula(l[c]) for c in colunas) + " |"
    topo = [linha_md("linha", linhas[cab]), "|" + "---|" * (len(colunas) + 1)]
    texto = lambda l: " | ".join(l[c] for c in colunas if l[c])
    paginas, vazio = [], None
    for ini in range(1, ultima + 1, LINHAS_POR_BLOCO):
        fim = min(ini + LINHAS_POR_BLOCO - 1, ultima)
        presentes = [n for n in range(ini, fim + 1) if n in linhas]
        if not presentes:           # trechos vazios seguidos ficam numa marca só
            if vazio:
                paginas.pop()
            vazio = vazio or ini
            paginas.append(Pagina(primeiro + len(paginas), trecho=(aba, vazio, fim),
                                  rotulo=f"[aba {aba}: {nome} | linhas {vazio}-{fim} | sem conteúdo{fim_da_marca}]"))
            continue
        vazio = None
        # o cabeçalho que já abre a aba não se repete como linha comum
        corpo = [n for n in presentes if not (n == cab == min(linhas))]
        paginas.append(Pagina(
            primeiro + len(paginas), trecho=(aba, ini, fim), rotulo=f"[aba {aba}: {nome} | linhas {ini}-{fim}{fim_da_marca}]",
            blocos=[Bloco("tabela", "\n".join(topo + [linha_md(n, linhas[n]) for n in corpo]))],
            indexar="\n".join(texto(linhas[n]) for n in presentes)))
    return paginas


def ler(caminho, opcoes, andamento=lambda feitas, total: None, cancelar=None):
    caminho, cancelar = Path(caminho), cancelar or threading.Event()
    office.verificar(caminho)
    extensao = caminho.suffix.lower()
    with office.pasta_temporaria() as pasta:
        if extensao == ".csv":
            abas = [(re.sub(r"[\[\]:]", " ", caminho.stem).strip(), False, _aba_csv(caminho))]
        else:
            arquivo = caminho if extensao == ".xlsx" else office.converter(caminho, "planilha", pasta, cancelar)[0]
            abas = list(_abas_xlsx(arquivo, cancelar))
    paginas, titulos, conferencia = [], [], []
    for i, (nome, oculta, linhas) in enumerate(abas, 1):
        nome = " ".join(nome.split())
        titulos.append((1, nome + (" (oculta)" if oculta else ""), len(paginas) + 1))
        conferencia.append((nome, max(linhas, default=0) if linhas else 0, len(linhas or ())))
        paginas += _blocos(i, nome, oculta, linhas, len(paginas) + 1)
        andamento(i, len(abas))
    return Documento("", paginas, len(abas), titulos, unidade="aba", abas=conferencia)
