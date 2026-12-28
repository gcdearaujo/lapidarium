# O que é o Lapidarium

O Lapidarium pega um documento comum, como um PDF, um texto do Word ou uma planilha, e o entrega em um arquivo leve, com final `.md`, pronto para ser lido por uma inteligência artificial.

![Do documento original ao arquivo pronto para a IA](imagens/fluxo.svg)

## Por que não entregar o documento direto

Um documento longo traz muita coisa que atrapalha a leitura: páginas que são só imagem, cabeçalhos repetidos, colunas fora de ordem. Além disso, a IA costuma se perder ao dizer em que página leu uma informação.

O Lapidarium resolve isso antes:

- lê o que é imagem, por reconhecimento de texto (OCR);
- marca o começo de cada página, para que a IA possa citar a página certa;
- monta um sumário e um índice remissivo;
- retira o que se repete em todas as páginas.

## O que ele não faz

O Lapidarium não corrige, não resume e não completa o texto. O que está no documento é o que sai no arquivo, inclusive os erros do original. Ele também não envia nada pela internet: veja [Privacidade](#Privacidade).
