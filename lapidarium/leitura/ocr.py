"""OCR com o Tesseract, chamado diretamente, sem janela e com prioridade baixa."""
import csv
import hashlib
import io
import os
import re
import subprocess
import threading
import urllib.request

from .. import caminhos
from . import Cancelado, ErroLeitura, Palavra, preparo

DPI = 300
MAX_PIXELS = 26_000_000     # A4 a 300 dpi tem cerca de 9 milhões
ORIGEM = "https://github.com/tesseract-ocr/tessdata_best/raw/main/{}.traineddata"
CONFERENCIA = {
    "por": "711de9dbb8052067bd42f16b9119967f30bada80d57e2ef24f65d09f531adb04",
    "eng": "8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba",
    "osd": "9cf5d576fcc47564f11265841e5ca839001e7e6f38ff7f7aacf46d15a96b00ff",
}
FALTA = (25, 0.03)          # sinais que sobraram sem ler, em número e em proporção, para que a página receba o aviso
PARALELO = max(1, (os.cpu_count() or 2) // 2)
_SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
_trava = threading.Lock()


def preparar(idioma):
    """Confere o Tesseract e baixa, só na primeira vez, os dados de idioma que faltarem."""
    if not caminhos.tesseract():
        raise ErroLeitura("Este arquivo precisa de OCR, mas o Tesseract não está instalado neste computador.")
    with _trava:
        caminhos.TESSDATA.mkdir(parents=True, exist_ok=True)
        for nome in [*idioma.split("+"), "osd"]:
            destino = caminhos.TESSDATA / f"{nome}.traineddata"
            if destino.is_file():
                continue
            try:
                with urllib.request.urlopen(ORIGEM.format(nome), timeout=60) as r:
                    dados = r.read()
            except OSError:
                raise ErroLeitura("Não foi possível baixar os dados de idioma do OCR. "
                                  "Verifique a internet e tente de novo.") from None
            if hashlib.sha256(dados).hexdigest() != CONFERENCIA[nome]:
                raise ErroLeitura("Os dados de idioma do OCR vieram diferentes do esperado e foram recusados.")
            provisorio = destino.with_suffix(".tmp")
            provisorio.write_bytes(dados)
            os.replace(provisorio, destino)


def _tesseract(imagem, cancelar, *args):
    entrada = io.BytesIO()
    imagem.save(entrada, "PPM")
    p = subprocess.Popen(
        [str(caminhos.tesseract()), "stdin", "stdout", "--tessdata-dir", str(caminhos.TESSDATA), *args],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        creationflags=_SEM_JANELA, env={**os.environ, "OMP_THREAD_LIMIT": "1"})
    dados, espera = entrada.getvalue(), 0.0
    while True:
        try:
            saida, _ = p.communicate(dados, timeout=0.3)
            return saida.decode("utf-8", "replace") if p.returncode == 0 else ""
        except subprocess.TimeoutExpired:
            dados, espera = None, espera + 0.3      # a entrada já foi entregue na primeira chamada
            if cancelar.is_set() or espera > 300:
                p.kill()
                p.communicate()
                if cancelar.is_set():
                    raise Cancelado from None
                return ""


# Os dados de português do Tesseract não têm "§" nem "ª": o primeiro sai como 8, $, & ou £; o segundo, como "º".
# A troca só é desfeita quando o que está em volta não deixa dúvida.
_ORDINAL = re.compile(r"\d{1,3}[º°]")
_FALSO = re.compile(r"[8$&£]{1,2}")
_ANTES = {"o", "do", "no", "ao", "os", "dos", "nos", "aos", "pelo", "pelos", "e", "ou", "a", "seu", "seus", "c/c", "ver",
          "segundo", "conforme", "cf.", "deste", "parágrafo", "parágrafos", "respectivo", "respectivos"}
_FEMININAS = {"vara", "varas", "câmara", "câmaras", "turma", "turmas", "seção", "sessão", "região", "instância", "via", "vias",
              "zona", "entrância", "circunscrição", "promotoria", "procuradoria", "defensoria", "delegacia", "companhia",
              "série", "edição", "classe", "audiência", "testemunha", "fase", "etapa", "parcela", "cláusula", "vez", "página",
              "parte", "folha", "alínea", "ré", "reclamada", "requerida", "autora", "semana", "quinzena", "geração"}


def _simbolos(linha):
    """Repõe "§" e "ª" numa linha lida. Recebe e devolve a lista de palavras."""
    t = list(linha)
    for i, p in enumerate(t):
        seguinte = t[i + 1] if i + 1 < len(t) else ""
        antes = t[i - 1].lower() if i else ""
        no_artigo = i > 1 and t[i - 2].lower().startswith("art") and re.fullmatch(r"\d+(\.\d+)?[º°]?(-[a-z])?,", antes)
        if _FALSO.fullmatch(p):
            contexto = not i or antes in _ANTES or antes[-1] in ",;:.(—–-" or not p.strip("$&£")
            if (_ORDINAL.match(seguinte) or seguinte.lower().startswith("únic")) and contexto \
                    or no_artigo and re.fullmatch(r"[1-9]\d[,.;)]?", seguinte):
                t[i] = "§" * len(p)
        elif m := re.fullmatch(r"([8$&£])(\d{1,2}[º°].*)", p):
            if no_artigo or m[1] != "8" and (not i or antes in _ANTES or antes[-1] in ",;:.("):
                t[i] = "§" + m[2]
        elif re.fullmatch(r"\d{1,3}[º°]", p) and seguinte.lower().strip(".,;:)") in _FEMININAS:
            t[i] = p[:-1] + "ª"
    return t


def _palavras(imagem, idioma, dpi, cancelar, modo="3"):
    """Lista de (palavra, x0, y0, x1, y1, altura da linha, número da linha, confiança), em pixels, e a confiança média."""
    tsv = _tesseract(imagem, cancelar, "-l", idioma, "--psm", modo, "--dpi", str(round(dpi)),
                     "-c", "tessedit_create_tsv=1")
    achadas, soma, peso, altura_linha, linhas = [], 0.0, 0, 0, {}
    for r in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r["level"] == "4":
            altura_linha = int(r["height"])
        texto = (r.get("text") or "").strip()
        if r["level"] != "5" or not texto:
            continue
        conf = float(r["conf"])
        # Só traços e manchas saem. Palavra certa pode vir com confiança zero (códigos, por exemplo):
        # descartá-la seria perder texto sem aviso.
        mancha = conf < 50 and not any(c.isalnum() for c in texto)
        if mancha and not ("por" in idioma and _FALSO.fullmatch(texto)):       # pode ser um "§": decide-se adiante
            continue
        x, y, l, a = (int(r[k]) for k in ("left", "top", "width", "height"))
        posicoes = linhas.setdefault(tuple(r.get(k) for k in ("block_num", "par_num", "line_num")), [])
        numero = achadas[posicoes[0]][6] if posicoes else len(linhas)
        posicoes.append(len(achadas))
        achadas.append((texto, x, y, x + l, y + a, altura_linha, numero, conf))
        if not mancha:
            soma += conf * len(texto)
            peso += len(texto)
    if "por" in idioma:
        for posicoes in linhas.values():
            lida = [achadas[i][0] for i in posicoes]
            # No começo da linha, o "§" também sai como "S", mas com confiança baixa; o "S" de verdade vem com alta.
            if achadas[posicoes[0]][7] < 60 and lida[0] in ("S", "S$", "$S") and _simbolos(["$", *lida[1:]])[0] == "§":
                lida[0] = "§"
            for i, texto in zip(posicoes, _simbolos(lida)):
                achadas[i] = (texto, *achadas[i][1:])
        achadas = [p for p in achadas if p[7] >= 50 or p[0].strip("§") == "" or any(c.isalnum() for c in p[0])]
    return achadas, (soma / peso if peso else 0.0)


def _completar(achadas, outra):
    """Acrescenta à leitura as palavras que só a outra viu, em lugar onde nada havia sido lido."""
    livre = lambda p: not any(min(p[3], q[3]) - max(p[1], q[1]) > 0.2 * (p[3] - p[1])
                              and min(p[4], q[4]) - max(p[2], q[2]) > 0.3 * (p[4] - p[2]) for q in achadas)
    novas = [p for p in outra if p[7] >= 60 and any(c.isalnum() for c in p[0]) and livre(p)]
    ultima = max((p[6] for p in achadas), default=0)
    return achadas + [(*p[:6], ultima + p[6], p[7]) for p in novas]


def _reler(imagem, idioma, dpi, cancelar, achadas, conf):
    """Se sobrou texto sem ler (sob carimbo, por exemplo), lê de novo com o fundo limpo, fica com a leitura melhor e a
    completa com o que só a outra viu. Devolve (palavras, confiança, se ainda falta texto)."""
    limpa = preparo.limpar(imagem)
    fora, parte = preparo.sem_ler(limpa, achadas, dpi)
    if fora < 6 or parte < 0.01:
        return achadas, conf, False
    letras = lambda ps: sum(c.isalnum() for p in ps for c in p[0])
    for modo in ("3", "6"):
        novas, nova = _palavras(limpa, idioma, dpi, cancelar, modo)
        if nova >= conf - 4 and letras(novas) * nova > 1.02 * letras(achadas) * conf:
            achadas, novas, conf = novas, achadas, nova
        achadas = _completar(achadas, novas)
        fora, parte = preparo.sem_ler(limpa, achadas, dpi)
        if fora < 6 or parte < 0.01:
            break
    return achadas, conf, fora >= FALTA[0] and parte >= FALTA[1]


def _em_pe(achadas):
    """Se as palavras estão mais altas que largas: a folha está deitada, ainda que a leitura tenha saído confiante."""
    longas = [p for p in achadas if len(p[0]) >= 4]
    return len(longas) >= 5 and sum(p[4] - p[2] > p[3] - p[1] for p in longas) > len(longas) / 2


def ler(imagem, idioma, dpi, cancelar, girar=True):
    """Lê a imagem. Devolve (palavras em pontos, confiança, tamanho da imagem em pontos, se pode faltar texto, giros).

    A página é endireitada antes. Só quando a leitura sai ruim, ou com as palavras em pé, é que se procura saber se ela
    está girada. Os giros são os que levaram da imagem recebida à lida: (graus, tamanho antes, tamanho depois),
    em pixels."""
    menor, maior = imagem.getextrema() if imagem.mode == "L" else (0, 255)
    if menor == maior:                          # página toda de uma cor: nada a ler
        return [], 0.0, (imagem.width * 72 / dpi, imagem.height * 72 / dpi), False, []
    original = imagem
    imagem, torta = preparo.endireitar(original)
    giros = [(torta, original.size, imagem.size)]
    achadas, conf = _palavras(imagem, idioma, dpi, cancelar)
    em_pe = _em_pe(achadas)
    if girar and (conf < 75 or len(achadas) < 5 or em_pe):
        osd = _tesseract(imagem, cancelar, "-l", "osd", "--psm", "0", "--dpi", str(round(dpi)))
        graus = next((int(l.split(":")[1]) for l in osd.splitlines() if l.startswith("Rotate:")), 0)
        if graus:
            deitada = original.rotate(-graus, expand=True, fillcolor=255)
            girada, torta = preparo.endireitar(deitada)
            novas, nova = _palavras(girada, idioma, dpi, cancelar)
            if (nova > conf or em_pe and nova > conf - 10) and len(novas) >= len(achadas) / 2:
                imagem, achadas, conf = girada, novas, nova
                giros = [(-graus, original.size, deitada.size), (torta, deitada.size, girada.size)]
    falta = False
    if len(achadas) >= 5:
        achadas, conf, falta = _reler(imagem, idioma, dpi, cancelar, achadas, conf)
    k = 72 / dpi
    palavras = [Palavra(t, x0 * k, y0 * k, x1 * k, y1 * k, max(4, (al or y1 - y0) * k * 0.8), linha=n)
                for t, x0, y0, x1, y1, al, n, _ in achadas]
    return palavras, conf, (imagem.width * k, imagem.height * k), falta, giros
