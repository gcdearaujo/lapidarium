"""Estrutura intermediária comum a todos os formatos.

Todo leitor devolve um Documento: lista de páginas; em cada uma, blocos com tipo,
texto, posição (em pontos, a partir do alto da página) e tamanho de letra."""
from dataclasses import dataclass, field

# Tipos que saem do leitor: "linha", "linha_tabela", "tabela" e "lateral".
# Tipos que a estrutura.py produz: "paragrafo", "titulo", "item", "nota", "linha_tabela" e "tabela".


@dataclass
class Bloco:
    tipo: str
    texto: str
    x0: float = 0
    y0: float = 0
    x1: float = 0
    y1: float = 0
    tamanho: float = 0
    negrito: bool = False
    nivel: int = 0
    regiao: tuple = (0, 0)      # margens da coluna a que a linha pertence
    fonte: str = ""
    palavras: list = field(default_factory=list, repr=False, compare=False)     # só nas linhas que saem do leitor


@dataclass
class Palavra:
    texto: str
    x0: float
    y0: float
    x1: float
    y1: float
    tamanho: float
    negrito: bool = False
    tipo: str = "palavra"       # ou "tabela"/"linha_tabela": item que não se divide
    fonte: str = ""
    linha: int = 0              # no OCR, a linha que o Tesseract reconheceu (de 1 em diante)


@dataclass
class Pagina:
    numero: int                 # posição no arquivo, a partir de 1
    largura: float = 0
    altura: float = 0
    blocos: list = field(default_factory=list)
    branca: bool = False
    ocr: bool = False
    confianca: float | None = None   # média do OCR, de 0 a 100
    sem_texto: bool = False
    avisos: list = field(default_factory=list)
    impressa: str = ""
    rotulo: str = ""            # marca pronta, nas planilhas
    trecho: tuple = ()          # (aba, primeira linha, última linha), nas planilhas
    indexar: str | None = None  # texto para o índice, quando difere do que aparece


@dataclass
class Documento:
    titulo: str
    paginas: list
    total: int                  # total declarado pelo arquivo, para a conferência final
    marcadores: list = field(default_factory=list)   # (nível, título, página)
    unidade: str = "p."         # ou "slide" ou "aba"
    abas: list = field(default_factory=list)         # (nome, última linha, linhas com conteúdo)


class ErroLeitura(Exception):
    """Mensagem pronta para o usuário."""


class Cancelado(Exception):
    pass
