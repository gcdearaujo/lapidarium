# Como ler o arquivo gerado

O arquivo `.md` é um texto simples. Ele abre no Bloco de Notas, no Word e em qualquer editor.

![As partes do arquivo gerado](imagens/anatomia.svg)

## A ficha inicial

As primeiras linhas trazem o título, o nome do arquivo original, o total de páginas, as que passaram por OCR e as que tiveram leitura duvidosa. Logo abaixo, a linha "Como ler" explica as marcas à IA.

## As marcas de página

Cada página começa com uma marca, sozinha na linha:

```
[p. 45 | impressa: 37]
```

O primeiro número é a posição da página no arquivo: a que aparece no leitor de PDF. "Impressa" é o número escrito na própria página, quando existe. Os dois podem ser diferentes, porque capas e sumários nem sempre são contados. Para citar, use sempre o primeiro.

| Marca | O que significa |
|---|---|
| `[p. 12]` | Começo da página 12 do arquivo |
| `[p. 12 \| em branco]` | Página sem conteúdo |
| `[slide 3]` | Começo do slide 3 de uma apresentação |
| `[aba 2: Receitas \| linhas 1-50]` | Linhas 1 a 50 da segunda aba de uma planilha |
| `[leitura duvidosa: confiança 58%]` | O OCR teve dificuldade; confira no original |
| `[pode haver texto não lido nesta página]` | Ficou letra sem ler, por exemplo sob um carimbo; confira no original |
| `[sem texto legível]` | Há uma imagem na página, mas nada pôde ser lido |

Antes de gravar, o programa confere se todas as páginas estão lá, na ordem, sem falta nem repetição. Se a conferência falhar, o arquivo não é entregue.

## O sumário

O sumário lista os títulos encontrados, com a página e a linha do arquivo em que cada um começa:

```
- Cuidados com as pedras (p. 3, linha 52)
```

Os títulos vêm dos marcadores do próprio documento, quando existem. Sem eles, o programa reconhece os títulos pela aparência: tamanho da letra, negrito, fonte diferente, numeração ou maiúsculas.

## O índice remissivo

No fim do arquivo, o índice lista expressões, nomes próprios e referências a leis, com as páginas em que aparecem:

```
- lapidação de esmeraldas: 12-14, 20 (afins: 33)
```

Neste exemplo, a expressão está nas páginas 12, 13, 14 e 20.

## As páginas afins

`afins` são páginas que parecem tratar do mesmo assunto **sem usar aquela palavra**. No exemplo, a página 33 pode falar do corte de pedras verdes sem escrever "lapidação de esmeraldas".

É uma indicação feita por semelhança e sujeita a erro: vale a pena olhar a página, mas não a tome como certeza. O programa é cauteloso, e só indica quando a semelhança é grande. Por isso, muitos termos não têm páginas afins, e documentos curtos não recebem nenhuma.
