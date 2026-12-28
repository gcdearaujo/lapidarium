"""Reúne em `recursos/` o que acompanha o programa: modelo, Tesseract, idiomas e licenças.

Tudo é baixado da origem e conferido pela impressão digital. Nada disto vai ao git."""
import hashlib
import importlib.metadata as metadados
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from compression import zstd
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pefile

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from lapidarium import afinidade  # noqa: E402
from lapidarium.leitura import ocr  # noqa: E402

RECURSOS = RAIZ / "recursos"
BAIXADOS = RAIZ / "build" / "baixados"
MODELO = "https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx/"
TESSERACT = "https://github.com/tesseract-ocr/tesseract/releases/download/5.5.6/tesseract-ocr-w64-setup-5.5.6.20261219"
CONFERENCIA = {
    TESSERACT + ".exe": "094084a2c183be3b2d834ae5e15a942ebb85695ea164b1364e50d650c931d7e8",
    TESSERACT + ".spdx.json": "a6c07334b7b1c1ace36bf34e449d35eb6425d49f344f92d506df080050ed9bc7",
    # só para abrir o pacote do Tesseract sem instalá-lo; não acompanha o programa
    "https://github.com/ip7z/7zip/releases/download/26.06/7z2606-x64.msi": "6dc822569e777d9a3ecd5ffcbc22b55600af87e6c5d9810a64e8566cf5a4af9f",
}
# Licença da biblioteca, quando o pacote de origem também traz programas sob GPL, que não são levados.
# Conferidas nos textos de cada pacote.
LICENCA_DA_BIBLIOTECA = {
    "gettext-runtime": "LGPL-2.1-or-later", "libidn2": "LGPL-3.0-or-later (escolhida entre LGPL-3.0 e GPL-2.0)",
    "libunistring": "LGPL-3.0-or-later (escolhida entre LGPL-3.0 e GPL-2.0)", "libiconv": "LGPL-2.1-or-later",
    "lz4": "BSD-2-Clause", "xz": "0BSD", "zstd": "BSD-3-Clause (escolhida entre BSD-3-Clause e GPL-2.0)",
    "bzip2": "bzip2-1.0.6", "libb2": "CC0-1.0", "libjpeg-turbo": "IJG, BSD-3-Clause e Zlib", "libpng": "libpng-2.0",
    "libtiff": "libtiff", "tesseract": "Apache-2.0",
}


# Textos que o pacote de origem não traz: buscados no projeto de cada um.
TEXTOS_A_PARTE = {
    "libidn2 - COPYING.LESSERv3.txt": "https://gitlab.com/libidn/libidn2/-/raw/v2.3.8/COPYING.LESSERv3",
    "libidn2 - COPYING.txt": "https://gitlab.com/libidn/libidn2/-/raw/v2.3.8/COPYING",
    "libidn2 - README.txt": "https://gitlab.com/libidn/libidn2/-/raw/v2.3.8/README.md",
    "giflib - COPYING.txt": "https://sourceforge.net/p/giflib/code/ci/6.1.3/tree/COPYING?format=raw",
    "libtiff - LICENSE.txt": "https://gitlab.com/libtiff/libtiff/-/raw/v4.7.2/LICENSE.md",
}
MIT = """Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""
# Componentes que declaram a licença MIT, mas não trazem o texto dela.
SEM_TEXTO = {
    "multilingual-e5-small": "multilingual-e5-small\nhttps://huggingface.co/intfloat/multilingual-e5-small\n"
                             "Autores: Liang Wang, Nan Yang, Xiaolong Huang, Linjun Yang, Rangan Majumder e Furu Wei\n",
    "proxy_tools": "proxy_tools\nhttps://github.com/jtushman/proxy_tools\nAutor: Jonathan Tushman\n",
}


def baixar(url, conferencia=None, nome=None):
    destino = BAIXADOS / (nome or url.rsplit("/", 1)[1])
    if not destino.is_file():
        BAIXADOS.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=120) as r:
            dados = r.read()
        destino.write_bytes(dados)
    if conferencia and hashlib.sha256(destino.read_bytes()).hexdigest() != conferencia:
        destino.unlink()
        raise SystemExit(f"Impressão digital diferente da esperada: {url}")
    return destino


def _copiar(url, conferencia, destino):
    if not destino.is_file() or hashlib.sha256(destino.read_bytes()).hexdigest() != conferencia:
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(baixar(url, conferencia), destino)


def carregadas(pasta):
    """O tesseract.exe e as bibliotecas da pasta que ele de fato carrega."""
    presentes = {p.name.lower(): p for p in pasta.iterdir() if p.suffix.lower() in (".dll", ".exe")}
    vistas, fila = {}, ["tesseract.exe"]
    while fila:
        nome = fila.pop()
        if nome in vistas or nome not in presentes:
            continue
        vistas[nome] = presentes[nome]
        pe = pefile.PE(str(presentes[nome]), fast_load=True)
        pe.parse_data_directories([pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                                   pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
        for tabela in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
            fila += [e.dll.decode().lower() for e in getattr(pe, tabela, [])]
        pe.close()
    return vistas


def tesseract():
    exe, spdx, msi = (baixar(u, c) for u, c in CONFERENCIA.items())
    aberto, sete = BAIXADOS / "tesseract", BAIXADOS / "7zip"
    if not (aberto / "tesseract.exe").is_file():
        subprocess.run(f'msiexec /a "{msi}" /qn TARGETDIR="{sete}"', check=True)
        subprocess.run([str(next(sete.rglob("7z.exe"))), "x", "-y", f"-o{aberto}", str(exe)], check=True, stdout=subprocess.DEVNULL)
    destino = RECURSOS / "tesseract"
    shutil.rmtree(destino, ignore_errors=True)
    destino.mkdir(parents=True)
    arquivos = carregadas(aberto)
    for origem in arquivos.values():
        shutil.copy2(origem, destino / origem.name)

    relacao = json.loads(spdx.read_text("utf-8"))
    pacotes, nomes = {p["SPDXID"]: p for p in relacao["packages"]}, {f["SPDXID"]: f["fileName"] for f in relacao["files"]}
    dono = {Path(nomes[r["relatedSpdxElement"]]).name.lower(): pacotes[r["spdxElementId"]] for r in relacao["relationships"]
            if r["relatedSpdxElement"] in nomes and r["spdxElementId"] in pacotes}
    usados = {}
    for nome, origem in arquivos.items():
        if nome not in dono:
            raise SystemExit(f"Biblioteca sem origem declarada: {nome}")
        p = dono[nome]
        curto = p["name"].removeprefix("mingw-w64-clang-x86_64-")
        licenca = LICENCA_DA_BIBLIOTECA.get(curto) or p["licenseDeclared"]
        if "jbig" in nome or licenca == "NOASSERTION" or re.search(r"(?<!L)GPL", licenca.split(" (")[0]):
            raise SystemExit(f"Biblioteca proibida no pacote: {nome} ({licenca})")
        usados.setdefault(curto, {"versao": p["versionInfo"], "licenca": licenca, "endereco": p.get("homepage") or p["downloadLocation"],
                                  "origem": p["downloadLocation"], "arquivos": []})["arquivos"].append(origem.name)

    licencas = RECURSOS / "licencas" / "tesseract"
    shutil.rmtree(licencas, ignore_errors=True)
    licencas.mkdir(parents=True)
    shutil.copyfile(aberto / "doc" / "LICENSE", licencas / "tesseract - LICENSE.txt")

    def textos(item):
        curto, d = item
        if not d["origem"].endswith(".pkg.tar.zst"):
            return
        with tarfile.open(fileobj=io.BytesIO(zstd.decompress(baixar(d["origem"]).read_bytes()))) as t:
            for m in t:
                if m.isfile() and "/share/licenses/" in m.name:
                    (licencas / f"{curto} - {Path(m.name).name}{'' if m.name.endswith('.txt') else '.txt'}").write_bytes(t.extractfile(m).read())
    with ThreadPoolExecutor(6) as executor:
        list(executor.map(textos, usados.items()))
    for nome, url in TEXTOS_A_PARTE.items():
        shutil.copyfile(baixar(url, nome=nome), licencas / nome)
    faltam = [c for c in usados if not list(licencas.glob(f"{c} - *"))]
    if faltam:
        raise SystemExit(f"Sem texto de licença: {faltam}")
    linhas = ["Tesseract OCR e as bibliotecas que ele carrega", "",
              "Arquivos sem alteração, retirados do instalador oficial do Tesseract para Windows:", TESSERACT + ".exe", "",
              "As bibliotecas sob LGPL estão em arquivos próprios (.dll), que podem ser trocados por outra versão compatível.",
              "O código-fonte de todas está em https://mirror.msys2.org/mingw/sources/ e no endereço de cada uma.", ""]
    for c, d in sorted(usados.items()):
        linhas += [f"{c} {d['versao']}", f"  arquivos: {', '.join(sorted(d['arquivos']))}", f"  licença: {d['licenca']}", f"  endereço: {d['endereco']}", ""]
    (licencas / "RELACAO.txt").write_text("\n".join(linhas), "utf-8")
    return usados


def licencas():
    """Textos integrais das licenças dos demais componentes."""
    destino = RECURSOS / "licencas"
    faltam = []
    for linha in (RAIZ / "requirements.txt").read_text("utf-8").split() + ["pyinstaller"]:
        nome = linha.split("==")[0]
        d = metadados.distribution(nome)
        texto_de_licenca = lambda f: (re.search(r"(licen[sc]e|copying|notice|authors)", f.name, re.I) and f.suffix.lower() != ".py"
                                      or "/licenses/" in str(f).replace("\\", "/"))
        achados = [f for f in d.files or [] if f.suffix.lower() != ".pyc" and texto_de_licenca(f)]
        if not achados and nome not in SEM_TEXTO:
            faltam.append(nome)
        for f in achados:
            alvo = destino / nome / re.sub(r"^.*?licenses/|^\.\./", "", str(f).replace("\\", "/")).replace("/", " - ")
            alvo.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f.locate(), alvo.with_name(alvo.name + ("" if alvo.suffix in (".txt", ".md", ".rst") else ".txt")))
    # componentes que não são pacotes do Python
    for nome, origem in {
        "python/LICENSE.txt": Path(sys.base_prefix) / "LICENSE.txt",
        "marcellus/OFL.txt": RAIZ / "assets" / "Marcellus-OFL.txt",
        "tessdata_best/LICENSE.txt": baixar("https://github.com/tesseract-ocr/tessdata_best/raw/main/LICENSE", nome="tessdata - LICENSE.txt"),
        "Lapidarium - LICENSE.txt": RAIZ / "LICENSE",
        "LICENCAS-DE-TERCEIROS.md": RAIZ / "LICENCAS-DE-TERCEIROS.md",
    }.items():
        (destino / nome).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origem, destino / nome)
    for nome, autoria in SEM_TEXTO.items():
        (destino / nome).mkdir(exist_ok=True)
        (destino / nome / "LICENSE.txt").write_text(f"{autoria}Licença declarada pelos autores: MIT\n\n{MIT}", "utf-8")
    webview2 = baixar("https://www.nuget.org/api/v2/package/Microsoft.Web.WebView2/1.0.3856.49", nome="webview2-1.0.3856.49.nupkg")
    with zipfile.ZipFile(webview2) as z:
        (destino / "webview2").mkdir(exist_ok=True)
        (destino / "webview2" / "LICENSE.txt").write_bytes(z.read("LICENSE.txt"))
    return faltam


if __name__ == "__main__":
    for nome, conferencia in afinidade.CONFERENCIA.items():
        _copiar(MODELO + nome, conferencia, RECURSOS / "modelo" / nome)
    for nome, conferencia in ocr.CONFERENCIA.items():
        _copiar(ocr.ORIGEM.format(nome), conferencia, RECURSOS / "tessdata" / f"{nome}.traineddata")
    shutil.rmtree(RECURSOS / "licencas", ignore_errors=True)
    for c, d in sorted(tesseract().items()):
        print(f"{c} {d['versao']}: {d['licenca']}")
    faltam = licencas()
    if faltam:
        raise SystemExit(f"Sem texto de licença: {faltam}")
