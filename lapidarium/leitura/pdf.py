"""Leitura de PDF: examina página a página e decide entre texto nativo e OCR."""
import hashlib
import io
import logging
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pdfplumber
import pypdfium2 as pdfium
from PIL import ImageDraw

from .. import estrutura
from . import Cancelado, Documento, ErroLeitura, Pagina, Palavra, ocr

logging.getLogger("pdfminer").setLevel(logging.CRITICAL)
logging.getLogger("pypdfium2").setLevel(logging.CRITICAL)

AREA_RELEVANTE = 0.03       # fração da página a partir da qual uma imagem importa
AVISO_FALTA = "[pode haver texto não lido nesta página]"
_pdfium = threading.Lock()  # o PDFium não admite chamadas simultâneas


# ---------- texto nativo ----------

def _legivel(texto):
    """Falso quando o texto nativo está corrompido (fonte sem mapa de caracteres, por exemplo)."""
    # símbolo isolado sem nome na fonte é marcador de lista, não texto corrompido
    limpo, marcadores = re.subn(r"(?<!\S)(?:\(cid:\d+\)|[\ue000-\uf8ff])(?!\S)", "", texto)
    if marcadores <= 0.35 * len(texto.split()):
        texto = limpo
    letras = [c for c in texto if not c.isspace()]
    if not letras:
        return True
    ruins = sum(c == "\ufffd" or "\ue000" <= c <= "\uf8ff" or ord(c) < 32 or 127 <= ord(c) < 160 for c in letras)
    ruins += 6 * len(re.findall(r"\(cid:\d+\)", texto))
    if ruins > 0.1 * len(letras):
        return False
    termos = re.findall(r"\S+", texto)
    if len(termos) < 20:
        return True
    bons = 0
    for t in termos:
        t = t.strip(".,;:!?()[]{}\"'“”‘’«»–—-/*")
        if not t or re.fullmatch(r"[\d.,/ºª°%R$:\-]+", t):
            bons += 1
        elif all(c.isalpha() or c in "-'’./" for c in t):
            bons += not t.isascii() or len(t) < 4 or t.isupper() or bool(re.search(r"[aeiouAEIOU]", t))
        else:
            bons += sum(c.isalnum() for c in t) > 0.7 * len(t) and len(t) > 6
    return bons >= 0.55 * len(termos)


def _negrito(chars):
    return sum(bool(re.search(r"bold|black|heavy|demi", c["fontname"], re.I)) for c in chars) > len(chars) / 2


def _sem_duplicadas(pg):
    """Retira a letra desenhada duas vezes no mesmo lugar, truque usado para simular negrito."""
    vistas, repetidas = {}, set()
    for c in pg.chars:
        x, y = round(c["x0"]), round(c["top"])
        for i in (x - 1, x, x + 1):
            for j in (y - 1, y, y + 1):
                o = vistas.get((c["text"], i, j))
                if o and abs(o["x0"] - c["x0"]) <= 1 and abs(o["top"] - c["top"]) <= 1 and o["size"] == c["size"]:
                    repetidas.add(id(c))
        if id(c) not in repetidas:
            vistas[c["text"], x, y] = c
    return pg.filter(lambda o: id(o) not in repetidas) if repetidas else pg


def _extrair(pg, dx, dy, **opcoes):
    saida = []
    for w in pg.extract_words(x_tolerance_ratio=0.17, return_chars=True, **opcoes):
        ch = w["chars"]
        saida.append(Palavra(w["text"], w["x0"] - dx, w["top"] - dy, w["x1"] - dx, w["bottom"] - dy,
                             sorted(c["size"] for c in ch)[len(ch) // 2], _negrito(ch),
                             fonte=ch[len(ch) // 2]["fontname"]))
    return saida


def _laterais(pg, dx, dy):
    """Texto girado na margem (carimbos laterais), lido no sentido em que foi escrito."""
    tortos = pg.filter(lambda o: o["object_type"] == "char" and not o["upright"])
    if not tortos.chars:
        return []
    subindo = sum(c["matrix"][1] > 0 for c in tortos.chars) > len(tortos.chars) / 2
    palavras = _extrair(tortos, dx, dy, char_dir_rotated="btt" if subindo else "ttb")
    linhas = []
    for p in sorted(palavras, key=lambda p: (p.x0 + p.x1) / 2, reverse=not subindo):
        if linhas and abs((linhas[-1][0].x0 + linhas[-1][0].x1) - (p.x0 + p.x1)) < 6:
            linhas[-1].append(p)
        else:
            linhas.append([p])
    return [sorted(l, key=lambda p: p.y0, reverse=subindo) for l in linhas]


def _tabelas(pg, palavras, dx, dy):
    """Troca as palavras das tabelas por itens inteiros: tabela Markdown ou linhas avulsas."""
    if not 4 <= len(pg.edges) <= 4000:
        return palavras
    for t in pg.find_tables():
        x0, y0, x1, y1 = t.bbox[0] - dx, t.bbox[1] - dy, t.bbox[2] - dx, t.bbox[3] - dy
        dentro = [p for p in palavras if p.tipo == "palavra" and x0 <= (p.x0 + p.x1) / 2 <= x1
                  and y0 <= (p.y0 + p.y1) / 2 <= y1]
        linhas = t.extract(x_tolerance_ratio=0.17)
        if not dentro or len(linhas) < 2 or max(map(len, linhas)) < 2:
            continue
        celulas = [c for l in linhas for c in l]
        if max(len(c or "") for c in celulas) > 400:
            continue            # moldura em volta de texto corrido
        conteudo = lambda s: sorted(re.sub(r"\s", "", s))
        segura = (None not in celulas and len({len(l) for l in linhas}) == 1
                  and sum(bool(c.strip()) for c in celulas) >= len(celulas) / 2
                  and conteudo("".join(celulas)) == conteudo("".join(p.texto for p in dentro)))
        ids = {id(p) for p in dentro}
        palavras = [p for p in palavras if id(p) not in ids]
        tam = dentro[0].tamanho
        if segura:
            md = ["| " + " | ".join(" ".join(c.split()).replace("|", "\\|") for c in l) + " |" for l in linhas]
            md.insert(1, "|" + "---|" * len(linhas[0]))
            palavras.append(Palavra("\n".join(md), x0, y0, x1, y1, tam, tipo="tabela"))
        else:
            for fila in estrutura.filas(dentro):
                texto = fila[0].texto
                for a, b in zip(fila, fila[1:]):
                    texto += ("   " if b.x0 - a.x1 > 1.5 * b.tamanho else " ") + b.texto
                palavras.append(Palavra(texto, x0, min(p.y0 for p in fila), x1, max(p.y1 for p in fila),
                                        tam, tipo="linha_tabela"))
    return palavras


# ---------- imagens ----------

def _imagens(pg, dx, dy, largura, altura):
    """Áreas de imagem relevantes, com as faixas vizinhas reunidas."""
    areas = []
    for i in pg.images:
        c = [max(0, i["x0"] - dx), max(0, i["top"] - dy), min(largura, i["x1"] - dx), min(altura, i["bottom"] - dy)]
        if c[2] - c[0] < 2 or c[3] - c[1] < 2:
            continue
        juntou = True
        while juntou:
            juntou = False
            for o in areas:
                if c[0] <= o[2] + 2 and o[0] <= c[2] + 2 and c[1] <= o[3] + 2 and o[1] <= c[3] + 2:
                    c = [min(c[0], o[0]), min(c[1], o[1]), max(c[2], o[2]), max(c[3], o[3])]
                    areas.remove(o)
                    juntou = True
                    break
        areas.append(c)
    return [c for c in areas if (c[2] - c[0]) * (c[3] - c[1]) >= AREA_RELEVANTE * largura * altura]


def _ja_pesquisavel(area, palavras):
    """O texto nativo já cobre a imagem de alto a baixo (camada de OCR anterior ou papel timbrado)."""
    dentro = [p for p in palavras if area[0] <= (p.x0 + p.x1) / 2 <= area[2] and area[1] <= (p.y0 + p.y1) / 2 <= area[3]]
    if len(dentro) < 25:
        return False
    altura = area[3] - area[1]
    faixas = {int(10 * ((p.y0 + p.y1) / 2 - area[1]) / altura) for p in dentro}
    return len(faixas) >= 5


def _invisivel(pagina):
    """Quantidade de trechos de texto invisível, a camada que os programas de OCR gravam."""
    raw = pdfium.raw
    return sum(raw.FPDFTextObj_GetTextRenderMode(o.raw) == raw.FPDF_TEXTRENDERMODE_INVISIBLE
               for o in pagina.get_objects(filter=[raw.FPDF_PAGEOBJ_TEXT], max_depth=4))


def _imagem(pagina, dpi):
    l, a = pagina.get_size()
    dpi = min(dpi, 72 * (ocr.MAX_PIXELS / max(1, l * a)) ** 0.5)
    return pagina.render(scale=dpi / 72, grayscale=True).to_pil().convert("L"), dpi


def _em_branco(img):
    h = img.histogram()
    fundo = max(range(256), key=h.__getitem__)
    return sum(n for tom, n in enumerate(h) if abs(tom - fundo) > 40) <= 4


# ---------- documento ----------

def _abrir(caminho):
    caminho = Path(caminho)
    if not caminho.is_file():
        raise ErroLeitura("Arquivo não encontrado.")
    if caminho.stat().st_size == 0:
        raise ErroLeitura("O arquivo está vazio.")
    try:
        doc = pdfium.PdfDocument(str(caminho))
    except pdfium.PdfiumError as e:
        if "password" in str(e).lower() or "security" in str(e).lower():
            raise ErroLeitura("O PDF está protegido por senha. Salve uma cópia sem senha e tente de novo.") from None
        raise ErroLeitura("O PDF está corrompido ou não é um PDF válido.") from None
    if len(doc) == 0:
        doc.close()
        raise ErroLeitura("O PDF não tem páginas.")
    fonte = str(caminho)
    if doc.get_formtype():      # campos preenchidos passam a fazer parte da página, para serem lidos
        doc.init_forms()
        for i in range(len(doc)):
            pagina = doc[i]
            pagina.flatten()
            pagina.close()
        fonte = io.BytesIO()
        doc.save(fonte)
        doc.close()
        doc = pdfium.PdfDocument(fonte.getvalue())
        fonte.seek(0)
    return doc, fonte


def _marcadores(doc):
    saida = []
    try:
        for m in doc.get_toc():
            destino = m.get_dest()
            indice = destino.get_index() if destino else None
            titulo = " ".join((m.get_title() or "").split())
            if titulo and indice is not None and 0 <= indice < len(doc):
                saida.append((m.level + 1, titulo, indice + 1))
    except pdfium.PdfiumError:
        pass
    return saida


def _titulo(doc):
    t = " ".join((doc.get_metadata_dict().get("Title") or "").split())
    ruim = re.search(r"^microsoft|^untitled|^sem t[ií]tulo|^\(?anonymous|\.(docx?|pdf|odt|rtf|tiff?|jpe?g)$", t, re.I)
    return "" if ruim or len(t) < 4 or not _legivel(t) else t


def ler(caminho, opcoes, andamento=lambda feitas, total: None, cancelar=None):
    cancelar = cancelar or threading.Event()
    doc, fonte = _abrir(caminho)
    plumber = None
    executor = ThreadPoolExecutor(ocr.PARALELO)
    try:
        total = len(doc)
        try:
            plumber = pdfplumber.open(fonte)
            nativas = plumber.pages if len(plumber.pages) == total else []
        except Exception:       # o PDFium abriu, mas o leitor de texto não: segue por OCR
            nativas = []
        feitas, trava, vagas, vistas = [0], threading.Lock(), threading.Semaphore(ocr.PARALELO + 2), {}
        preparado = [False]

        def pronta():
            with trava:
                feitas[0] += 1
                andamento(feitas[0], total)

        def reconhecer(pagina, palavras, laterais, recortes, dpi):
            """Roda em paralelo: OCR dos recortes e montagem das linhas da página."""
            try:
                inteira = recortes[0][0] is None
                soma = peso = 0
                for ordem, (area, img) in enumerate(recortes):
                    if cancelar.is_set():
                        raise Cancelado
                    chave = hashlib.sha1(img.tobytes()).digest() if area else None
                    achado = vistas.get(chave) if area else None
                    if achado is None:
                        achado = ocr.ler(img, opcoes["idioma"], dpi, cancelar)
                        if area:
                            vistas[chave] = achado
                    lidas, conf, tamanho, falta, _ = achado
                    if inteira:
                        pagina.largura, pagina.altura = tamanho
                        pagina.ocr = True
                        pagina.sem_texto = not lidas or (conf < 30 and len(lidas) < 8)
                        if pagina.sem_texto:
                            lidas = []
                    elif not lidas:
                        continue
                    elif conf < 40 and (len(lidas) < 8 or (area[2] - area[0]) * (area[3] - area[1])
                                        < 0.4 * pagina.largura * pagina.altura):
                        pagina.avisos.append("[imagem sem texto legível]")
                        continue
                    if falta and AVISO_FALTA not in pagina.avisos:
                        pagina.avisos.append(AVISO_FALTA)
                    ox, oy = area[:2] if area else (0, 0)
                    palavras = palavras + [Palavra(p.texto, p.x0 + ox, p.y0 + oy, p.x1 + ox, p.y1 + oy, p.tamanho,
                                                   linha=p.linha + 10000 * ordem)
                                           for p in lidas]
                    n = sum(len(p.texto) for p in lidas)
                    soma, peso = soma + conf * n, peso + n
                if peso:
                    pagina.ocr = True
                    pagina.confianca = soma / peso
                pagina.blocos = estrutura.linhas(palavras, laterais)
                if not pagina.blocos:
                    pagina.sem_texto = True
                pronta()
            finally:
                vagas.release()

        paginas, tarefas = [], []
        for i in range(total):
            if cancelar.is_set():
                raise Cancelado
            for t in tarefas:   # um erro em qualquer página aparece logo
                if t.done():
                    t.result()
            tarefas = [t for t in tarefas if not t.done()]
            with _pdfium:
                pg_img = doc[i]
                largura, altura = pg_img.get_size()
                pagina = Pagina(i + 1, largura, altura)
                paginas.append(pagina)
                palavras, laterais, areas, curvas, corrompido = [], [], [], 0, False
                if nativas:
                    try:
                        pg = nativas[i]
                        caixa = pg.cropbox
                        dx, dy = max(0, caixa[0]), max(0, caixa[1])
                        if tuple(caixa) != tuple(pg.bbox):
                            pg = pg.crop(caixa, strict=False)
                        areas = _imagens(pg, dx, dy, largura, altura)
                        if opcoes["ocr"] != "todas":
                            pg = _sem_duplicadas(pg)
                            retas = pg.filter(lambda o: o["object_type"] != "char" or o["upright"])
                            palavras = _extrair(retas, dx, dy)
                            laterais = _laterais(pg, dx, dy)
                            curvas = len(pg.curves)
                            corrompido = not _legivel(" ".join(p.texto for p in palavras))
                            if not corrompido:
                                palavras = _tabelas(retas, palavras, dx, dy)
                    except Exception:
                        palavras, laterais, corrompido = [], [], True
                    finally:
                        nativas[i].close()
                poucas = len(palavras) < 15
                recortes, dpi = [], ocr.DPI
                if corrompido or (not palavras and not (laterais and not areas and curvas < 200)):
                    if not corrompido and _em_branco(_imagem(pg_img, 72)[0]):
                        pagina.branca = True
                    else:
                        img, dpi = _imagem(pg_img, ocr.DPI)
                        recortes = [(None, img)]
                        palavras = []
                        if laterais and not corrompido:     # o carimbo lateral já foi lido
                            _apagar(img, [p for l in laterais for p in l], dpi)
                        else:
                            laterais = []
                else:
                    if poucas and curvas >= 200:            # texto convertido em desenho
                        areas = [[0, 0, largura, altura]]
                    areas = [a for a in areas if not _ja_pesquisavel(a, palavras)]
                    if areas and _invisivel(pg_img) >= 5:
                        areas = []
                    if areas:
                        img, dpi = _imagem(pg_img, ocr.DPI)
                        _apagar(img, palavras + [p for l in laterais for p in l], dpi)
                        k = dpi / 72
                        recortes = [(a, img.crop([round(v * k) for v in a])) for a in areas]
                        recortes = [r for r in recortes if not _em_branco(r[1])]
                pg_img.close()
            if recortes:
                if not preparado[0]:
                    ocr.preparar(opcoes["idioma"])
                    preparado[0] = True
                while not vagas.acquire(timeout=0.3):
                    if cancelar.is_set():
                        raise Cancelado
                tarefas.append(executor.submit(reconhecer, pagina, palavras, laterais, recortes, dpi))
            else:
                pagina.blocos = estrutura.linhas(palavras, laterais)
                pronta()
        for t in tarefas:
            t.result()
        return Documento(_titulo(doc), paginas, total, _marcadores(doc))
    except BaseException:
        cancelar_ocr = cancelar.is_set()
        cancelar.set()          # encerra os OCR em curso
        executor.shutdown(wait=True, cancel_futures=True)
        if not cancelar_ocr:
            cancelar.clear()
        raise
    finally:
        executor.shutdown(wait=True)
        if plumber:
            plumber.close()
        doc.close()


def _apagar(img, palavras, dpi):
    """Cobre de branco o que já foi lido do texto nativo, para o OCR não repetir."""
    d, k = ImageDraw.Draw(img), dpi / 72
    for p in palavras:
        d.rectangle([(p.x0 - 1) * k, (p.y0 - 1) * k, (p.x1 + 1) * k, (p.y1 + 1) * k], fill=255)
