"""Choix et vérification du dossier d'installation de DCS."""
import os
from tkinter import filedialog, messagebox

from clean_kneeboard.config import enregistrer_dossier
from clean_kneeboard.metier import (
    ILLISIBLE,
    RIEN_A_GERER,
    compter,
    dossier_dcs_depuis,
    dossier_terrains,
    lister_terrains,
)


class ChoixDossier:
    """Partie d'Application qui gère le dossier de DCS et ses terrains."""

    # Terrains du dossier de DCS. Un dossier illisible n'arrête pas l'application :
    # l'utilisateur doit pouvoir en choisir un autre.
    def charger_terrains(self):
        self.erreur_terrains = ""
        try:
            self.terrains = lister_terrains(self.base_dir)
        except OSError as e:
            self.terrains = []
            self.erreur_terrains = str(e)

    def message_aucun_terrain(self):
        if not self.dossier_dcs:
            return "Dossier de DCS World non trouvé.\nCliquez sur « Changer de dossier… » pour le choisir."
        if not os.path.isdir(self.dossier_dcs):
            return f"Dossier introuvable : {self.dossier_dcs}\nCliquez sur « Changer de dossier… »."
        if not os.path.isdir(self.base_dir):
            return (f"Pas de dossier Mods\\terrains dans {self.dossier_dcs}\n"
                    "Choisissez le dossier d'installation de DCS World, par exemple S:\\DCS World.")
        if self.erreur_terrains:
            return f"Lecture des terrains impossible : {self.erreur_terrains}\nCliquez sur « Changer de dossier… »."
        if not self.terrains:
            return f"Aucun terrain dans {self.base_dir}"
        return (f"Aucun terrain avec des kneeboards dans {self.base_dir}\n"
                "Vérifiez le dossier ou décochez « Masquer les terrains sans rien à gérer ».")

    # À l'ouverture, sans dossier utilisable : le demander. Si aucun dossier n'est mémorisé
    # ni trouvé dans le registre, une erreur explique d'abord pourquoi.
    def demander_dossier(self):
        if not self.dossier_dcs:
            messagebox.showerror("Dossier de DCS World non trouvé",
                                 "L'installation de DCS World n'a pas été trouvée sur ce PC.\n\n"
                                 "Choisissez vous-même son dossier d'installation, celui qui contient Mods\\terrains.",
                                 parent=self.root)
        self.choisir_dossier()

    # Demande le dossier d'installation de DCS et le mémorise. Si l'utilisateur choisit
    # Mods ou Mods\terrains, c'est le dossier de DCS au-dessus qui est retenu.
    def choisir_dossier(self):
        dossier = filedialog.askdirectory(
            parent=self.root,
            title="Choisir le dossier d'installation de DCS World",
            initialdir=self.dossier_dcs if os.path.isdir(self.dossier_dcs) else None,
            mustexist=True,
        )
        if not dossier:
            return
        self.changer_dossier(dossier_dcs_depuis(os.path.normpath(dossier)))
        try:
            enregistrer_dossier(self.dossier_dcs)
        except OSError as e:
            messagebox.showwarning("Dossier non mémorisé",
                                   f"Le dossier sera à choisir de nouveau au prochain lancement.\n\n{e}")

    def changer_dossier(self, dossier_dcs):
        self.dossier_dcs = dossier_dcs
        self.base_dir = dossier_terrains(dossier_dcs)
        self.charger_terrains()
        self.label_dossier.config(text=dossier_dcs)
        self.afficher_etat_dossier()
        self.mettre_a_jour_listes()

    # Vérifie le dossier de DCS : renvoie le texte affiché à côté du chemin, et s'il est valide
    def etat_dossier(self):
        if not self.dossier_dcs:
            return "✖ Aucun dossier choisi", False
        if not os.path.isdir(self.dossier_dcs):
            return "✖ Dossier introuvable", False
        if not os.path.isdir(self.base_dir):
            return "✖ Mods\\terrains introuvable : ce n'est pas un dossier DCS", False
        if self.erreur_terrains:
            return "✖ Mods\\terrains ne peut pas être lu", False
        pluriel = "s" if len(self.terrains) > 1 else ""
        texte = f"✔ {len(self.terrains)} terrain{pluriel} trouvé{pluriel}"
        if self.terrains:
            # Terrains avec des cartes de DCS, présentes ou retirées
            avec_cartes = sum(compter(self.base_dir, t).statut not in (RIEN_A_GERER, ILLISIBLE) for t in self.terrains)
            texte += f", {avec_cartes or 'aucun'} avec des cartes"
        return texte, True

    def afficher_etat_dossier(self):
        texte, self.dossier_valide = self.etat_dossier()
        self.label_etat_dossier.config(text=texte, fg=self.palette()["succes" if self.dossier_valide else "erreur"])
