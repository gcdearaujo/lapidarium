# Avisos e erros

Quando um documento não pode ser convertido, a fila mostra o motivo, e os demais continuam.

![Um documento recusado, com o motivo na própria fila](imagens/erro-claro.png)

## Mensagens e o que fazer

| Mensagem | O que fazer |
|---|---|
| O arquivo está protegido por senha | Abra o documento, salve uma cópia sem senha e converta a cópia |
| O PDF está corrompido ou não é um PDF válido | Baixe ou peça o arquivo de novo |
| É preciso ter o Word (ou outro) ou o LibreOffice | Instale um deles ou salve o documento em PDF |
| Não foi possível abrir este arquivo | Veja se ele abre no próprio aplicativo; se abrir, salve-o com outro nome e tente de novo |
| O aplicativo do Office demorou demais | Abra o Word, o Excel ou o PowerPoint, feche as janelas de aviso que houver e tente de novo |
| Sem permissão para ler o arquivo ou gravar na pasta de saída | Escolha outra pasta de saída nas Configurações |
| Ocorreu um erro inesperado neste arquivo (código: …) | Avise pela página do projeto e copie o código, que indica o ponto do programa em que houve a falha e nada diz sobre o documento |
| A conferência da paginação falhou | O arquivo não foi gravado, para não entregar páginas erradas; avise pela página do projeto |

## Muitas páginas com leitura duvidosa

Isso acontece com cópias claras ou manchadas. Se puder, digitalize de novo, em tons de cinza, com 300 pontos por polegada. Fotografia de documento sai pior que digitalização: fotografe de frente, com boa luz e sem sombra.

## O texto do PDF saiu com letras trocadas

Alguns PDFs guardam um texto errado por trás da imagem. Nas Configurações, mude **OCR** para **Refazer em todas as páginas** e converta de novo.

## Como avisar de um problema

Escreva na [página do projeto](https://github.com/gcdearaujo/lapidarium/issues), dizendo o formato do documento e a mensagem que apareceu. A página é pública: **não anexe documentos reais nem escreva dados pessoais**.
