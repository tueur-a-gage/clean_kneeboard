"""Aperçu de la fiche sélectionnée."""
import os
import tkinter as tk

from PIL import Image, ImageOps, ImageTk

from clean_kneeboard.interface.themes import colorer

# Taille du cadre d'aperçu, et taille maximale de l'image, qui doit laisser
# la place à la bordure et au titre du cadre
TAILLE_CADRE_APERCU = (520, 700)
TAILLE_MAX_APERCU = (500, 670)
EXTENSIONS_IMAGES = (".png", ".jpg", ".jpeg")


# Agrandit ou réduit l'image pour qu'elle tienne dans l'aperçu, sans la déformer
def redimensionner_apercu(image):
    return ImageOps.contain(image, TAILLE_MAX_APERCU, Image.LANCZOS)


class Apercu:
    """Cadre en portrait, comme les cartes. Il garde sa taille quel que soit son contenu."""

    def __init__(self, parent, palette):
        self.palette = palette
        self.image = None
        self.cadre = tk.LabelFrame(parent, text="Aperçu du fichier sélectionné",
                                   width=TAILLE_CADRE_APERCU[0], height=TAILLE_CADRE_APERCU[1])
        self.cadre.pack_propagate(False)
        self.vider()

    # Remplace la fiche par un texte, au centre du cadre
    def vider(self):
        self.supprimer_contenu()
        label = tk.Label(self.cadre, text="Aucun fichier sélectionné", anchor="center")
        label.place(relx=0.5, rely=0.5, anchor="center")
        colorer(self.cadre, self.palette())

    def afficher(self, chemin_fichier):
        self.supprimer_contenu()
        if os.path.splitext(chemin_fichier)[1].lower() in EXTENSIONS_IMAGES:
            try:
                # Adapter l'image au cadre sans la déformer, puis fermer le fichier :
                # sous Windows, un fichier ouvert ne peut pas être supprimé
                with Image.open(chemin_fichier) as originale:
                    image = redimensionner_apercu(originale)
                # Tkinter ne garde pas de référence à l'image : sans self.image, elle disparaîtrait
                self.image = ImageTk.PhotoImage(image)
                tk.Label(self.cadre, image=self.image).pack(fill=tk.BOTH, expand=True)
            except Exception as e:
                tk.Label(self.cadre, text=f"Erreur : {e}").pack()
        else:
            tk.Label(self.cadre, text="Seuls les fichiers PNG et JPEG sont supportés.").pack()
        colorer(self.cadre, self.palette())

    def supprimer_contenu(self):
        for widget in self.cadre.winfo_children():
            widget.destroy()
