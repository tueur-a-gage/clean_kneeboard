"""Fenêtre de gestion des mods : ceux dont les cartes sont conservées."""
import tkinter as tk

from clean_kneeboard.chemins import ICONE
from clean_kneeboard.interface.themes import colorer

AIDE = ("Les cartes des mods cochés ne sont jamais retirées.\n"
        "Pour ajouter ou retirer un mod de cette liste, modifier config.json, puis relancer l'application.")
SANS_MOD = "Aucun mod dans config.json."


class FenetreMods:
    """Une case à cocher par mod connu.

    sur_choix(mod, actif) est appelée dès qu'une case change : il n'y a rien à valider."""

    def __init__(self, parent, palette, sur_choix):
        self.parent = parent
        self.palette = palette
        self.sur_choix = sur_choix
        self.fenetre = None
        self.cases = []
        self.etats = []

    # Une seule fenêtre à la fois : si elle est déjà ouverte, elle repasse devant
    def ouvrir(self, mods):
        if self.fenetre and self.fenetre.winfo_exists():
            self.fenetre.lift()
            self.fenetre.focus_set()
            return
        self.fenetre = tk.Toplevel(self.parent)
        self.fenetre.title("Mods à conserver")
        self.fenetre.transient(self.parent)
        self.fenetre.resizable(False, False)
        try:
            self.fenetre.iconbitmap(ICONE)
        except tk.TclError:
            pass  # icône .ico lue seulement sous Windows ; Application signale déjà le problème
        self.fenetre.bind("<Escape>", lambda event: self.fermer())

        self.cases, self.etats = [], []
        for mod in mods:
            self.ajouter_case(mod)
        if not mods:
            tk.Label(self.fenetre, text=SANS_MOD, anchor="w").pack(fill=tk.X, padx=15, pady=(10, 0))
        tk.Label(self.fenetre, text=AIDE, anchor="w", justify="left", wraplength=400).pack(
            fill=tk.X, padx=15, pady=10)
        tk.Button(self.fenetre, text="Fermer", command=self.fermer).pack(pady=(0, 10))

        # Créée après l'application du thème : elle n'en a pas encore les couleurs
        colorer(self.fenetre, self.palette())
        self.fenetre.geometry(f"+{self.parent.winfo_rootx() + 60}+{self.parent.winfo_rooty() + 60}")
        self.fenetre.focus_set()

    def ajouter_case(self, mod):
        etat = tk.BooleanVar(self.fenetre, value=mod.actif)
        case = tk.Checkbutton(self.fenetre, text=f"{mod.nom} (cartes {mod.prefixe}…)", variable=etat, anchor="w",
                              command=lambda: self.sur_choix(mod, etat.get()))
        case.pack(fill=tk.X, padx=10, pady=(10 if not self.cases else 0, 0))
        self.cases.append(case)
        self.etats.append(etat)  # sans référence, Tk perdrait l'état de la case

    def fermer(self):
        self.fenetre.destroy()
