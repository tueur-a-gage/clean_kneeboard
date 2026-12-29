"""Thème, logo et icônes des statuts."""
import os
from tkinter import ttk

from PIL import Image, ImageOps, ImageTk

from clean_kneeboard.config import enregistrer_theme
from clean_kneeboard.fenetre import LIBELLES
from clean_kneeboard.images import DOSSIER_LOGOS, HAUTEUR_LIGNE, TAILLE_LOGO, dessiner_icone
from clean_kneeboard.metier import ILLISIBLE, NETTOYE
from clean_kneeboard.themes import THEMES, colorer, colorer_ttk


class Apparence:
    """Partie d'Application qui applique le thème choisi."""

    # Couleurs du thème courant
    def palette(self):
        return THEMES[self.theme].palette or self.palette_classique

    # Affiche le logo, réduit pour tenir dans TAILLE_LOGO
    def afficher_logo(self, fichier):
        try:
            with Image.open(os.path.join(DOSSIER_LOGOS, fichier)) as img:
                self.logo_img = ImageTk.PhotoImage(ImageOps.contain(img, TAILLE_LOGO, Image.LANCZOS))
        except Exception as e:
            print(f"Erreur chargement logo {fichier} : {e}")
            self.logo_img = None
        self.label_logo.config(image=self.logo_img or "")
        self.logo_affiche = fichier

    def appliquer_theme(self, nom):
        self.theme = nom
        palette = self.palette()
        colorer(self.root, palette)
        self.label_titre.config(fg=palette["titre"])
        self.label_message.config(fg=palette["erreur" if self.message_erreur else "succes"])
        self.label_etat_dossier.config(fg=palette["succes" if self.dossier_valide else "erreur"])
        theme_ttk = "clam" if THEMES[nom].palette else self.theme_ttk_systeme
        colorer_ttk(self.root, palette, theme_ttk, (self.combo_themes,))
        ttk.Style(self.root).configure("Treeview", rowheight=HAUTEUR_LIGNE)
        self.combo_themes.set(nom)
        self.afficher_logo(THEMES[nom].logo)
        self.dessiner_icones()

    # Icônes des statuts : la coche dans la couleur de réussite, la croix dans celle des erreurs,
    # les autres dans celle du texte
    def dessiner_icones(self):
        palette = self.palette()
        for statut in LIBELLES:
            couleur = palette[{NETTOYE: "succes", ILLISIBLE: "erreur"}.get(statut, "texte")]
            rvb = tuple(c // 257 for c in self.root.winfo_rgb(couleur))
            self.icones[statut] = ImageTk.PhotoImage(dessiner_icone(statut, rvb))
        for terrain in self.arbre_terrains.get_children():
            self.arbre_terrains.item(terrain, image=self.icones[self.compteurs[terrain].statut])
        for statut, label in self.labels_totaux.items():
            label.config(image=self.icones[statut])

    # Thème choisi dans la liste : appliqué tout de suite et mémorisé
    def theme_choisi(self, event=None):
        self.appliquer_theme(self.combo_themes.get())
        try:
            enregistrer_theme(self.theme)
        except OSError as e:
            self.afficher_message(f"Thème non mémorisé : {e}", erreur=True)
