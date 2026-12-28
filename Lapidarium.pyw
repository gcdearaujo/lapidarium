"""Abre o Lapidarium."""
from lapidarium.app import abrir, mensagem
from lapidarium.fila import onde

if __name__ == "__main__":
    try:
        abrir()
    except Exception as e:
        mensagem(f"O Lapidarium não pôde ser aberto.\n\nPara avisar do problema, informe este código: {onde(e)}")
