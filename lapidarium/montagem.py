"""Monta o arquivo .md, confere a paginação e grava."""
import json
import os
import re
import uuid
from datetime import date
from pathlib import Path

from . import VERSAO, estrutura, indice_literal, paginacao, sumario
from .leitura import Cancelado, ErroLeitura, pdf

LEITORES = {".pdf": pdf.ler}
CONFIANCA_MINIMA = 70


def _corpo(doc):
    """Linhas do texto e a posição (a partir de 0) de cada página e de cada título."""
    saida, onde, por_pagina = [], {}, []
    for p in doc.paginas:
        onde[p.numero] = len(saida)
        saida += [paginacao.marca(p), ""]
        if p.sem_texto:
            saida += ["[sem texto legível]", ""]
        elif p.confianca is not None and p.confianca < CONFIANCA_MINIMA:
            saida += [f"[leitura duvidosa: confiança {int(p.confianca)}%]", ""]
        for aviso in p.avisos:
            saida += [aviso, ""]
        trecho = []
        for b in p.blocos:
            texto = b.texto
            if b.tipo == "titulo":
                onde[id(b)] = len(saida)
                texto = "#" * (b.nivel + 1) + " " + texto
            elif b.tipo != "tabela":        # o texto não pode se passar por marca nem por título
                texto = re.sub(r"^(?=#{1,6}\s|\[p\. |-{3,}$)", r"\\", texto)
            if b.tipo == "linha_tabela" and trecho and trecho[-1] == "linha_tabela":
                saida.pop()                 # linhas da mesma tabela ficam juntas
            saida += [*texto.split("\n"), ""]
            trecho.append(b.tipo)
        por_pagina.append((p.numero, "\n".join(b.texto for b in p.blocos)))
    return saida, onde, por_pagina


def montar(doc, nome_original, opcoes):
    """Devolve (texto do .md, resumo)."""
    titulos = estrutura.tratar(doc, opcoes["suprimir_repetidos"])
    corpo, onde, por_pagina = _corpo(doc)
    com_ocr = [p.numero for p in doc.paginas if p.ocr]
    duvidosas = [p.numero for p in doc.paginas if p.sem_texto or p.avisos
                 or p.confianca is not None and p.confianca < CONFIANCA_MINIMA]
    titulo = doc.titulo or next((t[1] for t in titulos if t[2] == 1), "") or Path(nome_original).stem
    lista = lambda ns: f"{len(ns)} ({paginacao.intervalos(ns)})" if ns else "0"
    texto = lambda t: json.dumps(t, ensure_ascii=False)
    topo = ["---", f"titulo: {texto(titulo)}", f"arquivo: {texto(nome_original)}", f"paginas: {doc.total}",
            f"paginas_com_ocr: {lista(com_ocr)}", f"paginas_de_leitura_duvidosa: {lista(duvidosas)}",
            f"data: {date.today().isoformat()}", f"gerado_por: Lapidarium {VERSAO}", "---", ""]

    indice = []
    if opcoes["indice"]:
        tamanho = sum(len(l) + 1 for l in corpo)
        indice = indice_literal.montar(por_pagina, tamanho, opcoes["indice_teto"])
    # o tamanho do que vem antes do texto é conhecido, e com ele a linha exata de cada título
    linhas_sumario = ["## Sumário", "", *[""] * max(1, len(titulos)), ""] if opcoes["sumario"] else []
    antes = len(topo) + 3 + len(linhas_sumario) + 2     # 3: "como ler"; 2: "## Texto"
    linha_de = lambda pagina, bloco: antes + 1 + onde[id(bloco) if bloco is not None else pagina]
    if opcoes["sumario"]:
        linhas_sumario = ["## Sumário", "", *sumario.montar(titulos, linha_de), ""]
    ler = ["Como ler: `[p. N]` marca o início da página N do arquivo original; \"impressa\" é o número escrito na própria página. Cite sempre a página N.",
           (f"O índice remissivo começa na linha {antes + len(corpo) + 1}, no fim deste arquivo, e remete às páginas N." if opcoes["indice"]
            else "Este arquivo foi gerado sem índice remissivo."), ""]
    linhas = [*topo, *ler, *linhas_sumario, "## Texto", "", *corpo]
    if opcoes["indice"]:
        linhas += ["## Índice remissivo", "", *([f"- {l}" for l in indice] or ["Nenhum termo selecionado."])]
    final = "\n".join(linhas).rstrip("\n") + "\n"

    paginacao.conferir(final, doc.total)
    conferidas = final.split("\n")
    for t in titulos:
        esperado = "#" if t[3] is not None else "[p. "
        if not conferidas[linha_de(t[2], t[3]) - 1].startswith(esperado):
            raise paginacao.ErroPaginacao("A conferência do sumário falhou. O resultado não foi gravado.")
    return final, {"paginas": doc.total, "ocr": len(com_ocr), "duvidosas": len(duvidosas),
                   "tokens": max(1, round(len(final) / 3.5))}


def gravar(texto, pasta, nome, sobrescrever=False):
    """Grava em arquivo temporário e só depois troca o nome. Nunca sobrescreve sem ordem."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    provisorio = pasta / f".{uuid.uuid4().hex}.tmp"
    try:
        provisorio.write_text(texto, "utf-8", newline="\n")
        destino, n = pasta / f"{nome}.md", 2
        if sobrescrever:
            os.replace(provisorio, destino)
            return destino
        while True:
            try:
                if not destino.exists():
                    os.rename(provisorio, destino)  # no Windows, falha se o nome já existir
                    return destino
            except FileExistsError:
                pass
            destino, n = pasta / f"{nome} ({n}).md", n + 1
    finally:
        provisorio.unlink(missing_ok=True)


def converter(caminho, opcoes, andamento, cancelar):
    """Do arquivo original ao .md gravado. Devolve (endereço, resumo)."""
    caminho = Path(caminho)
    leitor = LEITORES.get(caminho.suffix.lower())
    if not leitor:
        raise ErroLeitura("Formato não aceito nesta versão. Por enquanto, só PDF.")
    doc = leitor(caminho, opcoes, andamento, cancelar)
    texto, resumo = montar(doc, caminho.name, opcoes)
    if cancelar.is_set():
        raise Cancelado
    pasta = caminho.parent if opcoes["destino"] == "original" else opcoes["pasta_saida"]
    return gravar(texto, pasta, caminho.stem, opcoes["se_existir"] == "sobrescrever"), resumo
