"""Textos do Office e do LibreOffice, e planilhas. Todos os arquivos são criados aqui."""
import threading
import zipfile

import openpyxl
import pytest
from apoio import BASE, texto_da_pagina

from lapidarium import caminhos, config, montagem, paginacao

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
TIPO = "application/vnd.openxmlformats-officedocument.wordprocessingml"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def _docx(arquivo):
    p = lambda t, estilo="", extra="": f'<w:p>{f"<w:pPr><w:pStyle w:val={chr(34)}{estilo}{chr(34)}/></w:pPr>" if estilo else ""}{extra}<w:r><w:t>{t}</w:t></w:r></w:p>'
    revisao = 'w:id="1" w:author="x" w:date="2026-01-01T00:00:00Z"'
    excluido = f'<w:del {revisao}><w:r><w:delText>Trecho excluído. </w:delText></w:r></w:del>'
    corpo = (p("Primeira lavagem", "Titulo1") + p(BASE, extra=excluido) + '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'
             + p("Polimento final", "Titulo1") + p("Granada vermelha. " + BASE))
    with zipfile.ZipFile(arquivo, "w") as z:
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   f'<Override PartName="/word/document.xml" ContentType="{TIPO}.document.main+xml"/>'
                   f'<Override PartName="/word/styles.xml" ContentType="{TIPO}.styles+xml"/></Types>')
        rel = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="{}" Target="{}"/></Relationships>'
        z.writestr("_rels/.rels", rel.format(REL + "/officeDocument", "word/document.xml"))
        z.writestr("word/_rels/document.xml.rels", rel.format(REL + "/styles", "styles.xml"))
        z.writestr("word/styles.xml", f'<w:styles {W}><w:style w:type="paragraph" w:styleId="Titulo1"><w:name w:val="heading 1"/>'
                   '<w:pPr><w:outlineLvl w:val="0"/></w:pPr></w:style></w:styles>')
        z.writestr("word/document.xml", f"<w:document {W}><w:body>{corpo}</w:body></w:document>")


def _odt(arquivo):
    ns = " ".join(f'xmlns:{a}="urn:oasis:names:tc:opendocument:xmlns:{b}:1.0"' for a, b in
                  (("office", "office"), ("text", "text"), ("style", "style"), ("fo", "xsl-fo-compatible")))
    corpo = (
        '<text:tracked-changes><text:changed-region text:id="c1"><text:deletion><office:change-info/>'
        '<text:p>Trecho excluído. </text:p></text:deletion></text:changed-region></text:tracked-changes>'
        f'<text:h text:outline-level="1">Primeira lavagem</text:h><text:p><text:change text:change-id="c1"/>{BASE}</text:p>'
        f'<text:h text:style-name="Q" text:outline-level="1">Polimento final</text:h><text:p>Granada vermelha. {BASE}</text:p>')
    with zipfile.ZipFile(arquivo, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        z.writestr("META-INF/manifest.xml", '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">'
                   '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>'
                   '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>')
        z.writestr("content.xml", f'<office:document-content {ns} office:version="1.3"><office:automatic-styles>'
                   '<style:style style:name="Q" style:family="paragraph"><style:paragraph-properties fo:break-before="page"/>'
                   f'</style:style></office:automatic-styles><office:body><office:text>{corpo}</office:text></office:body></office:document-content>')


def _converter(arquivo):
    opcoes = config.padroes()
    doc = montagem.LEITORES[arquivo.suffix](arquivo, opcoes, cancelar=threading.Event())
    return montagem.montar(doc, arquivo.name, opcoes)[0]


@pytest.mark.skipif(not (caminhos.aplicativo("WINWORD.EXE") or caminhos.libreoffice()), reason="sem Word nem LibreOffice")
@pytest.mark.parametrize("criar_texto, nome", [(_docx, "relato.docx"), (_odt, "relato.odt")])
def test_textos_do_office(tmp_path, criar_texto, nome):
    arquivo = tmp_path / nome
    criar_texto(arquivo)
    original = arquivo.read_bytes()
    md = _converter(arquivo)
    assert "paginas: 2" in md and "- Primeira lavagem (p. 1, linha" in md and "- Polimento final (p. 2, linha" in md
    assert "prepara o disco." in texto_da_pagina(md, 1) and "Granada vermelha" in texto_da_pagina(md, 2)
    assert "excluído" not in md and arquivo.read_bytes() == original


def test_planilha(tmp_path):
    livro = openpyxl.Workbook()
    a = livro.active
    a.title = "Estoque"
    a.append(["Pedra", None, "Peso", "Total"])
    for n in range(2, 121):
        if n != 60:
            a.cell(n, 1, f"Peça {n}")
            a.cell(n, 3, n + 0.5)
    a["D2"] = "=C2*2"
    b = livro.create_sheet("Receitas")
    b.sheet_state = "hidden"
    b["B250"] = "Valor | final"
    livro.create_sheet("Nada")
    arquivo = tmp_path / "estoque.xlsx"
    livro.save(arquivo)
    md = _converter(arquivo)
    for marca in ("[aba 1: Estoque | linhas 1-50]", "[aba 1: Estoque | linhas 51-100]", "[aba 1: Estoque | linhas 101-120]",
                  "[aba 2: Receitas | linhas 1-200 | sem conteúdo | oculta]", "[aba 2: Receitas | linhas 201-250 | oculta]",
                  "[aba 3: Nada | vazia]"):
        assert md.count(f"\n{marca}\n") == 1
    assert md.count("| linha | Pedra | Peso | Total |") == 3
    assert "| 2 | Peça 2 | 2,5 | [fórmula sem valor] |" in md and "| 59 | Peça 59 | 59,5 |  |\n| 61 |" in md
    assert "Valor \\| final" in md and "- Receitas (oculta) (aba 2, linha" in md
    abas = [("Estoque", 120, 0), ("Receitas", 250, 0), ("Nada", 0, 0)]
    paginacao.conferir_abas(md, abas)
    m2 = "\n[aba 1: Estoque | linhas 51-100]\n"
    for errado in (md.replace(m2, "\n"), md.replace(m2, m2 + m2), md.replace("\n[aba 3: Nada | vazia]\n", "\n"),
                   md.replace("linhas 51-100", "linhas 101-120", 1)):
        with pytest.raises(paginacao.ErroPaginacao):
            paginacao.conferir_abas(errado, abas)
