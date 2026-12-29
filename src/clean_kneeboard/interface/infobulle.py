"""Bulles d'aide des boutons."""
import tkinter as tk


class InfoBulle:
    """Bulle d'aide affichée au survol d'un widget, aux couleurs du thème."""

    DELAI = 500  # millisecondes

    def __init__(self, widget, texte, palette):
        self.widget = widget
        self.texte = texte
        self.palette = palette  # fonction qui renvoie les couleurs du thème courant
        self.fenetre = None
        self.attente = None
        widget.bind("<Enter>", self.programmer, add="+")
        widget.bind("<Leave>", self.cacher, add="+")
        widget.bind("<ButtonPress>", self.cacher, add="+")

    def programmer(self, event=None):
        self.annuler()
        self.attente = self.widget.after(self.DELAI, self.montrer)

    def annuler(self):
        if self.attente:
            self.widget.after_cancel(self.attente)
            self.attente = None

    def montrer(self):
        self.attente = None
        p = self.palette()
        self.fenetre = tk.Toplevel(self.widget)
        self.fenetre.wm_overrideredirect(True)
        x = self.widget.winfo_rootx() + 10
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.fenetre.wm_geometry(f"+{x}+{y}")
        tk.Label(self.fenetre, text=self.texte, background=p["surface"], foreground=p["texte"],
                 relief="solid", borderwidth=1, padx=6, pady=2).pack()

    def cacher(self, event=None):
        self.annuler()
        if self.fenetre:
            self.fenetre.destroy()
            self.fenetre = None
