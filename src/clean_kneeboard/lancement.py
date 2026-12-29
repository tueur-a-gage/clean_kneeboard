"""Ouverture de l'application."""
import os
import tkinter as tk

from clean_kneeboard.config import charger_dossier, charger_prefixes, charger_theme, completer_config
from clean_kneeboard.interface.application import Application
from clean_kneeboard.interface.signalement import SignalerErreur
from clean_kneeboard.metier import definir_prefixes_conserves


# Ouvre l'application, et rend la main à sa fermeture
def lancer():
    # Création de la fenêtre principale
    root = tk.Tk()
    root.report_callback_exception = SignalerErreur(root)
    try:
        completer_config()
    except OSError as e:
        print(f"config.json non complété : {e}")
    prefixes, erreur_config = charger_prefixes()
    definir_prefixes_conserves(prefixes)
    app = Application(root, charger_dossier(), charger_theme(), erreur_config)

    # Centrer la fenêtre principale
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")

    # Dossier absent : le demander dès l'ouverture de la fenêtre
    if not os.path.isdir(app.installation.base_dir):
        root.after(200, app.demander_dossier)

    root.mainloop()
