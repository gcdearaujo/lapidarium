# Registro de versões

## 1.0.3 — 28/12/2026

- Página digitalizada de lado é lida por inteiro, seja qual for o lado. Até aqui, virada para um deles (com o texto correndo de cima para baixo), as linhas saíam embaralhadas, sem aviso.
- Página totalmente em branco deixa de passar pela leitura óptica, o que poupa tempo.

## 1.0.2 — 28/12/2026

- Tabela sem moldura, ficha de cadastro e sumário impresso saem com uma linha do documento em cada linha e as colunas separadas. Na 1.0.1, cada linha já era lida inteira, mas se juntava às vizinhas em um só parágrafo.
- Aviso em português, com o endereço para baixar, quando falta ao Windows o componente que desenha a janela (WebView2).
- O erro inesperado passa a trazer um código curto, útil para avisar do problema, sem nada do documento.
- Nova apresentação do programa na aba Sobre e no GitHub.

## 1.0.1 — 28/12/2026

- Páginas digitalizadas tortas são endireitadas antes da leitura. Até aqui, com cerca de 1 grau de inclinação, trechos da mesma linha saíam trocados, sem aviso.
- Texto sob carimbo ou marca-d'água deixa de se perder: quando sobra letra sem ler, a página é lida de novo com o fundo limpo, e uma leitura completa a outra.
- Fotografia de documento: as linhas curvas deixam de se misturar.
- Tabela sem moldura e ficha de cadastro saem linha a linha. Até aqui, podiam ser tomadas por duas colunas de texto, o que separava, por exemplo, a data do valor.
- Novo aviso `[pode haver texto não lido nesta página]`, quando nem a segunda leitura resolve.
- Os sinais "§" e "ª", que os dados de português do OCR não têm, voltam a sair certos ("8 1º" passa a "§ 1º"; "1º Vara", a "1ª Vara"). A troca só é feita quando o contexto não deixa dúvida.
- O leitor óptico pode ser usado por outros programas, sem janela (`lapidarium/motor.py`).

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
