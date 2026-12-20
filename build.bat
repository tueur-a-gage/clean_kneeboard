@echo off
rem Génère dist\CleanKneeboard.exe à partir de CleanKneeboard.spec
cd /d "%~dp0"
pyinstaller --clean --noconfirm CleanKneeboard.spec
