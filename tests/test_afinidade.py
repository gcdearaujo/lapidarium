import pytest

from lapidarium import afinidade, caminhos, indice_literal

ASSUNTOS = [
    "O padeiro mistura a farinha com água e deixa a massa descansar perto do forno número {}.",
    "A equipe de futebol treinou passes curtos e chutes a gol durante a manhã, na semana {}.",
    "O jardineiro podou as roseiras e regou a horta de tomates no canteiro {}.",
    "O barco saiu do porto ao amanhecer e lançou as redes no ponto de pesca {}.",
    "A orquestra ensaiou a sinfonia com os violinos afinados, no ensaio {}.",
    "O trem partiu da estação com os vagões cheios de minério, na viagem {}.",
]


def _paginas():
    paginas = [(n, ASSUNTOS[n % 6].format(n)) for n in range(1, 91)]
    for n in (5, 9):
        paginas[n - 1] = (n, ASSUNTOS[n % 6].format(n) + (" A dívida bancária ficou para depois. " if n == 5 else " Falou-se da dívida bancária. ") + ASSUNTOS[(n + 1) % 6].format(n))
    paginas[29] = (30, "O cliente deve três parcelas do empréstimo ao banco, com juros e multa por atraso no pagamento.")
    return paginas


@pytest.mark.skipif(not (caminhos.MODELO / "tokenizer.json").is_file(), reason="sem o modelo")
def test_pagina_afim_indicada_e_assunto_alheio_nao():
    afins = lambda termos: afinidade.procurar(_paginas(), termos)
    achados = afins([("dívida bancária", {5, 9})])
    assert achados == {"dívida bancária": [30]}
    linhas = indice_literal.montar(_paginas(), 100_000, 5, afins=afins)
    assert "dívida bancária: 5, 9 (afins: 30)" in linhas


def test_sem_modelo_a_conversao_segue(monkeypatch, tmp_path):
    monkeypatch.setattr(caminhos, "MODELO", tmp_path)
    monkeypatch.setattr(afinidade, "_modelo", [])
    assert afinidade.procurar(_paginas(), [("dívida bancária", {5, 9})]) == {}
    for nome in afinidade.CONFERENCIA:
        (tmp_path / nome).write_bytes(b"outro arquivo")
    assert afinidade.procurar(_paginas(), [("dívida bancária", {5, 9})]) == {}
