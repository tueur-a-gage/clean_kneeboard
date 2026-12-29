@echo off
rem Lance l'application depuis les sources, quel que soit le dossier courant
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
py -3 -m clean_kneeboard
