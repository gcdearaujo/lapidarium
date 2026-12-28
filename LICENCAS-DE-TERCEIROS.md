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
| WebView2 SDK | 1.0.3856.49 | Microsoft Corporation | BSD-3-Clause | https://www.nuget.org/packages/Microsoft.Web.WebView2 | Acompanha o pywebview; liga a janela ao WebView2 do Windows |
| openpyxl | 3.1.5 | Eric Gazoni, Charlie Clark e colaboradores | MIT | https://foss.heptapod.net/openpyxl/openpyxl | Leitura de planilhas |
| et_xmlfile | 2.0.0 | Colaboradores do openpyxl | MIT | https://foss.heptapod.net/openpyxl/et_xmlfile | Dependência do openpyxl |
| onnxruntime (ONNX Runtime) | 1.32.0 | Microsoft Corporation | MIT; bibliotecas internas com licenças próprias, que acompanham o pacote | https://github.com/microsoft/onnxruntime | Execução local do modelo das páginas afins |
| FlatBuffers | 26.12.11 | Google Inc. | Apache-2.0 | https://github.com/google/flatbuffers | Dependência do ONNX Runtime |
| protobuf | 7.37.1 | Google Inc. | BSD-3-Clause | https://github.com/protocolbuffers/protobuf | Dependência do ONNX Runtime |
| packaging | 26.4 | Donald Stufft e colaboradores | Apache-2.0 ou BSD-2-Clause | https://github.com/pypa/packaging | Dependência do ONNX Runtime |
| NumPy | 2.5.5 | NumPy Developers | BSD-3-Clause; bibliotecas internas com licenças próprias, que acompanham o pacote | https://github.com/numpy/numpy | Cálculo das semelhanças |
| tokenizers | 1.0.1 | Hugging Face Inc. | Apache-2.0 | https://github.com/huggingface/tokenizers | Divisão do texto para o modelo |
| multilingual-e5-small (modelo) | 614241f | Liang Wang, Nan Yang, Xiaolong Huang, Linjun Yang, Rangan Majumder e Furu Wei | MIT | https://huggingface.co/intfloat/multilingual-e5-small | Páginas afins do índice |
| Python | 3.14.7 | Python Software Foundation | PSF-2.0; bibliotecas internas com licenças próprias, descritas no texto que o acompanha | https://www.python.org | Linguagem em que o programa é executado |
| PyInstaller (carregador) | 6.22.3 | PyInstaller Development Team | GPL-2.0-or-later com exceção que permite distribuir o programa gerado sob qualquer licença | https://github.com/pyinstaller/pyinstaller | Montagem do executável |
| Tesseract OCR | 5.5.6 | Google Inc. e colaboradores | Apache-2.0 | https://github.com/tesseract-ocr/tesseract | Reconhecimento de texto em imagens |
| tessdata_best (`por`, `eng` e `osd`) | principal | Google Inc. e colaboradores | Apache-2.0 | https://github.com/tesseract-ocr/tessdata_best | Dados de idioma do OCR e detecção de página girada |
| Marcellus (fonte) | 1.000 | Brian J. Bonislawsky, DBA Astigmatic (AOETI) | SIL Open Font License 1.1 (texto em `assets/Marcellus-OFL.txt`) | https://github.com/google/fonts/tree/main/ofl/marcellus | Palavra "Lapidarium" no logotipo |

Exceto a fonte Marcellus, nenhum desses componentes está neste repositório: todos são baixados na preparação do ambiente. O instalador os leva, com os textos integrais das licenças na pasta `recursos/licencas`.

## Bibliotecas carregadas pelo Tesseract

Vêm sem alteração do instalador oficial do Tesseract para Windows (versão 5.5.6, de 19/12/2026), que já não traz a biblioteca JBIG-KIT, sob GPL. As que estão sob LGPL ficam em arquivos próprios (`.dll`) e podem ser trocadas por outra versão compatível. O código-fonte está em https://mirror.msys2.org/mingw/sources/ e na página de cada projeto.

| Biblioteca | Versão | Licença | Endereço |
|---|---|---|---|
| brotli | 1.2.1-2 | MIT | https://github.com/google/brotli |
| bzip2 | 1.0.8-4 | bzip2-1.0.6 | https://sourceware.org/bzip2/ |
| curl-winssl | 8.24.0-1 | MIT | https://curl.se/ |
| gettext-runtime | 1.0-1 | LGPL-2.1-or-later | https://www.gnu.org/software/gettext/ |
| giflib | 6.1.3-2 | MIT | https://sourceforge.net/projects/giflib/ |
| leptonica | 1.87.0-2 | BSD-2-Clause | http://www.leptonica.org |
| lerc | 4.3.1-1 | Apache-2.0 | https://github.com/Esri/lerc |
| libarchive | 3.8.11-3 | BSD-2-Clause | https://www.libarchive.org/ |
| libb2 | 0.98.1-3 | CC0-1.0 | https://blake2.net/ |
| libc++-runtime | 23.1.8-1 | Apache-2.0 WITH LLVM-exception | https://libcxx.llvm.org/ |
| libdeflate | 1.27-1 | MIT | https://github.com/ebiggers/libdeflate |
| libiconv | 1.19.1-1 | LGPL-2.1-or-later | https://www.gnu.org/software/libiconv/ |
| libidn2 | 2.3.8-5 | LGPL-3.0-or-later (escolhida entre LGPL-3.0 e GPL-2.0) | https://www.gnu.org/software/libidn/#libidn2 |
| libjpeg-turbo | 3.2.2-1 | IJG, BSD-3-Clause e Zlib | https://libjpeg-turbo.virtualgl.org/ |
| libpng | 1.6.59-2 | libpng-2.0 | http://www.libpng.org/pub/png/libpng.html |
| libpsl | 0.23.3-1 | MIT | https://rockdaboot.github.io/libpsl/ |
| libssh2-wincng | 1.11.1-4 | BSD-3-Clause | https://libssh2.org/ |
| libtiff | 4.7.2 | libtiff | https://libtiff.gitlab.io/libtiff/ |
| libunistring | 1.5-1 | LGPL-3.0-or-later (escolhida entre LGPL-3.0 e GPL-2.0) | https://www.gnu.org/software/libunistring |
| libwebp | 1.6.0-1 | BSD-3-Clause | https://developers.google.com/speed/webp/ |
| lz4 | 1.11.1-3 | BSD-2-Clause | https://lz4.github.io/lz4/ |
| openjpeg2 | 2.5.4-2 | BSD-2-Clause | https://www.openjpeg.org/ |
| xz | 5.8.5-1 | 0BSD | https://tukaani.org/xz |
| zlib | 1.4-3 | Zlib | https://www.zlib.net/ |
| zstd | 1.6.0-1 | BSD-3-Clause (escolhida entre BSD-3-Clause e GPL-2.0) | https://facebook.github.io/zstd/ |

## Usados só no desenvolvimento

| Componente | Versão | Titular | Licença | Endereço | Uso |
|---|---|---|---|---|---|
| ReportLab | 5.2.0 | ReportLab Inc. | BSD | https://www.reportlab.com | PDFs sintéticos dos testes |
| Microsoft Edge | do Windows | Microsoft Corporation | própria | https://www.microsoft.com/edge | Geração do manual em PDF (não é distribuído) |
| pefile | 2024.8.26 | Ero Carrera | MIT | https://github.com/erocarrera/pefile | Descobrir as bibliotecas que o Tesseract carrega |
| 7-Zip | 26.06 | Igor Pavlov | LGPL-2.1-or-later e outras | https://www.7-zip.org | Abrir o pacote do Tesseract na montagem (não é distribuído) |
| pytest | 9.2.0 | Holger Krekel e colaboradores | MIT | https://github.com/pytest-dev/pytest | Execução dos testes |

## Agradecimento

O instalador é feito com o [Inno Setup](https://jrsoftware.org/isinfo.php), de Jordan Russell e Martijn Laan, a quem o projeto agradece.
