<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logotipo-escuro.png">
    <img src="assets/logotipo-claro.png" alt="Lapidarium" width="420">
  </picture>
</p>

<p align="center">OCR, paginação, sumário, índice remissivo e conversão em Markdown, tudo no seu computador. Lapida o documento bruto e o entrega mais leve, organizado e pronto para leitura por modelos de IA.</p>

## O que ele faz

- **OCR só quando preciso.** Cada página é examinada: o texto do PDF é aproveitado, e o que é imagem passa pelo Tesseract. Leitura de baixa confiança recebe um aviso no próprio texto.
- **Paginação exata.** Cada página começa com uma marca, como `[p. 45 | impressa: 37]`. Se a conferência final não bater com o total do original, o arquivo não é entregue.
- **Estrutura.** Parágrafos recompostos, colunas na ordem certa, títulos, listas, notas e tabelas, também as que não têm moldura. Cabeçalhos e rodapés repetidos são suprimidos.
- **Sumário e índice remissivo.** O sumário indica a página e a linha de cada título; o índice reúne expressões, nomes próprios e referências normativas, e aponta páginas afins, que tratam do assunto sem usar a palavra.
- **Fidelidade.** O texto não é corrigido, resumido nem completado.
- **Privacidade.** O tratamento é feito inteiramente no computador do usuário: nenhum documento é enviado pela internet.

## Instalação

Baixe o instalador na [página de versões](https://github.com/gcdearaujo/lapidarium/releases) e abra-o. Ele é para Windows 10 ou 11 de 64 bits, não pede senha de administrador e já traz tudo: não é preciso ter Python, Tesseract nem internet. No Windows 10, se faltar o WebView2, componente gratuito da Microsoft, o programa avisa e mostra onde baixá-lo.

Como o programa não tem assinatura digital, o Windows pode mostrar o aviso "O Windows protegeu o computador". Clique em **Mais informações** e em **Executar assim mesmo**.

O [Manual do Usuário](docs/manual/01-o-que-e.md) está também dentro do programa, na aba Tutorial, de onde pode ser salvo em PDF.

![A tela Converter](docs/manual/imagens/pronto-claro.png)

## Formatos aceitos

| Formato | Arquivos | O que é preciso ter |
|---|---|---|
| PDF | `.pdf` | Só o Lapidarium |
| Planilhas | `.xlsx`, `.csv` | Só o Lapidarium |
| Outras planilhas | `.xls`, `.ods` | Excel ou LibreOffice |
| Textos | `.docx`, `.doc`, `.odt`, `.rtf` | Word ou LibreOffice |
| Apresentações | `.pptx`, `.ppt`, `.odp` | PowerPoint ou LibreOffice |

## Para desenvolvedores

São necessários o Windows, o Python 3.14, o Microsoft Edge e o Inno Setup 6. Na pasta do repositório:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python ferramentas\recursos.py
.venv\Scripts\pythonw Lapidarium.pyw
```

O `recursos.py` baixa o Tesseract, os idiomas e o modelo, e confere a impressão digital de cada um. O `build.ps1` roda os testes e monta o manual, o executável e o instalador, em `dist/`. Os testes usam só arquivos sintéticos.

## Licenças

O código próprio está sob a [licença MIT](LICENSE). Os componentes de terceiros seguem com seus autores e licenças, relacionados em [LICENCAS-DE-TERCEIROS.md](LICENCAS-DE-TERCEIROS.md).
