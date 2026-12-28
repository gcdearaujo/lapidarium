"""Índice remissivo literal, feito só por regras, sem IA."""
import math
import re
import unicodedata
from collections import Counter, defaultdict

from .paginacao import intervalos

VAZIAS = set("""a à às ao aos o os as um uma uns umas de do da dos das d em no na nos nas num numa por pelo pela pelos pelas
para pra com sem sob sobre entre até após ante contra desde perante durante mediante conforme segundo e ou mas nem que se
porém contudo todavia entretanto portanto pois porque quando enquanto como embora caso logo assim também já não sim só apenas
muito muita muitos muitas mais menos tão tanto tanta quanto quanta onde aonde cujo cuja cujos cujas qual quais quem este esta
estes estas esse essa esses essas aquele aquela aqueles aquelas isto isso aquilo deste desta destes destas desse dessa desses
dessas neste nesta nestes nestas nesse nessa nesses nessas daquele daquela naquele naquela àquele àquela mesmo mesma mesmos
mesmas outro outra outros outras algum alguma alguns algumas nenhum nenhuma todo toda todos todas tudo nada cada qualquer
quaisquer ele ela eles elas eu nós vós você vocês me te lhe lhes nos vos seu sua seus suas meu minha nosso nossa dele dela
deles delas é são foi foram era eram ser sido sendo será serão seria seriam está estão estava estavam estar esteja seja sejam
fosse fossem há havia houve haver tem têm tinha tinham ter tendo teve tiveram terá pode podem podia poderia poderá podendo
deve devem devia deveria deverá fazer faz fez feito feita foi vai vão ir vem vêm dar deu dá dizer diz disse disso nisso disto
nisto dentre além aquém ainda então bem mal aqui ali lá agora antes depois sempre nunca aí ora quer seja ou seja the of and to
in is that for it as with was on are by this be at from or an which not""".split())
GENERICAS = set("""coisa parte partes forma formas modo modos vez vezes caso casos ponto pontos meio meios fim fins dia dias mês
meses ano anos hora horas item itens página páginas folha folhas fls art arts artigo artigos inciso parágrafo alínea nº n número
exemplo tipo tipos geral gerais seguinte seguintes presente presentes referido referida respectivo respectiva respectivos
respectivas dito dita grande grandes maior menor novo nova bom boa primeiro primeira segundo segunda terceiro terceira dois duas
três quatro cinco seis sete oito nove dez total sentido relação razão base texto documento janeiro fevereiro março abril maio
junho julho agosto setembro outubro novembro dezembro""".split())
PESO_ALTO = 4.0             # palavra única que merece a busca de páginas afins
LIGACAO = {"de", "da", "do", "das", "dos", "e"}

_NUM = r"\d[\d.]*(?:[º°ª])?(?:-[A-Z]\b)?"
_N = r"(?:\s*n[º°o.]{0,2})?\s*"
_DIPLOMA = (r"(?:\s*,?\s*(?:d[ao]s?)\s+((?:C[óo]digo(?:\s+(?:de|do|da|Processo|Defesa|Consumidor|Civil|Penal|Tribut[áa]rio|Nacional|"
            r"Tr[âa]nsito|Eleitoral|Brasileiro))+|Constitui[çc][ãa]o(?:\s+(?:da\s+Rep[úu]blica|Federal|Estadual))?|CPC|CPP|CP|CC|CF|CDC|CLT|CTN|CTB|ECA|"
            r"ADCT|Lei(?:\s+Complementar)?" + _N + r"\d[\d.]*(?:/\d{2,4})?)))?")
REFERENCIAS = [
    ("art. {}", re.compile(r"\b(?:arts?\.|artigos?)\s*(" + _NUM + r")(?:\s*,\s*(?:caput|§+\s*\d+[º°]?|incisos?\s+[IVXLC]+|[IVXLC]+|"
                           r"par[áa]grafo\s+[úu]nico|al[íi]nea\s+\S{1,4}))*" + _DIPLOMA, re.I)),
    ("{} {}", re.compile(r"\b(Lei Complementar|Lei Delegada|Decreto-Lei|Decreto|Lei|Medida Provis[óo]ria|Emenda Constitucional|Resolu[çc][ãa]o|"
                         r"Portaria|Instru[çc][ãa]o Normativa|Provimento)(?:\s+(?:Federal|Estadual|Municipal|[A-Z]{2,6}))?" + _N
                         + r"(\d[\d.]*(?:/\d{2,4})?)", re.I)),
    ("{} {}", re.compile(r"\b(S[úu]mula Vinculante|S[úu]mula|Tema(?: Repetitivo)?)" + _N + r"(\d[\d.]*)"
                         r"(?:\s*(?:,|\()?\s*(?:d[oa]\s+)?(STF|STJ|TST|TSE|TNU)\b)?", re.I)),
]
PALAVRA = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*|[.!?:;,()\[\]\"“”|/]|\n")


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.casefold()) if not unicodedata.combining(c))


def _raiz(p):
    """Reúne singular e plural: só serve de chave, nunca aparece."""
    p = p.lower()
    if len(p) > 3:
        for fim, novo in (("ões", "ão"), ("ães", "ão"), ("ãos", "ão"), ("ais", "al"), ("éis", "el"), ("óis", "ol"),
                          ("eis", "el"), ("uis", "ul"), ("ns", "m"), ("res", "r"), ("zes", "z"), ("ses", "s")):
            if p.endswith(fim):
                p = p[:-len(fim)] + novo
                break
        else:
            if p.endswith("s") and not p.endswith(("ss", "us", "is", "ês", "ás")):
                p = p[:-1]
    return sem_acento(p)


def _referencias(texto):
    for modelo, padrao in REFERENCIAS:
        for m in padrao.finditer(texto):
            g = [" ".join(x.split()).rstrip(".") if x else "" for x in m.groups()]
            if modelo.startswith("art"):
                termo = modelo.format(g[0]) + (f", {g[1]}" if g[1] else "")
            else:
                termo = modelo.format(g[0][0].upper() + g[0][1:].lower() if g[0].isupper() else g[0], g[1])
                if len(g) > 2 and g[2]:
                    termo += f" ({g[2].upper()})"
            chave = re.sub(r"\bn[º°o.]{0,2}\s*(?=\d)|[.\sº°ª,()]", "", sem_acento(termo))
            chave = re.sub(r"/(?:19|20)(\d\d)$", r"/\1", chave)
            yield chave, termo


def _termos(paginas):
    """Devolve {chave: [formas, páginas, ocorrências, tipo]}."""
    dados = {}

    def anotar(chave, forma, pagina, tipo):
        d = dados.setdefault(chave, [Counter(), set(), 0, tipo])
        d[0][forma] += 1
        d[1].add(pagina)
        d[2] += 1

    for numero, texto in paginas:
        for chave, termo in _referencias(texto):
            anotar(("ref", chave), termo, numero, "ref")
        toks = PALAVRA.findall(texto)
        bons = [t[0].isalpha() and len(t) > 1 for t in toks]
        i = 0
        while i < len(toks):        # nomes próprios: sequência de iniciais maiúsculas
            if bons[i] and toks[i][0].isupper() and not toks[i].isupper() and toks[i].lower() not in VAZIAS:
                j = i + 1
                while j < len(toks) and bons[j] and (toks[j][0].isupper() and toks[j].lower() not in VAZIAS
                                                     or toks[j].lower() in LIGACAO and j + 1 < len(toks) and bons[j + 1]
                                                     and toks[j + 1][0].isupper() and toks[j + 1].lower() not in VAZIAS):
                    j += 1
                inicio = i == 0 or toks[i - 1] in ".!?:\n\"“"
                if 2 <= j - i <= 7:
                    anotar(("nome", *map(sem_acento, toks[i:j])), " ".join(toks[i:j]), numero, "nome")
                elif j - i == 1 and not inicio and len(toks[i]) > 3 and toks[i].lower() not in GENERICAS:
                    anotar(("nome", sem_acento(toks[i])), toks[i], numero, "nome")
                i = j
            else:
                i += 1
        baixos = [t.lower() for t in toks]
        raizes = [_raiz(t) if b else "" for t, b in zip(toks, bons)]
        for i in range(len(toks)):
            if not bons[i] or baixos[i] in VAZIAS:
                continue
            for n in range(1, 5):
                j = i + n
                if j > len(toks) or not (bons[j - 1] or baixos[j - 1] in ("e", "a", "o", "à")):
                    break
                if baixos[j - 1] in VAZIAS or not bons[j - 1]:
                    continue
                if n == 1 and (baixos[i] in GENERICAS or len(baixos[i]) < 4):
                    continue
                if n > 1 and baixos[i] in GENERICAS and baixos[j - 1] in GENERICAS:
                    continue
                anotar(tuple(raizes[i:j]), " ".join(baixos[i:j]), numero, "expr")
    return dados


def montar(paginas, tamanho_texto, teto, remeter=intervalos, afins=None):
    """paginas: [(número, texto)]; teto: porcentagem do tamanho do texto.

    afins: função que recebe [(termo, páginas)] e devolve {termo: [páginas afins]}."""
    dados = _termos(paginas)
    total = max(1, len(paginas))
    nomes = {k[1:] for k, d in dados.items() if d[3] == "nome"}
    # expressão contida em outra maior, quase com a mesma frequência, é redundante
    contidas = defaultdict(int)
    for k, d in dados.items():
        if d[3] == "expr" and d[2] >= 2 and len(k) > 1:
            for n in range(1, len(k)):
                for i in range(len(k) - n + 1):
                    contidas[k[i:i + n]] = max(contidas[k[i:i + n]], d[2])
    candidatos = []
    for k, (formas, pgs, vezes, tipo) in dados.items():
        raridade = math.log(1 + total / len(pgs)) + 0.3
        if tipo == "ref":
            peso = 4 * raridade * (1 + math.log(vezes))
        elif tipo == "nome":
            if len(k) == 2 and vezes < 2:
                continue
            peso = 2.5 * raridade * (1 + math.log(vezes))
        else:
            if vezes < 2 or contidas[k] >= 0.8 * vezes or tuple(k) in nomes:
                continue
            if total >= 5 and len(k) == 1 and len(pgs) > 0.6 * total:
                continue        # presente em quase tudo: não ajuda a localizar
            peso = (0.6 if len(k) == 1 else 1.4) * raridade * (1 + math.log(vezes))
        forma = max(formas, key=lambda f: (formas[f], -len(f)))
        candidatos.append((peso, forma, f"{forma}: {remeter(pgs)}", pgs, tipo == "expr" and (len(k) > 1 or peso >= PESO_ALTO)))
    candidatos.sort(key=lambda c: (-c[0], c[2]))
    limite = tamanho_texto * teto / 100
    linhas = _escolher([c[2] for c in candidatos], limite)
    if afins:
        escolhidas = set(linhas)
        achados = afins([(c[1], c[3]) for c in candidatos if c[4] and c[2] in escolhidas])
        if achados:             # o teto abrange as remissões: a escolha é refeita com elas
            linhas = _escolher([c[2] + (f" (afins: {remeter(achados[c[1]])})" if c[4] and c[1] in achados else "")
                                for c in candidatos], limite)
    return sorted(linhas, key=lambda l: (sem_acento(l.split(": ")[0]), l))


def _escolher(candidatos, limite):
    """As linhas de maior peso que cabem no limite."""
    usado, linhas = len("## Índice remissivo\n\n"), []
    for linha in candidatos:
        if usado + len(linha) + 3 > limite:
            if limite - usado < 12:
                break
            continue
        linhas.append(linha)
        usado += len(linha) + 3      # "- " e a quebra de linha também contam
    return linhas
