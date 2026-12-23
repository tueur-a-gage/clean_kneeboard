# -*- mode: python ; coding: utf-8 -*-
# Configuration PyInstaller utilisée par build.bat et par GitHub Actions.
# Les images sont lues par affichage.py à l'exécution.
#
# Deux formes sont générées à partir du même code :
# - dist/CleanKneeboard.exe : un seul fichier, qui se décompresse à chaque lancement ;
# - dist/CleanKneeboard/ : un dossier, sans décompression (essai de l'issue #50, non publié).

a = Analysis(
    ["affichage.py"],
    datas=[("logos", "logos"), ("icone.ico", ".")],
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
    icon=["icone.ico"],
)

exe_dossier = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="CleanKneeboard",
    console=False,
    version="version.txt",
    icon=["icone.ico"],
)
COLLECT(exe_dossier, a.binaries, a.datas, name="CleanKneeboard")
