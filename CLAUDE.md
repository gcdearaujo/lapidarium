# Lapidarium — regras permanentes

Programa para Windows, em Python, que converte documentos em Markdown leve para leitura por IA.

- **Idioma:** tudo o que o usuário vê, a documentação e os commits em português do Brasil. Fale em "mantenedor" e "usuário".
- **Mantenedor iniciante:** não peça comandos no terminal nem decisões técnicas. Uma pergunta por vez, em linguagem simples, com recomendação.
- **Economia:** gaste o mínimo de tokens. Sem subagentes, edições pontuais, relatórios curtos. A suíte inteira roda uma vez, no fechamento.
- **Repositório público:** nenhum documento real, nome de pessoa, número de processo, e-mail pessoal ou caminho com nome de usuário em arquivo, teste ou commit. Autor dos commits: endereço `noreply` do GitHub, só na configuração local. A pasta `comandos/` não vai ao git.
- **Licenças:** código próprio sob MIT. Proibidos, mesmo como dependência indireta: PyMuPDF, Ghostscript, ocrmypdf e qualquer componente GPL ou AGPL distribuído com o programa (exceção: PyInstaller). Todo componente novo entra em `LICENCAS-DE-TERCEIROS.md`, com a licença conferida na origem.
- **Fidelidade:** nunca corrigir, resumir, completar ou adivinhar texto (exceção: repor "§" e "ª", que o OCR em português não conhece, só com contexto inequívoco). `[p. N]` é a posição no arquivo; se a conferência da paginação falhar, o `.md` não é entregue.
- **Privacidade:** o tratamento é local; nenhum documento sai do computador.
- **Estrutura:** cada leitor em `lapidarium/leitura/` devolve um `Documento` (páginas com blocos). Caminhos de disco só em `caminhos.py`. `motor.py` é a porta de entrada do leitor óptico para outros programas: usa só NumPy e Pillow e não muda de forma sem aviso ao mantenedor.
- **Versões:** `VERSAO` em `lapidarium/__init__.py`, registro em `CHANGELOG.md`, marca `vX.Y.Z` no git. Testes só com PDFs sintéticos.
