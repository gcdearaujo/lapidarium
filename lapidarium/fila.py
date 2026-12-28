"""Fila de conversão: um arquivo por vez, com andamento e cancelamento."""
import itertools
import logging
import threading
import traceback
from datetime import datetime
from pathlib import Path

from . import config, montagem
from .leitura import Cancelado, ErroLeitura
from .paginacao import ErroPaginacao

registro = logging.getLogger(__name__)


def onde(erro):
    """Código curto do erro, sem nada do documento: o tipo, o arquivo do programa e a linha."""
    ponto = traceback.extract_tb(erro.__traceback__)[-1]
    return f"{type(erro).__name__}, {Path(ponto.filename).name}, {ponto.lineno}"


class Fila:
    def __init__(self):
        self._itens, self._ids = [], itertools.count(1)
        self._aviso = threading.Condition()
        threading.Thread(target=self._trabalhar, daemon=True).start()

    def adicionar(self, caminhos):
        with self._aviso:
            ativos = {i["caminho"] for i in self._itens if i["estado"] in ("aguardando", "convertendo")}
            for c in caminhos:
                if str(c) in ativos:
                    continue
                self._itens.append({"id": next(self._ids), "caminho": str(c), "nome": Path(c).name, "estado": "aguardando",
                                    "pagina": 0, "total": 0, "mensagem": "", "saida": "", "resumo": None,
                                    "cancelar": threading.Event()})
            self._aviso.notify()

    def cancelar(self, ident):
        with self._aviso:
            for i in self._itens:
                if i["id"] == ident and i["estado"] in ("aguardando", "convertendo"):
                    i["cancelar"].set()
                    if i["estado"] == "aguardando":
                        i["estado"] = "cancelado"

    def cancelar_tudo(self):
        for i in list(self._itens):
            self.cancelar(i["id"])

    def limpar(self):
        """Tira da lista o que já terminou."""
        with self._aviso:
            self._itens = [i for i in self._itens if i["estado"] in ("aguardando", "convertendo")]

    def estado(self):
        with self._aviso:
            return [{k: v for k, v in i.items() if k not in ("cancelar", "caminho")} for i in self._itens]

    def _trabalhar(self):
        while True:
            with self._aviso:
                while not (item := next((i for i in self._itens if i["estado"] == "aguardando"), None)):
                    self._aviso.wait()
                item["estado"] = "convertendo"
            fim = {"estado": "erro"}
            try:
                destino, resumo = montagem.converter(
                    item["caminho"], config.carregar(),
                    lambda feitas, total: item.update(pagina=feitas, total=total), item["cancelar"])
                fim = {"estado": "pronto", "saida": str(destino), "resumo": resumo}
                config.acrescentar_recente({"nome": item["nome"], "saida": str(destino), "paginas": resumo["paginas"], "unidade": resumo["unidade"],
                                            "quando": datetime.now().isoformat(timespec="minutes")})
            except Cancelado:
                fim = {"estado": "cancelado"}
            except (ErroLeitura, ErroPaginacao) as e:
                fim["mensagem"] = str(e)
            except PermissionError:
                fim["mensagem"] = "Sem permissão para ler o arquivo ou gravar na pasta de saída."
            except OSError as e:
                if fim["estado"] != "pronto":
                    fim["mensagem"] = f"Não foi possível ler ou gravar o arquivo ({e.strerror or 'erro de disco'})."
            except Exception as e:
                registro.exception("Falha inesperada na conversão")
                fim["mensagem"] = f"Ocorreu um erro inesperado neste arquivo (código: {onde(e)}). Os demais continuam."
            with self._aviso:
                item.update(fim)
