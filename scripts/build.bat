@echo off
rem Génère dist\CleanKneeboard.exe à partir de distribution\CleanKneeboard.spec
cd /d "%~dp0.."
pyinstaller --clean --noconfirm distribution\CleanKneeboard.spec
