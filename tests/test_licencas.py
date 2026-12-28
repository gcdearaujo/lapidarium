import importlib.metadata as metadados
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def test_nenhum_componente_proibido():
    instalados = {re.sub(r"[-_.]+", "-", d.name).lower(): d for d in metadados.distributions()}
    assert not set(instalados) & {"pymupdf", "pymupdfb", "fitz", "ocrmypdf", "ghostscript"}
    for nome, d in instalados.items():
        if nome.startswith("pyinstaller"):      # exceção prevista: só monta o executável, com licença que o permite
            continue
        m = d.metadata
        licenca = " ".join([m.get("License-Expression") or "", (m.get("License") or "")[:200],
                            *[c for c in m.get_all("Classifier") or [] if c.startswith("License")]])
        assert not re.search(r"\bA?GPL|Affero|(?<!Lesser )General Public", licenca), nome
    registro = (RAIZ / "LICENCAS-DE-TERCEIROS.md").read_text("utf-8").lower()
    for linha in (RAIZ / "requirements.txt").read_text("utf-8").split():
        assert f"| {linha.split('==')[0].lower()} " in registro, linha
