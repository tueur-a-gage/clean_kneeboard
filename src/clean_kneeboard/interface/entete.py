"""Ligne du haut : le titre, le choix du thème, le bouton des mods, l'alerte sans mod et la version."""
import tkinter as tk
from tkinter import ttk

from clean_kneeboard.interface.infobulle import InfoBulle
from clean_kneeboard.interface.themes import THEMES
from clean_kneeboard.version import VERSION

TITRE = "Gestion des kneeboards de terrain"
ALERTE_SANS_MOD = "Pas de mods configurés"


# Numéro de version affiché en haut à droite
def texte_version():
    return "version de développement" if VERSION == "dev" else f"version {VERSION}"


class Entete:
    """Le titre à gauche, le choix du thème aligné sur la colonne des cartes, la version à droite.
    Entre le thème et la version, une alerte tant qu'aucun mod n'est configuré.

    sur_theme(nom) est appelée quand l'utilisateur choisit un thème, ouvrir_mods() quand il
    clique sur le bouton des mods."""

    def __init__(self, parent, palette, sur_theme, ouvrir_mods):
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
        self.bouton_mods = tk.Button(ligne_theme, text="Mods…", command=ouvrir_mods)
        self.bouton_mods.pack(side=tk.LEFT, padx=(10, 0))
        InfoBulle(self.bouton_mods, "Choisir les mods dont les cartes sont conservées", palette)
        # Sans « sticky », l'alerte est centrée dans sa colonne, qui prend la place restante
        self.label_alerte = tk.Label(self.cadre, text="", font=("Helvetica", 10, "bold"))
        self.label_alerte.grid(row=0, column=2)
        self.label_version = tk.Label(self.cadre, text=texte_version(), anchor="e")
        self.label_version.grid(row=0, column=3, sticky="e")

    # Place le choix du thème à cette distance du bord gauche : le titre occupe la première
    # colonne. Un titre plus large pousse le thème vers la droite.
    def aligner_theme(self, distance):
        # À la fermeture, la ligne du haut est détruite avant la colonne des cartes
        if self.cadre.winfo_exists():
            self.cadre.grid_columnconfigure(0, minsize=distance)

    def signaler_mods(self, configures):
        self.label_alerte.config(text="" if configures else ALERTE_SANS_MOD)

    def appliquer_theme(self, nom):
        self.label_titre.config(fg=self.palette()["titre"])
        self.label_alerte.config(fg=self.palette()["erreur"])
        self.combo_themes.set(nom)
