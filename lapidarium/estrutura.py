"""Ordem de leitura, parágrafos, títulos, listas, notas, cabeçalhos e rodapés.

Nada aqui corrige, resume ou completa o texto: só reúne o que a página separou."""
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from statistics import median

from . import paginacao
from .leitura import Bloco

MARCADOR = re.compile(r"^(?:[•●▪◦‣■□○➢✓\uf0b7\uf0a7\uf0d8\uf02d]\s*|\(cid:\d+\)\s+)")   # (cid:N): símbolo sem nome na fonte
ALINEA = re.compile(r"^(?:\(?[a-z]{1,2}\)|[-–—*])\s")
ITEM = re.compile(r"^(?:[-–—]\s|\(?[a-z]{1,2}\)\s|\(?\d{1,3}\)\s|\d{1,3}(?:\.\d{1,3})*[.\-–]?\s+(?=[A-ZÀ-Ý\"“])"
                  r"|[IVXLC]{1,6}\s?[-–—.)]\s|(?:Art|§)\.?\s*\d+)")
NUMERACAO = re.compile(r"^(\d{1,2}(?:\.\d{1,2})*)\.?\s*[-–—]?\s+\D|^([IVXL]{1,6})\s?[-–—.]\s*\S")
FONTE_RARA = 0.2            # abaixo desta fração do texto, a fonte diferente é destaque
ENCLITICOS = {"se", "me", "te", "lhe", "lhes", "nos", "vos", "lo", "la", "los", "las", "no", "na", "nas", "o", "a", "os", "as"}


# ---------- da palavra à linha ----------

def filas(itens):
    """Agrupa os itens que estão na mesma altura, da esquerda para a direita."""
    if itens and all(p.linha for p in itens):
        return _filas_do_ocr(itens)
    saida = []
    for p in sorted(itens, key=lambda p: (p.y0 + p.y1) / 2):
        if p.tipo == "palavra":
            for f in reversed(saida[-2:]):
                base = max(f, key=lambda q: q.y1 - q.y0)
                comum = min(p.y1, base.y1) - max(p.y0, base.y0)
                if base.tipo == "palavra" and comum >= 0.5 * min(p.y1 - p.y0, base.y1 - base.y0):
                    f.append(p)
                    break
            else:
                saida.append([p])
        else:
            saida.append([p])
    for f in saida:
        f.sort(key=lambda p: p.x0)
    return saida


def _filas_do_ocr(itens):
    """Parte das linhas do Tesseract e só junta os pedaços vizinhos que estão na mesma altura. Na fotografia, em que as
    linhas saem curvas, comparar palavra com palavra na página inteira misturaria uma linha com a outra."""
    grupos = defaultdict(list)
    for p in itens:
        grupos[p.linha].append(p)
    pedacos = [sorted(g, key=lambda p: p.x0) for g in grupos.values()]
    meio = lambda p: (p.y0 + p.y1) / 2
    longas = [(meio(g[-1]) - meio(g[0])) / (g[-1].x0 - g[0].x0) for g in pedacos if g[-1].x0 - g[0].x0 > 150]
    queda = median(longas) if len(longas) >= 3 else 0       # o quanto as linhas descem, em média, da esquerda para a direita
    altura = lambda g: median(meio(p) - queda * p.x0 for p in g)
    saida = []
    for g in sorted(pedacos, key=altura):
        for f in reversed(saida):
            antes, depois = [p for p in f if p.x1 <= g[0].x0 + 2], [p for p in f if p.x0 >= g[-1].x1 - 2]
            if len(antes) + len(depois) < len(f):
                continue
            pares = [(p, g[0]) for p in antes[-1:]] + [(g[-1], p) for p in depois[:1]]
            if all(min(a.y1, b.y1 - queda * (b.x0 - a.x1)) - max(a.y0, b.y0 - queda * (b.x0 - a.x1))
                   >= 0.5 * min(a.y1 - a.y0, b.y1 - b.y0) for a, b in pares):
                f.extend(g)
                f.sort(key=lambda p: p.x0)
                break
        else:
            saida.append(g)
    return sorted(saida, key=altura)


def _celulas(f):
    """Divide a fila nos vãos grandes, que separam as colunas de uma tabela."""
    partes = [[f[0]]]
    for a, b in zip(f, f[1:]):
        if b.x0 - a.x1 > 1.5 * max(a.tamanho, b.tamanho):
            partes.append([])
        partes[-1].append(b)
    return partes


def _tabela_sem_moldura(fs):
    """Posições das filas que formam tabela: ao menos três, próximas, com as colunas alinhadas entre si."""
    celulas = {}
    for i, f in enumerate(fs):
        if f[0].tipo == "palavra":
            c = _celulas(f)
            marcador = len(c) == 2 and len(c[0]) == 1 and re.fullmatch(r"\W|\(?\w{1,4}[.)–-]", c[0][0].texto)
            if len(c) > 1 and not marcador:
                celulas[i] = c

    def alinhadas(a, b):
        # começo, fim ou meio na mesma posição
        lugares = lambda c: [(x[0].x0, x[-1].x1, (x[0].x0 + x[-1].x1) / 2) for x in c[1:]]
        folga, de_b = 0.35 * a[0][0].tamanho, lugares(b)
        iguais = sum(any(abs(p - q) <= folga for y in de_b for p, q in zip(x, y)) for x in lugares(a))
        return iguais >= (1 if justificada(a) or justificada(b) else 0.6) * min(len(a) - 1, len(b) - 1)

    def justificada(c):         # no texto justificado, por mais largos que sejam, os vãos da linha são iguais
        vaos = [y[0].x0 - x[-1].x1 for x, y in zip(c, c[1:])]
        return len(vaos) > 2 and max(vaos) - min(vaos) <= 0.2 * c[0][0].tamanho
    achadas, corrente = set(), []
    for i in celulas:
        # entre duas linhas da tabela pode haver a continuação de uma célula
        if corrente and i - corrente[-1] <= 3 and alinhadas(celulas[corrente[-1]], celulas[i]):
            corrente.append(i)
        else:
            corrente = [i]
        if len(corrente) >= 3:
            achadas.update(j for j in range(corrente[0], i + 1) if fs[j][0].tipo == "palavra")
    return achadas


def _corrido(fs):
    """Texto corrido tem várias palavras seguidas; na tabela sem moldura e na ficha, um vão grande separa cada uma ou duas.
    Dividir a tabela em colunas separaria a data do valor."""
    return sum(len(p.texto.split()) for f in fs for p in f) >= 3.5 * sum(len(_celulas(f)) for f in fs)


def _colunas(fs):
    """Procura uma calha vertical livre. Devolve (primeira fila, última + 1, posição) ou None."""
    if len(fs) < 8:
        return None
    esq = min(p.x0 for f in fs for p in f)
    dir_ = max(p.x1 for f in fs for p in f)
    largura = dir_ - esq
    if largura < 150:
        return None
    vaos = [[(-1e9, f[0].x0)] + [(a.x1, b.x0) for a, b in zip(f, f[1:]) if b.x0 - a.x1 >= 8] + [(f[-1].x1, 1e9)]
            for f in fs]
    melhor = None
    x = esq + 0.25 * largura
    while x <= esq + 0.75 * largura:
        livres = [any(a <= x - 4 and x + 4 <= b for a, b in v) for v in vaos]
        i = 0
        while i < len(fs):
            if not livres[i]:
                i += 1
                continue
            j = i
            while j < len(fs) and livres[j]:
                j += 1
            if j - i >= 5 and (melhor is None or j - i > melhor[1] - melhor[0]):
                e = [[p for p in f if p.x1 <= x] for f in fs[i:j]]
                d = [[p for p in f if p.x0 >= x] for f in fs[i:j]]
                e, d = [f for f in e if f], [f for f in d if f]
                if len(e) >= 5 and len(d) >= 5:
                    cheia = (median(f[-1].x1 - f[0].x0 for f in e) >= 0.6 * (x - min(f[0].x0 for f in e))
                             and median(f[-1].x1 - f[0].x0 for f in d) >= 0.6 * (max(f[-1].x1 for f in d) - x))
                    topo, fundo = max(e[0][0].y0, d[0][0].y0), min(e[-1][0].y1, d[-1][0].y1)
                    menor = min(e[-1][0].y1 - e[0][0].y0, d[-1][0].y1 - d[0][0].y0)
                    if cheia and _corrido(e) and _corrido(d) and fundo - topo >= 0.5 * menor:
                        melhor = (i, j, x)
            i = j
        x += 4
    if not melhor:
        return None
    i, j, x = melhor
    passo = median(max(1, b[0].y0 - a[0].y0) for a, b in zip(fs[i:j], fs[i + 1:j]))
    um_lado = lambda f: f[-1].x1 <= x or f[0].x0 >= x
    while j - i > 8 and um_lado(fs[j - 1]) and fs[j - 1][0].y0 - fs[j - 2][0].y0 > 1.8 * max(passo, fs[j - 1][0].tamanho):
        j -= 1                  # linha solta abaixo das colunas (número da página, por exemplo)
    while j - i > 8 and fs[i + 1][0].y0 - fs[i][0].y0 > 1.8 * max(passo, fs[i][0].tamanho):
        i += 1
    return i, j, x


def _ordenar(itens):
    if not itens:
        return []
    fs = filas(itens)
    c = _colunas(fs)
    if c:
        i, j, x = c
        plano = lambda parte: [p for f in parte for p in f]
        meio = plano(fs[i:j])
        return (_ordenar(plano(fs[:i])) + _ordenar([p for p in meio if p.x1 <= x])
                + _ordenar([p for p in meio if p.x0 >= x]) + _ordenar(plano(fs[j:])))
    x0s, x1s = sorted(f[0].x0 for f in fs), sorted(f[-1].x1 for f in fs)
    regiao = (x0s[len(x0s) // 10], x1s[-1 - len(x1s) // 10])
    tabela = _tabela_sem_moldura(fs)
    saida = []
    for i, f in enumerate(fs):
        letras = sum(len(p.texto) for p in f)
        tam = next(p.tamanho for p in sorted(f, key=lambda p: -len(p.texto)))
        fontes = Counter()
        for p in f:
            fontes[p.fonte] += len(p.texto)
        tipo = "linha_tabela" if i in tabela else "linha" if f[0].tipo == "palavra" else f[0].tipo
        texto = ("   " if i in tabela else " ").join(" ".join(p.texto for p in c) for c in _celulas(f))
        saida.append(Bloco(tipo, texto,
                           f[0].x0, min(p.y0 for p in f), f[-1].x1, max(p.y1 for p in f), tam,
                           sum(len(p.texto) for p in f if p.negrito) > letras / 2, regiao=regiao,
                           fonte=fontes.most_common(1)[0][0], palavras=f))
    return saida


def linhas(palavras, laterais=()):
    """Usada pelos leitores: transforma palavras com posição em linhas na ordem de leitura."""
    saida = _ordenar(palavras)
    for l in laterais:
        saida.append(Bloco("lateral", " ".join(p.texto for p in l), min(p.x0 for p in l), min(p.y0 for p in l),
                           max(p.x1 for p in l), max(p.y1 for p in l), l[0].tamanho))
    return saida


# ---------- cabeçalhos e rodapés ----------

def _chave(texto):
    t = re.sub(r"\d+", "#", " ".join(texto.lower().split()))
    return " ".join("#" if paginacao.romano(p) else p for p in t.split())


def suprimir_repetidos(doc):
    """Retira a linha que se repete, na mesma posição, na maior parte das páginas."""
    cheias = [p for p in doc.paginas if p.blocos]
    grupos = defaultdict(list)
    for pg in cheias:
        for zona, b in paginacao.margens(pg):
            grupos[zona, _chave(b.texto)].append((pg, b))
    metade = {None: len(cheias), 0: sum(p.numero % 2 == 0 for p in cheias), 1: sum(p.numero % 2 for p in cheias)}
    lugar = lambda zona, b: b.x0 if zona == "lateral" else b.y0

    # a leitura por OCR varia um pouco: a linha quase igual acompanha o grupo dominante
    fortes = [k for k, v in grupos.items() if len(v) >= max(3, 0.3 * len(cheias))]
    for k in [k for k, v in grupos.items() if len(v) < 3]:
        for f in fortes:
            if f[0] == k[0] and len(k[1]) > 7 and abs(len(f[1]) - len(k[1])) <= 4 \
                    and SequenceMatcher(None, f[1], k[1]).ratio() >= 0.87:
                grupos[f] += grupos.pop(k)
                break

    for (zona, chave), ocorrencias in grupos.items():
        meio = median(lugar(zona, b) for _, b in ocorrencias)
        ocorrencias = [(p, b) for p, b in ocorrencias if abs(lugar(zona, b) - meio) <= 12]
        quais = {p.numero for p, _ in ocorrencias}
        por_lado = {None: len(quais), 0: sum(n % 2 == 0 for n in quais), 1: sum(n % 2 for n in quais)}
        if not any(por_lado[l] >= 3 and por_lado[l] > metade[l] / 2 for l in metade):
            continue
        iguais = Counter(b.texto for _, b in ocorrencias)
        for p, b in ocorrencias:
            # número que muda de página para página só sai se já estiver na marca
            numeros = re.findall(r"\w+", b.texto.lower())
            if "#" in chave and iguais[b.texto] <= len(ocorrencias) / 2 and \
                    not (p.impressa and p.impressa.lower() in numeros):
                continue
            p.blocos = [o for o in p.blocos if o is not b]


# ---------- da linha ao parágrafo ----------

def _maiusculas(t):
    letras = [c for c in t if c.isalpha()]
    return len(letras) >= 3 and all(c.isupper() for c in letras if c not in "ºª")


def _centrada(l):
    a, b = l.regiao
    return l.x0 > a + 0.05 * (b - a) and abs((l.x0 + l.x1) - (a + b)) < 0.08 * (b - a)


def _novo_paragrafo(bloco, p, l, passo, folga):
    if l.tipo != "linha" or p.tipo != "linha":
        return True
    segue = p.texto[-1] not in ".!?:;" and l.texto[0].islower()
    if l.regiao != p.regiao:    # virada de coluna
        return not segue
    a, b = l.regiao
    larg = max(1, b - a)
    if l.y0 < p.y0 or l.y0 - p.y0 > 1.45 * passo:
        return True
    if abs(l.tamanho - p.tamanho) > folga * max(l.tamanho, p.tamanho):
        return True
    if MARCADOR.match(l.texto) or ALINEA.match(l.texto) or (ITEM.match(l.texto) and not segue):
        return True
    if _maiusculas(l.texto) and not _maiusculas(p.texto) and p.texto[-1] in ".!?:;" and l.x1 < b - 0.15 * larg:
        return True             # título em maiúsculas logo abaixo do fim de um parágrafo
    if _centrada(l) and _centrada(p) and l.negrito == p.negrito and _maiusculas(l.texto) == _maiusculas(p.texto):
        return False
    curta = p.x1 < b - 0.15 * larg
    if curta and (p.texto[-1] in ".!?:;" or p.x1 < b - 0.35 * larg and not segue):
        return True
    if curta and (p.negrito != l.negrito or _maiusculas(p.texto) and not _maiusculas(l.texto)):
        return True
    item = MARCADOR.match(bloco[0].texto) or ITEM.match(bloco[0].texto)
    recuo = l.x0 - p.x0 > max(8, 0.02 * larg) and p.x0 <= a + 5
    return recuo and not item and not segue


def _emendar(a, b, vocabulario):
    """Junta duas linhas; a palavra partida por hífen volta a ser inteira."""
    if a.endswith("\u00ad"):
        return a[:-1] + b
    m = re.search(r"([^\W\d_]+)-$", a)
    n = re.match(r"[^\W\d_]+", b)
    if not (m and n and b[0].islower()):
        return a + ("" if a.endswith("-") and n else " ") + b
    ini, fim = m[1].lower(), n[0].lower()
    if ini + fim in vocabulario:
        return a[:-1] + b
    if f"{ini}-{fim}" in vocabulario or (fim in ENCLITICOS and re.search(r"[rmáéêíóôu]$", ini) and len(ini) > 2):
        return a + b
    return a[:-1] + b


def _vocabulario(doc):
    v = set()
    for p in doc.paginas:
        for b in p.blocos:
            palavras = re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)*", b.texto.lower())
            if b.texto.endswith("-") and palavras:
                palavras.pop()
            v.update(palavras)
    return v


def _corpo(ls):
    c = Counter()
    for l in ls:
        c[round(l.tamanho * 2) / 2] += len(l.texto)
    return c.most_common(1)[0][0] if c else 0


def _paragrafos(pg, vocabulario, corpo):
    ls = pg.blocos
    folga = 0.4 if pg.ocr else 0.12
    comuns = [l for l in ls if l.tipo == "linha"]
    passos = [b.y0 - a.y0 for a, b in zip(comuns, comuns[1:])
              if a.regiao == b.regiao and 0.8 * b.tamanho < b.y0 - a.y0 < 2.7 * b.tamanho]
    passo = median(passos) if passos else 1.3 * (comuns[0].tamanho if comuns else 12)
    grupos = []
    for l in ls:
        if grupos and not _novo_paragrafo(grupos[-1], grupos[-1][-1], l, passo, folga):
            grupos[-1].append(l)
        else:
            grupos.append([l])
    saida = []
    for g in grupos:
        texto = g[0].texto
        for l in g[1:]:
            texto = _emendar(texto, l.texto, vocabulario)
        p = g[0]
        tipo = {"linha": "paragrafo", "lateral": "paragrafo"}.get(p.tipo, p.tipo)
        if tipo == "paragrafo":
            if MARCADOR.match(texto):
                tipo, texto = "item", "- " + MARCADOR.sub("", texto)
            elif not pg.ocr and p.tipo == "linha" and p.tamanho < 0.88 * corpo and p.y0 > pg.altura / 2 \
                    and re.match(r"^(\d{1,3}|\*+)\s*\S", texto):
                tipo = "nota"
            elif ITEM.match(texto):
                tipo = "item"
        saida.append(Bloco(tipo, texto, min(l.x0 for l in g), p.y0, max(l.x1 for l in g), g[-1].y1, p.tamanho,
                           all(l.negrito for l in g), regiao=p.regiao))
        saida[-1].linhas = len(g)
        saida[-1].lateral = p.tipo == "lateral"
    pg.blocos = saida


def _virada(doc, vocabulario):
    """A palavra partida na virada fica inteira na página em que começou."""
    corrido = lambda b: b.tipo in ("paragrafo", "item") and not b.lateral
    for a, b in zip(doc.paginas, doc.paginas[1:]):
        fim = next((x for x in reversed(a.blocos) if corrido(x)), None)
        ini = b.blocos[0] if b.blocos and corrido(b.blocos[0]) else None
        if not fim or not ini or not re.search(r"[^\W\d_][-\u00ad]$", fim.texto) or not ini.texto[0].islower():
            continue
        palavra, _, resto = ini.texto.partition(" ")
        fim.texto = _emendar(fim.texto, palavra, vocabulario)
        ini.texto = resto
        if not resto:
            b.blocos.remove(ini)


# ---------- títulos ----------

def _fontes_de_destaque(doc):
    """Fonte rara no documento conta como negrito, mesmo quando o PDF esconde o nome dela."""
    por_pagina = {}
    for p in doc.paginas:
        c = por_pagina[p.numero] = Counter()
        for b in p.blocos:
            if b.fonte:
                c[b.fonte] += len(b.texto)
    geral = sum(por_pagina.values(), Counter())
    if len(geral) < 2:
        return
    predominante, total = geral.most_common(1)[0][0], sum(geral.values())
    raras = {f for f, n in geral.items() if f != predominante and n < FONTE_RARA * total}
    for p in doc.paginas:
        c = por_pagina[p.numero]
        # página inteira de outra origem, com fonte própria: ali essa fonte é o texto comum
        comum = c.most_common(1)[0][0] if sum(c.values()) >= 300 else ""
        for b in p.blocos:
            if b.tipo == "linha" and b.fonte in raras and b.fonte != comum:
                b.negrito = True


def _capa(doc):
    """Primeira página só com linhas soltas, sem texto corrido."""
    p = doc.paginas[0]
    return len(doc.paginas) > 1 and 0 < len(p.blocos) <= 20 and \
        not any(len(b.texto) > 200 or len(b.texto) > 80 and b.texto[-1] == "." for b in p.blocos)


def _em_quadro(pg):
    """Linhas em maiúsculas que são assinaturas, listas de nomes ou endereços, e não títulos."""
    saida, grupo = set(), []
    for b in [*pg.blocos, None]:
        if b and _maiusculas(b.texto) and len(b.texto) <= 60 * b.linhas:
            grupo.append(b)
            continue
        if sum(g.linhas for g in grupo) >= 3:
            saida.update(map(id, grupo))
        grupo = []
    for a, b in zip(pg.blocos, pg.blocos[1:]):
        if "____" in a.texto:       # traço da assinatura
            saida.add(id(b))
    return saida


def _titulos(doc, corpo):
    """Devolve [(nível, título, página, bloco ou None)]."""
    simples = lambda t: re.sub(r"\W+", "", t).lower()
    if len(doc.marcadores) >= 2 or doc.marcadores and doc.unidade != "p.":
        saida, usados = [], set()
        for nivel, titulo, n in doc.marcadores:
            alvo = simples(titulo)
            bloco = next((b for b in doc.paginas[n - 1].blocos
                          if alvo and simples(b.texto) == alvo and id(b) not in usados), None)
            if bloco:
                usados.add(id(bloco))
                bloco.tipo, bloco.nivel = "titulo", min(nivel, 5)
            saida.append((nivel, titulo, n, bloco))
        return saida
    todos = [(p, b) for p in doc.paginas for b in p.blocos]
    letras = sum(len(b.texto) for _, b in todos) or 1
    negrito_raro = sum(len(b.texto) for _, b in todos if b.negrito) < 0.4 * letras
    achados, quadros = [], {id_ for p in doc.paginas for id_ in _em_quadro(p)}
    capa = _capa(doc)
    for p, b in todos:
        t = b.texto
        if capa and p.numero == 1 and achados:
            continue
        if b.tipo not in ("paragrafo", "item") or b.lateral or len(t) > 200 or b.linhas > 3 \
                or t[-1] in ".;,:" or t.startswith("- ") or sum(c.isalpha() for c in t) < 3 \
                or sum(c.isdigit() for c in t) > sum(c.isalpha() for c in t):
            continue
        num, caixa = NUMERACAO.match(t), _maiusculas(t)
        grande = b.tamanho / corpo if corpo and not p.ocr else 1
        if grande < 1.15 and id(b) in quadros:
            continue
        if grande >= 1.15 or (len(t) <= 120 and caixa and num) \
                or (len(t) <= 100 and caixa and sum(c.isalpha() for c in t) >= 4) \
                or (negrito_raro and b.negrito and len(t) <= 120 and (num or caixa or t[0].isupper())):
            achados.append((p, b, round(b.tamanho) if grande >= 1.15 else 0, num))
    tamanhos = sorted({a[2] for a in achados if a[2]}, reverse=True)
    saida = []
    for p, b, tam, num in achados:
        if tam:
            nivel = min(tamanhos.index(tam) + 1, 3)
        else:
            nivel = min(len(tamanhos), 3) + 1 + (num[1].count(".") if num and num[1] else 0)
        b.tipo, b.nivel = "titulo", min(nivel, 5)
        saida.append((b.nivel, b.texto, p.numero, b))
    return saida


def tratar(doc, suprimir=True):
    """Transforma as linhas do leitor em blocos finais. Devolve os títulos para o sumário."""
    if doc.unidade == "aba":    # a planilha já vem pronta do leitor
        return [(nivel, titulo, n, None) for nivel, titulo, n in doc.marcadores]
    if doc.unidade == "p.":
        paginacao.numerar(doc)  # antes da supressão: o número está no cabeçalho ou no rodapé
    if suprimir:
        suprimir_repetidos(doc)
    _fontes_de_destaque(doc)
    vocabulario = _vocabulario(doc)
    nativas = [l for p in doc.paginas if not p.ocr for l in p.blocos if l.tipo == "linha"]
    corpo = _corpo(nativas)
    for p in doc.paginas:
        _paragrafos(p, vocabulario, corpo)
    _virada(doc, vocabulario)
    return _titulos(doc, corpo)
