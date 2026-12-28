# Formatos aceitos

![O que cada formato exige](imagens/formatos.svg)

| Formato | Arquivos | O que é preciso ter |
|---|---|---|
| PDF | `.pdf` | Nada além do Lapidarium |
| Textos | `.docx` `.doc` `.odt` `.rtf` | Word ou LibreOffice |
| Apresentações | `.pptx` `.ppt` `.odp` | PowerPoint ou LibreOffice |
| Planilhas | `.xlsx` `.csv` | Nada além do Lapidarium |
| Outras planilhas | `.xls` `.ods` | Excel ou LibreOffice |

O [LibreOffice](https://www.libreoffice.org) é gratuito. Se você não tiver nenhum dos dois aplicativos, salve o documento em PDF, ou a planilha em `.xlsx`, em outro computador e converta esse arquivo.

## Textos

O programa pede ao Word ou ao LibreOffice que abra uma cópia do documento, sem mostrar janela, para saber onde cada página começa e termina. O que você tiver aberto não é fechado nem alterado.

O texto sai na versão final: trechos excluídos com o controle de alterações e comentários não aparecem.

## Apresentações

Cada slide vira uma parte do arquivo, com a marca `[slide 3]`. Slides ocultos também entram. As anotações do orador não saem.

## Planilhas

Planilha não tem página. Por isso, ela é dividida em trechos de 50 linhas, com o nome da aba e o número real de cada linha. O cabeçalho se repete em todos os trechos, para que a IA saiba o que há em cada coluna.

- Abas ocultas também saem, com a indicação `oculta`.
- Linhas e colunas inteiramente vazias não saem.
- Saem os resultados, e não as fórmulas. Se o arquivo não guardou o resultado, aparece `[fórmula sem valor]`: abra a planilha no Excel, salve-a e converta de novo.
- Os números saem com vírgula decimal e as datas no formato dia, mês e ano.
- Gráficos e imagens não saem.
