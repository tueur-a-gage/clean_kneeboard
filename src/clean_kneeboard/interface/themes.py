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

# Palettes GCM : bleu #000099, blanc et rouge #c80000 du logo
GCM_DARK = {
    "fond": "#0b1030",
    "surface": "#151b47",
    "texte": "#f5f5f5",
    "titre": "#ffffff",
    "bouton": "#c80000",
    "texte_bouton": "#ffffff",
    "bouton_actif": "#a00000",
    "selection": "#3d5afe",
    "texte_selection": "#ffffff",
    "succes": "#6ccb5f",
    "erreur": "#ff8a8a",
}
GCM_LIGHT = {
    "fond": "#f7f8fc",
    "surface": "#ffffff",
    "texte": "#000000",
    "titre": "#000099",
    "bouton": "#000099",
    "texte_bouton": "#ffffff",
    "bouton_actif": "#00006b",
    "selection": "#c80000",
    "texte_selection": "#ffffff",
    "succes": "#1b6b2a",
    "erreur": "#c80000",
}

# Palettes 1vSQN : jaune #ecdc2a et rouge #fa000f du logo ; le Dark prend le vert sombre
# du chardon, et des boutons rouges, pour ne pas ressembler au VFA-103 Dark
SQN_1_DARK = {
    "fond": "#151d12",
    "surface": "#1f2a1b",
    "texte": "#f5f5f0",
    "titre": "#ecdc2a",
    "bouton": "#d0000c",
    "texte_bouton": "#ffffff",
    "bouton_actif": "#a8000a",
    "selection": "#ecdc2a",
    "texte_selection": "#000000",
    "succes": "#ecdc2a",
    "erreur": "#ff8a7a",
}
SQN_1_LIGHT = {
    "fond": "#fbfbf3",
    "surface": "#ffffff",
    "texte": "#000000",
    "titre": "#b0000a",
    "bouton": "#b0000a",
    "texte_bouton": "#ffffff",
    "bouton_actif": "#8a0008",
    "selection": "#ecdc2a",
    "texte_selection": "#000000",
    "succes": "#3d6b12",
    "erreur": "#b0000a",
}

# Palettes 4th MEG : rouge #ed1c24 et gris #353744 du logo
MEG_4_DARK = {
    "fond": "#24252e",
    "surface": "#353744",
    "texte": "#f2f2f2",
    "titre": "#ff6b70",
    "bouton": "#ed1c24",
    "texte_bouton": "#000000",
    "bouton_actif": "#ff4a50",
    "selection": "#ed1c24",
    "texte_selection": "#000000",
    "succes": "#7ccf6a",
    "erreur": "#ffa3a6",
}
MEG_4_LIGHT = {
    "fond": "#f4f4f6",
    "surface": "#ffffff",
    "texte": "#000000",
    "titre": "#353744",
    "bouton": "#353744",
    "texte_bouton": "#ffffff",
    "bouton_actif": "#4a4d5e",
    "selection": "#c4161d",
    "texte_selection": "#ffffff",
    "succes": "#2f6b1a",
    "erreur": "#b3261e",
}

# Palettes 75th vFS : rouge #fe0000 et noir du logo
FS_75_DARK = {
    "fond": "#0f1013",
    "surface": "#1c1d22",
    "texte": "#f5f5f5",
    "titre": "#ff3b3b",
    "bouton": "#fe0000",
    "texte_bouton": "#000000",
    "bouton_actif": "#ff4040",
    "selection": "#fe0000",
    "texte_selection": "#000000",
    "succes": "#6ccb5f",
    "erreur": "#ffa3a3",
}
FS_75_LIGHT = {
    "fond": "#fafafa",
    "surface": "#ffffff",
    "texte": "#000000",
    "titre": "#c30101",
    "bouton": "#0f1013",
    "texte_bouton": "#ffffff",
    "bouton_actif": "#2a2b30",
    "selection": "#c30101",
    "texte_selection": "#ffffff",
    "succes": "#3d6b12",
    "erreur": "#c30101",
}

# Palettes 389th : bleu #01209f et jaune #f3c913 du logo
FS_389_DARK = {
    "fond": "#0a1238",
    "surface": "#101b4d",
    "texte": "#f5f5f5",
    "titre": "#f3c913",
    "bouton": "#f3c913",
    "texte_bouton": "#01209f",
    "bouton_actif": "#d9b30f",
    "selection": "#f3c913",
    "texte_selection": "#01209f",
    "succes": "#f3c913",
    "erreur": "#ff8a8a",
}
FS_389_LIGHT = {
    "fond": "#f6f7fc",
    "surface": "#ffffff",
    "texte": "#000000",
    "titre": "#01209f",
    "bouton": "#01209f",
    "texte_bouton": "#f3c913",
    "bouton_actif": "#011870",
    "selection": "#f3c913",
    "texte_selection": "#01209f",
    "succes": "#3d6b12",
    "erreur": "#c51e3a",
}

# Palettes VF-31 : orange #fea034 et noir du logo
VF_31_DARK = {
    "fond": "#121212",
    "surface": "#1e1e1e",
    "texte": "#fbfbfb",
    "titre": "#fea034",
    "bouton": "#fea034",
    "texte_bouton": "#000000",
    "bouton_actif": "#d9862a",
    "selection": "#fea034",
    "texte_selection": "#000000",
    "succes": "#6ccb5f",
    "erreur": "#ff6b5b",
}
VF_31_LIGHT = {
    "fond": "#fdf8f1",
    "surface": "#ffffff",
    "texte": "#000000",
    "titre": "#000000",
    "bouton": "#000000",
    "texte_bouton": "#fea034",
    "bouton_actif": "#2e200e",
    "selection": "#fea034",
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
    Escadron("GCM", "F/A-18C et Mirage 2000C (13F et 433)", "GCM.png", dark=GCM_DARK, light=GCM_LIGHT),
    Escadron("1vSQN", "F-16C", "1vSQN.png", dark=SQN_1_DARK, light=SQN_1_LIGHT),
    Escadron("4th MEG", "AV-8B", "4thMEG.png", dark=MEG_4_DARK, light=MEG_4_LIGHT),
    Escadron("75th vFS", "A-10C", "75THvFS.png", dark=FS_75_DARK, light=FS_75_LIGHT),
    Escadron("389th", "F-15E", "389th.png", dark=FS_389_DARK, light=FS_389_LIGHT),
    Escadron("VF-31", "F-14", "VF-31.png", dark=VF_31_DARK, light=VF_31_LIGHT),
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
        # Texte d'un bouton grisé : celui du système
        "texte_bouton_inactif": bouton.cget("disabledforeground"),
    }
    for widget in (label, bouton, liste):
        widget.destroy()
    return palette


# Couleur à mi-chemin entre deux couleurs #rrggbb, ou None si l'une est un nom
# de couleur du système, comme « SystemButtonFace » sous Windows
def melanger(couleur1, couleur2):
    if not all(c.startswith("#") and len(c) == 7 for c in (couleur1, couleur2)):
        return None
    composantes = [(int(couleur1[i:i + 2], 16) + int(couleur2[i:i + 2], 16)) // 2 for i in (1, 3, 5)]
    return "#" + "".join(f"{c:02x}" for c in composantes)


# Texte d'un bouton grisé : à mi-chemin entre le texte et le fond du bouton
def texte_bouton_inactif(p):
    return p.get("texte_bouton_inactif") or melanger(p["texte_bouton"], p["bouton"])


# Options de couleur de chaque classe de widget Tk
def options(classe, p):
    if classe in ("Tk", "Toplevel", "Frame"):
        return {"background": p["fond"]}
    if classe == "Label":
        return {"background": p["fond"], "foreground": p["texte"]}
    if classe == "Labelframe":
        return {"background": p["fond"], "foreground": p["titre"]}
    if classe == "Button":
        couleurs = {"background": p["bouton"], "foreground": p["texte_bouton"],
                    "activebackground": p["bouton_actif"], "activeforeground": p["texte_bouton"],
                    "highlightbackground": p["fond"]}
        inactif = texte_bouton_inactif(p)
        if inactif:
            couleurs["disabledforeground"] = inactif
        return couleurs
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
        # Liste des terrains
        style.configure("Treeview", background=palette["surface"], fieldbackground=palette["surface"],
                        foreground=palette["texte"], bordercolor=palette["fond"],
                        lightcolor=palette["surface"], darkcolor=palette["surface"])
        style.map("Treeview",
                  background=[("selected", palette["selection"])],
                  foreground=[("selected", palette["texte_selection"])])
        style.configure("Treeview.Heading", background=palette["bouton"], foreground=palette["texte_bouton"],
                        bordercolor=palette["fond"], lightcolor=palette["bouton"], darkcolor=palette["bouton"])
        style.map("Treeview.Heading", background=[("active", palette["bouton_actif"])])
    # Liste qui s'ouvre sous chaque liste déroulante : celles à venir, puis celles déjà créées
    couleurs = {"background": palette["surface"], "foreground": palette["texte"],
                "selectbackground": palette["selection"], "selectforeground": palette["texte_selection"]}
    for option, valeur in couleurs.items():
        root.option_add(f"*TCombobox*Listbox.{option}", valeur)
    for liste in listes_deroulantes:
        popdown = liste.tk.call("ttk::combobox::PopdownWindow", liste)
        liste.tk.call(f"{popdown}.f.l", "configure", *[x for o, v in couleurs.items() for x in (f"-{o}", v)])
