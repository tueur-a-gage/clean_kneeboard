# -*- mode: python ; coding: utf-8 -*-
# Configuration PyInstaller utilisée par build.bat et par GitHub Actions.
# Les images sont lues par affichage.py à l'exécution.

a = Analysis(
    ["affichage.py"],
    datas=[("JollyRoger.png", "."), ("dcs_icon.ico", ".")],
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
    icon=["dcs_icon.ico"],
)
