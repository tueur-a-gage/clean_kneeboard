@echo off
rem Lance l'application depuis les sources, quel que soit le dossier courant
cd /d "%~dp0"
py -3 affichage.py
