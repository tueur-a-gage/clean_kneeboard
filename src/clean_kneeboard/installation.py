"""Installation de DCS : son dossier, ses terrains, et les textes qui décrivent son état."""
import os

from clean_kneeboard.metier import ILLISIBLE, RIEN_A_GERER, compter, dossier_terrains, lister_terrains


class Installation:
    """Dossier d'installation de DCS et terrains qu'il contient, lus à la création.

    Un dossier illisible n'est pas une erreur : l'utilisateur doit pouvoir en choisir un autre."""

    def __init__(self, dossier):
        self.dossier = dossier
        self.base_dir = dossier_terrains(dossier)
        self.terrains = []
        self.erreur = ""
        try:
            self.terrains = lister_terrains(self.base_dir)
        except OSError as e:
            self.erreur = str(e)

    # Compteurs des fiches de chaque terrain
    def compter(self):
        return {t: compter(self.base_dir, t) for t in self.terrains}

    # Texte affiché sous le chemin du dossier, et si le dossier est valide
    def etat(self):
        if not self.dossier:
            return "✖ Aucun dossier choisi", False
        if not os.path.isdir(self.dossier):
            return "✖ Dossier introuvable", False
        if not os.path.isdir(self.base_dir):
            return "✖ Mods\\terrains introuvable : ce n'est pas un dossier DCS", False
        if self.erreur:
            return "✖ Mods\\terrains ne peut pas être lu", False
        pluriel = "s" if len(self.terrains) > 1 else ""
        texte = f"✔ {len(self.terrains)} terrain{pluriel} trouvé{pluriel}"
        if self.terrains:
            # Terrains avec des cartes de DCS, présentes ou retirées
            avec_cartes = sum(c.statut not in (RIEN_A_GERER, ILLISIBLE) for c in self.compter().values())
            texte += f", {avec_cartes or 'aucun'} avec des cartes"
        return texte, True

    # Explique pourquoi la liste des terrains est vide, et que faire
    def message_aucun_terrain(self):
        if not self.dossier:
            return "Dossier de DCS World non trouvé.\nCliquez sur « Changer de dossier… » pour le choisir."
        if not os.path.isdir(self.dossier):
            return f"Dossier introuvable : {self.dossier}\nCliquez sur « Changer de dossier… »."
        if not os.path.isdir(self.base_dir):
            return (f"Pas de dossier Mods\\terrains dans {self.dossier}\n"
                    "Choisissez le dossier d'installation de DCS World, par exemple S:\\DCS World.")
        if self.erreur:
            return f"Lecture des terrains impossible : {self.erreur}\nCliquez sur « Changer de dossier… »."
        if not self.terrains:
            return f"Aucun terrain dans {self.base_dir}"
        return (f"Aucun terrain avec des kneeboards dans {self.base_dir}\n"
                "Vérifiez le dossier ou décochez « Masquer les terrains sans rien à gérer ».")
