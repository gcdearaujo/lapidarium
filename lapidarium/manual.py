"""Manual do Usuário: transforma os capítulos de `docs/manual/`, em Markdown simples, em HTML."""
import html
import re

from . import caminhos
from .indice_literal import sem_acento


def _ancora(titulo):
    return "m-" + re.sub(r"[^a-z0-9]+", "-", sem_acento(titulo)).strip("-")


def _corrido(t):
    partes = re.split(r"(`[^`]+`)", t)
    for i, p in enumerate(partes):
        if p.startswith("`") and len(p) > 2:
            partes[i] = f"<code>{html.escape(p[1:-1], False)}</code>"
            continue
        p = html.escape(p, False)
        p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
        p = re.sub(r"\[([^\]]+)\]\(#([^)]+)\)", lambda m: f'<a href="#{_ancora(m[2])}">{m[1]}</a>', p)
        partes[i] = re.sub(r"\[([^\]]+)\]\((https://[^)]+)\)", r'<a class="fora" href="\2">\1</a>', p)
    return "".join(partes)


def _figura(legenda, arquivo, base):
    if arquivo.endswith(".svg"):
        corpo = (caminhos.MANUAL / arquivo).read_text("utf-8")
    else:
        corpo = f'<img class="claro" src="{base}{arquivo}" alt="{html.escape(legenda)}">'
        escuro = arquivo.replace("-claro.", "-escuro.")
        if escuro != arquivo:
            corpo += f'<img class="escuro" src="{base}{escuro}" alt="{html.escape(legenda)}">'
        else:
            corpo = corpo.replace('class="claro" ', "")
    return f"<figure>{corpo}<figcaption>{_corrido(legenda)}</figcaption></figure>"


def _bloco(b, base):
    linhas = b.split("\n")
    if m := re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", b):
        return _figura(m[1], m[2], base)
    if b.startswith("|"):
        celulas = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", l.strip("|"))] for l in linhas if not re.fullmatch(r"[|\s:-]+", l)]
        fila = lambda l, t: "<tr>" + "".join(f"<{t}>{_corrido(c)}</{t}>" for c in l) + "</tr>"
        return f"<table><thead>{fila(celulas[0], 'th')}</thead><tbody>{''.join(fila(l, 'td') for l in celulas[1:])}</tbody></table>"
    if b.startswith("> "):
        return f"<blockquote>{_corrido(' '.join(l[2:] for l in linhas))}</blockquote>"
    for padrao, marca in ((r"- ", "ul"), (r"\d+\. ", "ol")):
        if re.match(padrao, b):
            itens = "".join("<li>" + _corrido(re.sub("^" + padrao, "", l)) + "</li>" for l in linhas)
            return f"<{marca}>{itens}</{marca}>"
    return f"<p>{_corrido(' '.join(linhas))}</p>"


def capitulos(base=""):
    """[{ancora, titulo, abertura, secoes: [{ancora, titulo, html}]}]; `base` é o endereço da pasta do manual."""
    saida = []
    for arquivo in sorted(caminhos.MANUAL.glob("[0-9][0-9]-*.md")):
        capitulo, codigo = None, []
        texto = arquivo.read_text("utf-8")

        def guardar(m):
            codigo.append(f"<pre>{html.escape(m[1], False)}</pre>")
            return f"\n\n\0{len(codigo) - 1}\n\n"
        for b in re.split(r"\n{2,}", re.sub(r"^```\n(.*?)\n```$", guardar, texto, flags=re.S | re.M).strip()):
            if b.startswith("# "):
                capitulo = {"ancora": _ancora(b[2:]), "titulo": b[2:], "abertura": "", "secoes": []}
                saida.append(capitulo)
            elif b.startswith("## "):
                capitulo["secoes"].append({"ancora": _ancora(b[3:]), "titulo": b[3:], "html": ""})
            else:
                parte = codigo[int(b[1:])] if b.startswith("\0") else _bloco(b, base)
                if capitulo["secoes"]:
                    capitulo["secoes"][-1]["html"] += parte
                else:
                    capitulo["abertura"] += parte
    return saida


def enderecos():
    """Endereços da internet citados no manual: só esses podem ser abertos a partir dele."""
    return {u for a in caminhos.MANUAL.glob("*.md") for u in re.findall(r"\]\((https://[^)]+)\)", a.read_text("utf-8"))}
