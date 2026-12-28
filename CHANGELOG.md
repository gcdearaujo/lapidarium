# Registro de versões

## 1.0.0 — 28/12/2026

- Instalador para Windows, que já traz o Tesseract, os idiomas e o modelo: dispensa Python, internet e senha de administrador.
- Novos formatos: textos (`.docx`, `.doc`, `.odt`, `.rtf`), apresentações (`.pptx`, `.ppt`, `.odp`) e planilhas (`.xlsx`, `.xls`, `.ods`, `.csv`).
- Páginas afins no índice: assunto parecido, sem a palavra, por semelhança calculada neste computador.
- Títulos em maiúsculas ou em fonte de destaque passam a entrar no sumário, também em páginas digitalizadas.
- Aba Tutorial, com o manual, busca e cópia em PDF; textos integrais das licenças na tela Sobre.
- Corrigido o travamento que podia ocorrer ao abrir o programa.
- Corrigida a perda de palavras que o OCR lia certo, mas com confiança zero (códigos e números, por exemplo).
- Corrigido o arraste de arquivos com códigos como `%20` no nome ou na pasta, que eram recusados.
- O índice remissivo passa a respeitar o teto por inteiro, contados o título e os traços da lista.
- Leitura de páginas de texto cerca de duas vezes mais rápida.

## 0.9.0 — 28/12/2026

Primeira versão.

- Leitura de PDF página a página, com OCR só do que é imagem e aviso de leitura duvidosa.
- Marcas de página, numeração impressa confirmada pela sequência e conferência final antes de gravar.
- Parágrafos, colunas, títulos, listas, notas, tabelas simples e supressão de cabeçalhos e rodapés repetidos.
- Sumário com página e linha, e índice remissivo literal com teto de tamanho.
- Janela com Converter, Configurações e Sobre, nos temas claro e escuro.
