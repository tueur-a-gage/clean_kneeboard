"""Zone des messages, sous les cartes."""
import tkinter as tk

# Largeur des messages avant que la fenêtre soit affichée : ensuite, celle de leur colonne
LARGEUR_MESSAGE = 400


class ZoneMessages:
    """Un message long passe à la ligne, à la largeur de la colonne, pour être lu en entier
    sans élargir la fenêtre."""

    def __init__(self, parent, palette):
        self.palette = palette
        self.erreur = False
        self.label = tk.Label(parent, text="", fg="green", anchor="sw", justify="left", wraplength=LARGEUR_MESSAGE)
        self.label.bind("<Configure>", lambda event: self.ajuster_largeur(event.width))

    def afficher(self, message, erreur=False):
        self.erreur = erreur
        self.label.config(text=message)
        self.appliquer_theme()
        self.agrandir_fenetre_si_besoin()

    def appliquer_theme(self):
        self.label.config(fg=self.palette()["erreur" if self.erreur else "succes"])

    # Le message passe à la ligne à la largeur de sa colonne
    def ajuster_largeur(self, largeur_colonne):
        largeur = max(largeur_colonne - 4, 100)
        if int(self.label.cget("wraplength")) != largeur:
            self.label.config(wraplength=largeur)

    # Une fois la fenêtre ouverte, sa taille est fixée : un message sur plusieurs lignes
    # serait coupé. La fenêtre s'agrandit alors en hauteur pour qu'il soit lu en entier.
    def agrandir_fenetre_si_besoin(self):
        fenetre = self.label.winfo_toplevel()
        if not fenetre.winfo_ismapped():
            return
        fenetre.update_idletasks()
        besoin = fenetre.winfo_reqheight()
        if besoin > fenetre.winfo_height():
            fenetre.geometry(f"{fenetre.winfo_width()}x{besoin}")
