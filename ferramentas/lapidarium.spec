# Montagem do executável (PyInstaller, modo pasta). Chamado pelo build.ps1.
from pathlib import Path

RAIZ = Path(SPECPATH).parent
analise = Analysis(
    [str(RAIZ / "Lapidarium.pyw")],
    pathex=[str(RAIZ)],
    datas=[(str(RAIZ / "ui"), "ui"), (str(RAIZ / "docs" / "manual"), "docs/manual"), (str(RAIZ / "recursos"), "recursos"),
           (str(RAIZ / "LICENCAS-DE-TERCEIROS.md"), "."), (str(RAIZ / "lapidarium" / "leitura" / "office.ps1"), "lapidarium/leitura"),
           *((str(RAIZ / "assets" / n), "assets") for n in ("simbolo.svg", "lapidarium.ico", "Marcellus-Regular.ttf", "Marcellus-OFL.txt"))],
    excludes=["tkinter", "pytest", "reportlab", "pefile", "setuptools", "pip", "PyInstaller", "onnxruntime.tools",
              "onnxruntime.transformers", "onnxruntime.quantization", "numpy.f2py", "IPython", "PyQt5", "PyQt6", "PySide6", "gi"],
)
# o Tesseract já vem com as bibliotecas dele, em pasta própria: nada dele é espalhado pelo pacote
analise.binaries = [b for b in analise.binaries if not b[0].lower().endswith(".jar")]
analise.datas = [d for d in analise.datas if not d[0].lower().endswith(".jar")]
exe = EXE(PYZ(analise.pure), analise.scripts, exclude_binaries=True, name="Lapidarium", console=False, upx=False,
          icon=str(RAIZ / "assets" / "lapidarium.ico"), version=str(RAIZ / "build" / "versao.txt"))
COLLECT(exe, analise.binaries, analise.datas, name="Lapidarium", upx=False)
