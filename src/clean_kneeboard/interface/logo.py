"""Logo de l'escadron du thème, ou de la 3rd Wing."""
import os
import tkinter as tk

from PIL import Image, ImageOps, ImageTk

from clean_kneeboard.chemins import DOSSIER_LOGOS

# Cadre où tient chaque logo, quelle que soit sa forme
TAILLE_LOGO = (112, 112)


class Logo:
    """Cadre de taille fixe : la fenêtre garde sa hauteur quel que soit le logo."""

    def __init__(self, parent):
        self.cadre = tk.Frame(parent, width=TAILLE_LOGO[0], height=TAILLE_LOGO[1])
        self.cadre.pack_propagate(False)
        self.label = tk.Label(self.cadre)
        self.label.pack(expand=True)
        self.image = None

    # Affiche le logo, réduit pour tenir dans TAILLE_LOGO
    def afficher(self, fichier):
        try:
            with Image.open(os.path.join(DOSSIER_LOGOS, fichier)) as img:
                self.image = ImageTk.PhotoImage(ImageOps.contain(img, TAILLE_LOGO, Image.LANCZOS))
        except Exception as e:
            print(f"Erreur chargement logo {fichier} : {e}")
            self.image = None
        self.label.config(image=self.image or "")
