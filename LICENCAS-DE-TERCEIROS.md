# Licenças de terceiros

O Lapidarium não reivindica autoria nem titularidade sobre os componentes de terceiros relacionados abaixo. Eles seguem com seus autores e com suas próprias licenças. A licença MIT do arquivo `LICENSE` cobre só o código próprio do Lapidarium.

## Usados pelo programa

| Componente | Versão | Titular | Licença | Endereço | Uso |
|---|---|---|---|---|---|
| pypdfium2 (inclui o PDFium) | 5.16.1 | pypdfium2-team; The PDFium Authors | BSD-3-Clause e Apache-2.0; bibliotecas internas com licenças próprias, que acompanham o pacote | https://github.com/pypdfium2-team/pypdfium2 | Imagem das páginas e marcadores do PDF |
| pdfplumber | 0.11.11 | Jeremy Singer-Vine | MIT | https://github.com/jsvine/pdfplumber | Posição do texto e tabelas |
| pdfminer.six | 20260107 | Yusuke Shinyama, Philippe Guglielmetti e Pieter Marsman | MIT | https://github.com/pdfminer/pdfminer.six | Dependência do pdfplumber |
| charset-normalizer | 3.5.3 | Ahmed R. Tahri | MIT | https://github.com/jawah/charset_normalizer | Dependência do pdfminer.six |
| cryptography | 51.0.1 | The Python Cryptographic Authority e colaboradores | Apache-2.0 ou BSD-3-Clause | https://github.com/pyca/cryptography | Dependência do pdfminer.six |
| cffi | 2.1.1 | Armin Rigo, Maciej Fijalkowski e colaboradores | MIT-0 | https://github.com/python-cffi/cffi | Dependência indireta |
| pycparser | 3.12 | Eli Bendersky | BSD-3-Clause | https://github.com/eliben/pycparser | Dependência indireta |
| Pillow | 13.0.0 | Jeffrey A. Clark e colaboradores | MIT-CMU | https://github.com/python-pillow/Pillow | Tratamento das imagens |
| pywebview | 6.2.1 | Roman Sirokov | BSD-3-Clause | https://github.com/r0x0r/pywebview | Janela do programa |
| pythonnet | 3.2.1 | Colaboradores do Python.NET | MIT | https://github.com/pythonnet/pythonnet | Dependência do pywebview |
| clr_loader | 0.3.1 | Benedikt Reinartz | MIT | https://github.com/pythonnet/clr-loader | Dependência do pythonnet |
| bottle | 0.13.5 | Marcel Hellkamp | MIT | https://github.com/bottlepy/bottle | Dependência do pywebview |
| proxy_tools | 0.1.0 | Jonathan Tushman | MIT | https://github.com/jtushman/proxy_tools | Dependência do pywebview |
| typing_extensions | 4.16.0 | Guido van Rossum, Jukka Lehtosalo, Łukasz Langa e colaboradores | PSF-2.0 | https://github.com/python/typing_extensions | Dependência do pywebview |
| Tesseract OCR (programa externo) | 5.4.0 | Google Inc. e colaboradores | Apache-2.0 | https://github.com/tesseract-ocr/tesseract | Reconhecimento de texto em imagens |
| tessdata_best (`por`, `eng` e `osd`) | principal | Google Inc. e colaboradores | Apache-2.0 | https://github.com/tesseract-ocr/tessdata_best | Dados de idioma do OCR e detecção de página girada |
| Marcellus (fonte) | 1.000 | Brian J. Bonislawsky, DBA Astigmatic (AOETI) | SIL Open Font License 1.1 (texto em `assets/Marcellus-OFL.txt`) | https://github.com/google/fonts/tree/main/ofl/marcellus | Palavra "Lapidarium" no logotipo |

Exceto a fonte Marcellus, nenhum desses componentes está neste repositório: todos são baixados na preparação do ambiente.

## Usados só no desenvolvimento

| Componente | Versão | Titular | Licença | Endereço | Uso |
|---|---|---|---|---|---|
| ReportLab | 5.2.0 | ReportLab Inc. | BSD | https://www.reportlab.com | PDFs sintéticos dos testes |
| pytest | 9.2.0 | Holger Krekel e colaboradores | MIT | https://github.com/pytest-dev/pytest | Execução dos testes |
