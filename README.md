<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logotipo-escuro.png">
    <img src="assets/logotipo-claro.png" alt="Lapidarium" width="420">
  </picture>
</p>

<p align="center">OCR, indexação e conversão de documentos para IA</p>

O Lapidarium é um programa para Windows que trata um documento e o entrega em Markdown (`.md`) leve, pronto para leitura por modelos de IA. O tratamento é feito inteiramente no computador do usuário: nenhum documento é enviado pela internet.

## O que ele faz

- **OCR só quando preciso.** Cada página é examinada: o texto do PDF é aproveitado, e o que é imagem passa pelo Tesseract. Leitura de baixa confiança recebe um aviso no próprio texto.
- **Paginação exata.** Cada página começa com uma marca, como `[p. 45 | impressa: 37]`. Se a conferência final não bater com o total do original, o arquivo não é entregue.
- **Estrutura.** Parágrafos recompostos, colunas na ordem certa, títulos, listas, notas e tabelas simples. Cabeçalhos e rodapés repetidos são suprimidos.
- **Sumário e índice remissivo.** O sumário indica a página e a linha de cada título; o índice reúne expressões, nomes próprios e referências normativas.
- **Fidelidade.** O texto não é corrigido, resumido nem completado.

## Situação do projeto

Versão 0.9.0, em desenvolvimento. Aceita PDF. A versão 1.0.0 trará os formatos do Office e do LibreOffice, índice semântico local, manual e instalador.

## Como executar

Enquanto não há instalador, são necessários o Windows 10 ou 11, o Python 3.14 e o [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki). Na pasta do programa:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\pythonw Lapidarium.pyw
```

Os dados de idioma do OCR são baixados uma única vez, na primeira página que precisar deles.

Para os testes, que usam só PDFs sintéticos: instale `requirements-dev.txt` e execute `python -m pytest`.

## Licenças

O código próprio está sob a [licença MIT](LICENSE). Os componentes de terceiros seguem com seus autores e licenças, relacionados em [LICENCAS-DE-TERCEIROS.md](LICENCAS-DE-TERCEIROS.md).
