"""Thème courant : ses couleurs, et leur application aux widgets."""
from tkinter import ttk

from clean_kneeboard.config import THEME_PAR_DEFAUT
from clean_kneeboard.interface.themes import THEMES, colorer, colorer_ttk, palette_systeme


class Apparence:
    """Thème de la fenêtre. À créer avant d'appliquer un thème : relève les couleurs du système."""

    def __init__(self, root):
        self.root = root
        self.theme = THEME_PAR_DEFAUT
        self.palette_classique = palette_systeme(root)
        self.theme_ttk_systeme = ttk.Style(root).theme_use()

    # Couleurs du thème courant
    def palette(self):
        return THEMES[self.theme].palette or self.palette_classique

    # Colore toute la fenêtre ; listes_deroulantes : celles dont la liste est déjà créée
    def appliquer(self, theme, listes_deroulantes=()):
        self.theme = theme
        theme_ttk = "clam" if THEMES[theme].palette else self.theme_ttk_systeme
        colorer(self.root, self.palette())
        colorer_ttk(self.root, self.palette(), theme_ttk, listes_deroulantes)
