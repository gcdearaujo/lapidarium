"""Marcas de página, numeração impressa e conferência final."""
import re
from collections import defaultdict

ROMANO = re.compile(r"m{0,3}(cm|cd|d?c{0,3})(xc|xl|l?x{0,3})(ix|iv|v?i{0,3})", re.I)
MARCA = re.compile(r"^\[p\. (\d+)(?: \| [^\]\n]*)?\]$", re.M)
ROTULO = re.compile(r"\b(?:p[áa]g(?:ina)?s?|fls?|folhas?|p)\b\.?\s*(?:n[º°o]?\.?\s*)?(\d{1,2}\.\d{3}|\d{1,5}|[ivxlcdm]+)\b", re.I)


class ErroPaginacao(Exception):
    pass


def romano(t):
    """Valor do numeral romano, ou 0."""
    if not t or not ROMANO.fullmatch(t) or not (t.islower() or t.isupper()):
        return 0
    v = [dict(i=1, v=5, x=10, l=50, c=100, d=500, m=1000)[c] for c in t.lower()]
    return sum(-a if a < b else a for a, b in zip(v, v[1:] + [0]))


def margens(pg):
    """Linhas do cabeçalho, do rodapé e da lateral da página: (zona, bloco)."""
    ls = [b for b in pg.blocos if b.tipo == "linha"]
    alto = sorted((b for b in ls if b.y1 < 0.13 * pg.altura), key=lambda b: b.y0)[:6]
    baixo = sorted((b for b in ls if b.y0 > 0.87 * pg.altura), key=lambda b: -b.y0)[:6]
    return [("alto", b) for b in alto] + [("baixo", b) for b in baixo] + \
        [("lateral", b) for b in pg.blocos if b.tipo == "lateral"]


def _candidatos(texto):
    t = texto.strip(" -–—|.·•[]()")
    achados = [m[1] for m in ROTULO.finditer(t)]
    for padrao in (r"^(\d{1,2}\.\d{3}|\d{1,5}|[ivxlcdmIVXLCDM]+)$", r"^(\d{1,5})(?=\s+[^\d\s])", r"(?<=[^\d\s]\s)(\d{1,5})$",
                   r"^([ivxlcdmIVXLCDM]+)(?=\s*[|–—-])", r"(?<=[|–—-]\s)([ivxlcdmIVXLCDM]+)$"):
        m = re.search(padrao, t)
        if m:
            achados.append(m[1])
    for a in dict.fromkeys(achados):
        if a[0].isdigit():
            yield "arabico", int(a.replace(".", "")), a
        elif romano(a):
            yield "romano", romano(a), a


def numerar(doc):
    """Aceita o número impresso só quando forma sequência com as páginas vizinhas; na dúvida, omite."""
    series = defaultdict(dict)
    for pg in doc.paginas:
        for zona, b in margens(pg):
            for tipo, valor, escrito in _candidatos(b.texto):
                series[zona, tipo, valor - pg.numero].setdefault(pg.numero, escrito)
    trechos = []
    for numeros in series.values():
        atual = []
        for n in [*sorted(numeros), 10 ** 9]:
            if atual and n - atual[-1] > 3:
                if len(atual) >= 3 and len(atual) > (atual[-1] - atual[0] + 1) / 2:
                    trechos.append({k: numeros[k] for k in atual})
                atual = []
            atual.append(n)
    propostas = defaultdict(list)
    for t in trechos:
        for n, escrito in t.items():
            propostas[n].append((len(t), escrito))
    for pg in doc.paginas:
        p = sorted(propostas.get(pg.numero, []), reverse=True)
        if p and not any(o[0] == p[0][0] and o[1] != p[0][1] for o in p[1:]):
            pg.impressa = p[0][1]


def marca(pg):
    if pg.branca:
        return f"[p. {pg.numero} | em branco]"
    return f"[p. {pg.numero} | impressa: {pg.impressa}]" if pg.impressa else f"[p. {pg.numero}]"


def conferir(texto, total):
    """As marcas têm de ir de 1 ao total, sem falta, repetição ou inversão."""
    marcas = [int(n) for n in MARCA.findall(texto)]
    if marcas != list(range(1, total + 1)):
        errada = next((i for i, n in enumerate(marcas, 1) if n != i), len(marcas) + 1)
        raise ErroPaginacao(f"A conferência da paginação falhou perto da página {min(errada, total)} "
                            f"(o arquivo tem {total}, foram marcadas {len(marcas)}). O resultado não foi gravado.")


def intervalos(numeros):
    """[12, 13, 14, 20] vira '12-14, 20'."""
    saida = []
    for n in sorted(set(numeros)):
        if saida and n == saida[-1][1] + 1:
            saida[-1][1] = n
        else:
            saida.append([n, n])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in saida)
