"""Sumário: título, página e linha do arquivo .md em que começa."""


def montar(titulos, linha_de, onde=lambda pagina: f"p. {pagina}"):
    """titulos: [(nível, título, página, bloco)]; linha_de(página, bloco) devolve a linha no .md."""
    if not titulos:
        return ["Nenhum título identificado neste documento."]
    menor = min(t[0] for t in titulos)
    return ["  " * min(nivel - menor, 5) + f"- {' '.join(titulo.split())} ({onde(pagina)}, linha {linha_de(pagina, bloco)})"
            for nivel, titulo, pagina, bloco in titulos]
