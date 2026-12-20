"""Met le numéro de version dans version.txt, lu par PyInstaller.

Usage : python scripts/version.py 1.2.3
"""
import re
import sys
from pathlib import Path

FICHIER = Path(__file__).resolve().parent.parent / "version.txt"


def main():
    version = sys.argv[1].removeprefix("v") if len(sys.argv) > 1 else ""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit(f"Version invalide : {version!r} (attendu : 1.2.3 ou v1.2.3)")
    numeros = version.split(".") + ["0"]
    contenu = FICHIER.read_text(encoding="utf-8")
    contenu = re.sub(r"(filevers|prodvers)=\([^)]*\)", rf"\1=({', '.join(numeros)})", contenu)
    contenu = re.sub(r"u'(FileVersion|ProductVersion)', u'[^']*'", rf"u'\1', u'{version}'", contenu)
    FICHIER.write_text(contenu, encoding="utf-8")
    print(f"version.txt : {version}")


if __name__ == "__main__":
    main()
