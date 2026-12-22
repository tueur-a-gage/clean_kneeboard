import tkinter as tk
from dataclasses import dataclass
from tkinter import ttk

# Rôles des couleurs d'une palette
ROLES = (
    "fond",             # fond de la fenêtre
    "surface",          # fond des listes et de la liste déroulante
    "texte",
    "titre",            # titre de la fenêtre et des cadres
    "bouton",
    "texte_bouton",
    "bouton_actif",     # bouton survolé ou enfoncé
    "selection",        # ligne sélectionnée dans les listes
    "texte_selection",
    "succes",           # message de réussite
    "erreur",           # message d'erreur
)

# Palettes VFA-103 : noir et jaune or #f8c919 du logo, avec ses ors plus sombres
VFA_103_DARK = {
    "fond": "#121212",
    "surface": "#1e1e1e",
    "texte": "#fbfbfb",
    "titre": "#f8c919",
    "bouton": "#f8c919",
    "texte_bouton": "#000000",
    "bouton_actif": "#d4b02d",
    "selection": "#f8c919",
    "texte_selection": "#000000",
    "succes": "#f8c919",
    "erreur": "#ff6b5b",
}
VFA_103_LIGHT = {
    "fond": "#fbfbf5",
    "surface": "#ffffff",
    "texte": "#000000",
    "titre": "#000000",
    "bouton": "#000000",
    "texte_bouton": "#f8c919",
    "bouton_actif": "#2e270e",
    "selection": "#f8c919",
    "texte_selection": "#000000",
    "succes": "#3d6b12",
    "erreur": "#b3261e",
}

# Palette Windows Dark : couleurs du mode sombre de Windows 11
WINDOWS_DARK = {
    "fond": "#202020",
    "surface": "#2b2b2b",
    "texte": "#ffffff",
    "titre": "#ffffff",
    "bouton": "#3a3a3a",
    "texte_bouton": "#ffffff",
    "bouton_actif": "#4a4a4a",
    "selection": "#60cdff",
    "texte_selection": "#000000",
    "succes": "#6ccb5f",
    "erreur": "#ff99a4",
}


@dataclass(frozen=True)
class Escadron:
    nom: str
    avion: str
    logo: str               # fichier du dossier logos
    dark: dict = None       # palette sombre, ou None
    light: dict = None      # palette claire, ou None


@dataclass(frozen=True)
class Theme:
    nom: str
    logo: str
    palette: dict = None    # None : couleurs du système


# Escadrons de la 3rd Wing. Pour en ajouter un : son logo dans le dossier logos,
# et une ligne ici avec une palette sombre et/ou claire. Ses thèmes s'appellent
# « <nom> Dark » et « <nom> Light ».
ESCADRONS = (
    Escadron("VFA-103", "F/A-18C", "VFA-103.png", dark=VFA_103_DARK, light=VFA_103_LIGHT),
)

LOGO_3RD_WING = "3rd-Wing.png"


def construire_themes():
    themes = [
        Theme("Windows Light", LOGO_3RD_WING),
        Theme("Windows Dark", LOGO_3RD_WING, WINDOWS_DARK),
    ]
    for escadron in ESCADRONS:
        for variante, palette in (("Dark", escadron.dark), ("Light", escadron.light)):
            if palette:
                themes.append(Theme(f"{escadron.nom} {variante}", escadron.logo, palette))
    return {theme.nom: theme for theme in themes}


# Thèmes proposés, dans l'ordre de la liste. « Windows Light » garde les couleurs du système.
THEMES = construire_themes()


# Rapport de contraste WCAG entre deux couleurs #rrggbb, de 1 à 21
def contraste(couleur1, couleur2):
    def luminance(couleur):
        composantes = [int(couleur[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, v, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in composantes]
        return 0.2126 * r + 0.7152 * v + 0.0722 * b

    clair, sombre = sorted((luminance(couleur1), luminance(couleur2)), reverse=True)
    return (clair + 0.05) / (sombre + 0.05)


# Couleurs du système, lues sur des widgets temporaires, pour le thème « Windows Light ».
# À appeler avant d'appliquer un autre thème.
def palette_systeme(root):
    label, bouton, liste = tk.Label(root), tk.Button(root), tk.Listbox(root)
    palette = {
        "fond": label.cget("background"),
        "surface": liste.cget("background"),
        "texte": label.cget("foreground"),
        "titre": label.cget("foreground"),
        "bouton": bouton.cget("background"),
        "texte_bouton": bouton.cget("foreground"),
        "bouton_actif": bouton.cget("activebackground"),
        "selection": liste.cget("selectbackground"),
        "texte_selection": liste.cget("selectforeground"),
        "succes": "green",
        "erreur": "red",
    }
    for widget in (label, bouton, liste):
        widget.destroy()
    return palette


# Options de couleur de chaque classe de widget Tk
def options(classe, p):
    if classe in ("Tk", "Toplevel", "Frame"):
        return {"background": p["fond"]}
    if classe == "Label":
        return {"background": p["fond"], "foreground": p["texte"]}
    if classe == "Labelframe":
        return {"background": p["fond"], "foreground": p["titre"]}
    if classe == "Button":
        return {"background": p["bouton"], "foreground": p["texte_bouton"],
                "activebackground": p["bouton_actif"], "activeforeground": p["texte_bouton"],
                "highlightbackground": p["fond"]}
    if classe == "Checkbutton":
        return {"background": p["fond"], "foreground": p["texte"],
                "activebackground": p["fond"], "activeforeground": p["texte"],
                "selectcolor": p["surface"], "highlightbackground": p["fond"]}
    if classe == "Listbox":
        return {"background": p["surface"], "foreground": p["texte"],
                "selectbackground": p["selection"], "selectforeground": p["texte_selection"],
                "highlightbackground": p["fond"], "highlightcolor": p["selection"]}
    if classe == "Scrollbar":
        # Ignoré sous Windows : les barres de défilement gardent l'apparence du système
        return {"background": p["fond"], "troughcolor": p["surface"], "activebackground": p["bouton_actif"]}
    return {}


# Colore le widget et tous ses descendants
def colorer(widget, palette):
    for option, valeur in options(widget.winfo_class(), palette).items():
        try:
            widget.configure(**{option: valeur})
        except tk.TclError:
            pass
    for enfant in widget.winfo_children():
        colorer(enfant, palette)


# Colore les listes déroulantes ttk : thème ttk du système pour « Windows Light »,
# sinon « clam », le seul thème ttk qui accepte toutes les couleurs
def colorer_ttk(root, palette, theme_ttk, listes_deroulantes=()):
    style = ttk.Style(root)
    style.theme_use(theme_ttk)
    if theme_ttk == "clam":
        style.configure("TCombobox", foreground=palette["texte"], background=palette["bouton"],
                        fieldbackground=palette["surface"], arrowcolor=palette["texte_bouton"],
                        bordercolor=palette["fond"], lightcolor=palette["surface"], darkcolor=palette["surface"])
        style.map("TCombobox",
                  fieldbackground=[("readonly", palette["surface"])],
                  foreground=[("readonly", palette["texte"])],
                  background=[("active", palette["bouton_actif"]), ("readonly", palette["bouton"])],
                  selectbackground=[("readonly", palette["surface"])],
                  selectforeground=[("readonly", palette["texte"])])
    # Liste qui s'ouvre sous chaque liste déroulante : celles à venir, puis celles déjà créées
    couleurs = {"background": palette["surface"], "foreground": palette["texte"],
                "selectbackground": palette["selection"], "selectforeground": palette["texte_selection"]}
    for option, valeur in couleurs.items():
        root.option_add(f"*TCombobox*Listbox.{option}", valeur)
    for liste in listes_deroulantes:
        popdown = liste.tk.call("ttk::combobox::PopdownWindow", liste)
        liste.tk.call(f"{popdown}.f.l", "configure", *[x for o, v in couleurs.items() for x in (f"-{o}", v)])
