"""OCR com o Tesseract, chamado diretamente, sem janela e com prioridade baixa."""
import csv
import hashlib
import io
import os
import subprocess
import threading
import urllib.request

from .. import caminhos
from . import Cancelado, ErroLeitura, Palavra

DPI = 300
ORIGEM = "https://github.com/tesseract-ocr/tessdata_best/raw/main/{}.traineddata"
CONFERENCIA = {
    "por": "711de9dbb8052067bd42f16b9119967f30bada80d57e2ef24f65d09f531adb04",
    "eng": "8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba",
    "osd": "9cf5d576fcc47564f11265841e5ca839001e7e6f38ff7f7aacf46d15a96b00ff",
}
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


def _palavras(imagem, idioma, dpi, cancelar):
    """Lista de (palavra, x0, y0, x1, y1, altura da linha), em pixels, e a confiança média."""
    tsv = _tesseract(imagem, cancelar, "-l", idioma, "--psm", "3", "--dpi", str(round(dpi)),
                     "-c", "tessedit_create_tsv=1")
    achadas, soma, peso, altura_linha = [], 0.0, 0, 0
    for r in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r["level"] == "4":
            altura_linha = int(r["height"])
        texto = (r.get("text") or "").strip()
        if r["level"] != "5" or not texto:
            continue
        conf = float(r["conf"])
        # Só traços e manchas saem. Palavra certa pode vir com confiança zero (códigos, por exemplo):
        # descartá-la seria perder texto sem aviso.
        if conf < 50 and not any(c.isalnum() for c in texto):
            continue
        x, y, l, a = (int(r[k]) for k in ("left", "top", "width", "height"))
        achadas.append((texto, x, y, x + l, y + a, altura_linha))
        soma += conf * len(texto)
        peso += len(texto)
    return achadas, (soma / peso if peso else 0.0)


def ler(imagem, idioma, dpi, cancelar, girar=True):
    """Lê a imagem. Devolve (palavras em pontos, confiança, tamanho da imagem em pontos).

    Só quando a leitura sai ruim é que se procura saber se a página está girada."""
    achadas, conf = _palavras(imagem, idioma, dpi, cancelar)
    if girar and (conf < 75 or len(achadas) < 5):
        osd = _tesseract(imagem, cancelar, "-l", "osd", "--psm", "0", "--dpi", str(round(dpi)))
        graus = next((int(l.split(":")[1]) for l in osd.splitlines() if l.startswith("Rotate:")), 0)
        if graus:
            girada = imagem.rotate(-graus, expand=True, fillcolor=255)
            novas, nova = _palavras(girada, idioma, dpi, cancelar)
            if nova > conf and len(novas) >= len(achadas) / 2:
                imagem, achadas, conf = girada, novas, nova
    k = 72 / dpi
    palavras = [Palavra(t, x0 * k, y0 * k, x1 * k, y1 * k, max(4, (al or y1 - y0) * k * 0.8))
                for t, x0, y0, x1, y1, al in achadas]
    return palavras, conf, (imagem.width * k, imagem.height * k)
