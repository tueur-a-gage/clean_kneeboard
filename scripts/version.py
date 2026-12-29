"""Met le numéro de version dans version.txt, lu par PyInstaller, et dans version.py,
affiché par l'application.

Usage : python scripts/version.py 1.2.3
"""
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER = RACINE / "distribution" / "version.txt"
FICHIER_PY = RACINE / "src" / "clean_kneeboard" / "version.py"


def ecrire_version(version):
    numeros = version.split(".") + ["0"]
    contenu = FICHIER.read_text(encoding="utf-8")
    contenu = re.sub(r"(filevers|prodvers)=\([^)]*\)", rf"\1=({', '.join(numeros)})", contenu)
    contenu = re.sub(r"u'(FileVersion|ProductVersion)', u'[^']*'", rf"u'\1', u'{version}'", contenu)
    FICHIER.write_text(contenu, encoding="utf-8")

    contenu = FICHIER_PY.read_text(encoding="utf-8")
    contenu = re.sub(r'^VERSION = "[^"]*"$', f'VERSION = "{version}"', contenu, flags=re.MULTILINE)
    FICHIER_PY.write_text(contenu, encoding="utf-8")


def main():
    version = sys.argv[1].removeprefix("v") if len(sys.argv) > 1 else ""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit(f"Version invalide : {version!r} (attendu : 1.2.3 ou v1.2.3)")
    ecrire_version(version)
    print(f"version.txt et version.py : {version}")


if __name__ == "__main__":
    main()
