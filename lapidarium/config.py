"""Opções do programa: valores padrão, validação e gravação imediata."""
import json
import os
import threading
from pathlib import Path

from . import caminhos

# opção: (padrão, valores aceitos); None = texto livre
OPCOES = {
    "destino": ("pasta", ("pasta", "original")),
    "pasta_saida": ("", None),
    "se_existir": ("numerar", ("numerar", "sobrescrever")),
    "ocr": ("automatico", ("automatico", "todas")),
    "idioma": ("por", ("por", "por+eng")),
    "suprimir_repetidos": (True, (True, False)),
    "sumario": (True, (True, False)),
    "indice": (True, (True, False)),
    "indice_teto": (5, (3, 5, 8)),
    "afins": (True, (True, False)),
    "tema": ("sistema", ("claro", "escuro", "sistema")),
}
MAX_RECENTES = 10
_trava = threading.RLock()


def padroes():
    valores = {k: v[0] for k, v in OPCOES.items()}
    valores["pasta_saida"] = str(caminhos.saida_padrao())
    return valores


def _aceita(chave, valor):
    if chave not in OPCOES:
        return False
    aceitos = OPCOES[chave][1]
    if aceitos is None:
        return isinstance(valor, str) and Path(valor).is_absolute()
    return any(valor == a and type(valor) is type(a) for a in aceitos)


def _ler(arquivo, vazio):
    try:
        dados = json.loads(arquivo.read_text("utf-8"))
        return dados if isinstance(dados, type(vazio)) else vazio
    except (OSError, ValueError):
        return vazio


def _gravar(arquivo, dados):
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    provisorio = arquivo.with_suffix(".tmp")
    provisorio.write_text(json.dumps(dados, ensure_ascii=False, indent=1), "utf-8")
    os.replace(provisorio, arquivo)


def carregar():
    with _trava:
        valores = padroes()
        valores.update({k: v for k, v in _ler(caminhos.CONFIG, {}).items() if _aceita(k, v)})
        return valores


def alterar(chave, valor):
    with _trava:
        if not _aceita(chave, valor):
            raise ValueError("Opção inválida.")
        valores = carregar()
        valores[chave] = valor
        _gravar(caminhos.CONFIG, valores)
        return valores


def restaurar():
    with _trava:
        _gravar(caminhos.CONFIG, padroes())
        return padroes()


def recentes():
    with _trava:
        return [r for r in _ler(caminhos.RECENTES, []) if isinstance(r, dict) and r.get("saida")][:MAX_RECENTES]


def acrescentar_recente(registro):
    with _trava:
        lista = [r for r in recentes() if r["saida"] != registro["saida"]]
        _gravar(caminhos.RECENTES, [registro, *lista][:MAX_RECENTES])


def limpar_recentes():
    with _trava:
        _gravar(caminhos.RECENTES, [])
