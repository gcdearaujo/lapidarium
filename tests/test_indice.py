from lapidarium import indice_literal


def test_ordem_intervalos_e_teto():
    verbos = {12: "brilha", 13: "reluz", 14: "encanta", 20: "impressiona"}
    frase = "A água marinha é rara. O zircão azul {}. O berilo dourado e a ágata listrada. "
    paginas = [(n, frase.format(verbos[n]) if n in verbos else "Outra anotação qualquer sobre ferramentas.") for n in range(1, 31)]
    linhas = indice_literal.montar(paginas, 100_000, 5)
    termos = [l.split(": ")[0] for l in linhas]
    assert termos == sorted(termos, key=indice_literal.sem_acento)
    assert "água marinha: 12-14, 20" in linhas
    assert termos.index("ágata listrada") < termos.index("berilo dourado") < termos.index("zircão azul")
    texto = sum(len(t) for _, t in paginas)
    for teto in (3, 5, 8):
        curto = indice_literal.montar(paginas, texto, teto)
        assert curto and len("## Índice remissivo\n\n") + sum(len(f"- {l}\n") for l in curto) <= texto * teto / 100
