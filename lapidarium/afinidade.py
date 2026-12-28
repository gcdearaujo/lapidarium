"""Páginas afins: assunto parecido, sem a palavra. Modelo local, sem rede e sem IA generativa.

Compara cada termo do índice com os trechos do documento, e nunca termos com termos."""
import hashlib
import logging
import os
import re
import threading

from . import caminhos
from .leitura import Cancelado

DESVIOS_MINIMOS = 2.3       # corte: quantos desvios-padrão acima da média do próprio termo
PAGINAS_POR_TERMO = 2
TERMOS = 60
TRECHO = 1200               # caracteres
TRECHOS_MINIMOS = 30
CONFERENCIA = {
    "model_qint8_avx512_vnni.onnx": "dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}
registro = logging.getLogger(__name__)
_trava, _modelo = threading.Lock(), []


def _carregar():
    with _trava:
        if not _modelo:
            import onnxruntime
            from tokenizers import Tokenizer, Truncation
            dados = {}
            for nome, esperado in CONFERENCIA.items():
                dados[nome] = (caminhos.MODELO / nome).read_bytes()
                if hashlib.sha256(dados[nome]).hexdigest() != esperado:
                    raise ValueError(f"{nome}: impressão digital diferente da esperada")
            opcoes = onnxruntime.SessionOptions()
            opcoes.intra_op_num_threads = max(1, (os.cpu_count() or 2) // 2)
            opcoes.log_severity_level = 3
            modelo, tokens = dados.values()
            tokenizador = Tokenizer.from_str(tokens.decode("utf-8")).compile()
            codificar = lambda t: list(tokenizador.encode(t, padding=None, truncation=Truncation(512)).ids)
            _modelo.extend((onnxruntime.InferenceSession(modelo, opcoes, providers=["CPUExecutionProvider"]), codificar))
        return _modelo


def _vetores(textos, cancelar):
    import numpy as np
    sessao, codificar = _carregar()
    codigos = [codificar(t) for t in textos]
    entradas = {e.name for e in sessao.get_inputs()}
    saida = [None] * len(textos)
    ordem = sorted(range(len(textos)), key=lambda i: len(codigos[i]))
    for k in range(0, len(ordem), 16):
        if cancelar.is_set():
            raise Cancelado
        lote = ordem[k:k + 16]
        maior = max(len(codigos[i]) for i in lote)
        ids = np.array([codigos[i] + [1] * (maior - len(codigos[i])) for i in lote], np.int64)     # 1: preenchimento
        mascara = np.array([[1] * len(codigos[i]) + [0] * (maior - len(codigos[i])) for i in lote], np.int64)
        tudo = {"input_ids": ids, "attention_mask": mascara, "token_type_ids": np.zeros_like(ids)}
        estados = sessao.run(None, {n: v for n, v in tudo.items() if n in entradas})[0]
        media = (estados * mascara[..., None]).sum(1) / mascara.sum(1, keepdims=True)
        media /= np.linalg.norm(media, axis=1, keepdims=True)
        for i, v in zip(lote, media):
            saida[i] = v
    return np.array(saida)


def trechos(paginas):
    """[(página, trecho)], sem atravessar páginas e sem partir palavras."""
    saida = []
    for numero, texto in paginas:
        atual = ""
        for parte in re.findall(r"\S+\s*", texto):
            if atual and len(atual) + len(parte) > TRECHO:
                saida.append((numero, atual.strip()))
                atual = ""
            atual += parte
        if atual.strip():
            saida.append((numero, atual.strip()))
    return saida


def procurar(paginas, termos, cancelar=None):
    """termos: [(termo, páginas em que aparece)]. Devolve {termo: [páginas afins]}; na falta do modelo, vazio."""
    cancelar = cancelar or threading.Event()
    partes, termos = trechos(paginas), termos[:TERMOS]
    if len(partes) < TRECHOS_MINIMOS or not termos:
        return {}
    try:
        textos = _vetores(["passage: " + t for _, t in partes], cancelar)
        consultas = _vetores(["query: " + t for t, _ in termos], cancelar)
    except Cancelado:
        raise
    except Exception as e:      # sem o modelo, a conversão segue só com o índice literal
        registro.warning("Páginas afins indisponíveis: %s", e)
        return {}
    semelhancas = consultas @ (textos - textos.mean(0)).T
    saida = {}
    for (termo, presentes), s in zip(termos, semelhancas):
        desvios = (s - s.mean()) / (s.std() or 1)
        achadas = []
        for i in desvios.argsort()[::-1]:
            if desvios[i] < DESVIOS_MINIMOS or len(achadas) == PAGINAS_POR_TERMO:
                break
            if partes[i][0] not in presentes and partes[i][0] not in achadas:
                achadas.append(partes[i][0])
        if achadas:
            saida[termo] = sorted(achadas)
    return saida
