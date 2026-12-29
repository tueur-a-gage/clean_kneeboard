"""Dossier d'installation de DCS, sous l'aperçu, et fenêtre pour le choisir."""
import os
import tkinter as tk
from tkinter import filedialog

from clean_kneeboard.metier import dossier_dcs_depuis


# Demande le dossier d'installation de DCS, à partir du dossier actuel s'il existe. Si l'utilisateur
# choisit Mods ou Mods\terrains, c'est le dossier de DCS au-dessus qui est retenu.
# Chaîne vide s'il annule.
def demander_dossier_dcs(parent, actuel):
    dossier = filedialog.askdirectory(
        parent=parent,
        title="Choisir le dossier d'installation de DCS World",
        initialdir=actuel if os.path.isdir(actuel) else None,
        mustexist=True,
    )
    return dossier_dcs_depuis(os.path.normpath(dossier)) if dossier else ""


class PanneauDossier:
    """Sur deux lignes : le dossier de DCS, puis le résultat de sa vérification et le bouton
    pour le changer. Un chemin plus long que largeur passe à la ligne."""

    def __init__(self, parent, palette, largeur, choisir_dossier):
        self.palette = palette
        self.valide = False
        self.cadre = tk.Frame(parent)
        ligne_dossier = tk.Frame(self.cadre)
        ligne_dossier.pack(fill=tk.X)
        tk.Label(ligne_dossier, text="Dossier DCS :").pack(side=tk.LEFT, anchor="n")
        self.label_dossier = tk.Label(ligne_dossier, text="", anchor="w", justify="left", wraplength=largeur - 110)
        self.label_dossier.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
        ligne_etat = tk.Frame(self.cadre)
        ligne_etat.pack(fill=tk.X, pady=(3, 0))
        self.bouton_dossier = tk.Button(ligne_etat, text="Changer de dossier…", command=choisir_dossier)
        self.bouton_dossier.pack(side=tk.RIGHT)
        self.label_etat = tk.Label(ligne_etat, text="", anchor="w")
        self.label_etat.pack(side=tk.LEFT, fill=tk.X, expand=True)

    def afficher(self, dossier, etat, valide):
        self.valide = valide
        self.label_dossier.config(text=dossier)
        self.label_etat.config(text=etat)
        self.appliquer_theme()

    def appliquer_theme(self):
        self.label_etat.config(fg=self.palette()["succes" if self.valide else "erreur"])
