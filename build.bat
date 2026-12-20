pyinstaller --onefile --noconsole ^
    --add-data "*.py;." ^
    --add-data "*.png;." ^
    --add-data "*.ico;." ^
    --version-file version.txt ^
    --name "CleanKneeboard" ^
    --icon dcs_icon.ico ^
    affichage.py
