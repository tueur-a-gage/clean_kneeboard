"""Ligne du haut : le titre, le choix du thème et le numéro de version."""
import tkinter as tk
from tkinter import ttk

from clean_kneeboard.interface.themes import THEMES
from clean_kneeboard.version import VERSION

TITRE = "Gestion des kneeboards de terrain"


# Numéro de version affiché en haut à droite
def texte_version():
    return "by Tag, " + ("version de développement" if VERSION == "dev" else f"version {VERSION}")


class Entete:
    """Le titre à gauche, le choix du thème aligné sur la colonne des cartes, la version à droite.

    sur_theme(nom) est appelée quand l'utilisateur choisit un thème."""

    def __init__(self, parent, palette, sur_theme):
        self.palette = palette
        self.cadre = tk.Frame(parent)
        self.cadre.grid_columnconfigure(2, weight=1)
        self.label_titre = tk.Label(self.cadre, text=TITRE, font=("Helvetica", 14, "bold"))
        self.label_titre.grid(row=0, column=0, sticky="w")
        ligne_theme = tk.Frame(self.cadre)
        ligne_theme.grid(row=0, column=1, sticky="w")
        tk.Label(ligne_theme, text="Thème :").pack(side=tk.LEFT, padx=(0, 5))
        self.combo_themes = ttk.Combobox(ligne_theme, values=list(THEMES), state="readonly", width=15)
        self.combo_themes.pack(side=tk.LEFT)
        self.combo_themes.bind("<<ComboboxSelected>>", lambda event: sur_theme(self.combo_themes.get()))
        self.label_version = tk.Label(self.cadre, text=texte_version(), anchor="e")
        self.label_version.grid(row=0, column=2, sticky="e")

    # Place le choix du thème à cette distance du bord gauche : le titre occupe la première
    # colonne. Un titre plus large pousse le thème vers la droite.
    def aligner_theme(self, distance):
        # À la fermeture, la ligne du haut est détruite avant la colonne des cartes
        if self.cadre.winfo_exists():
            self.cadre.grid_columnconfigure(0, minsize=distance)

    def appliquer_theme(self, nom):
        self.label_titre.config(fg=self.palette()["titre"])
        self.combo_themes.set(nom)
