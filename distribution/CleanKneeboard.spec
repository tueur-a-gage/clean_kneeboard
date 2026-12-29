# -*- mode: python ; coding: utf-8 -*-
# Configuration PyInstaller utilisée par scripts/build.bat et par GitHub Actions.
# Les chemins sont relatifs à ce fichier. Les images gardent leur place dans le paquet : l'application
# les cherche à côté de son code.

import os

a = Analysis(
    ["../src/clean_kneeboard/__main__.py"],
    # pathex est relatif au dossier courant : SPECPATH donne celui de ce fichier
    pathex=[os.path.join(SPECPATH, "..", "src")],
    datas=[("../src/clean_kneeboard/ressources", "clean_kneeboard/ressources")],
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="CleanKneeboard",
    console=False,
    version="version.txt",
    icon=["../src/clean_kneeboard/ressources/icone.ico"],
)
