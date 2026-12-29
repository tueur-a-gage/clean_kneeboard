"""Colonne de gauche : les terrains avec leur statut, les totaux, et les actions sur tous les terrains."""
import tkinter as tk
from collections import Counter
from tkinter import ttk

from PIL import ImageTk

from clean_kneeboard.interface.icones import dessiner_icone
from clean_kneeboard.interface.infobulle import InfoBulle
from clean_kneeboard.metier import D_ORIGINE, ILLISIBLE, NETTOYE, PARTIEL, RIEN_A_GERER

# Statuts des terrains : dans l'ordre des totaux, avec leur nom au pluriel.
# Leur icône est dessinée par dessiner_icone : les symboles ✔ ● ◐ – de la police
# sont trop petits sous Windows.
LIBELLES = {NETTOYE: "Nettoyés", D_ORIGINE: "D'origine", PARTIEL: "Partiels", RIEN_A_GERER: "Rien à gérer",
            ILLISIBLE: "Illisibles"}
# Couleur de l'icône : celle de la réussite, des erreurs, ou du texte pour les autres statuts
COULEURS_ICONES = {NETTOYE: "succes", ILLISIBLE: "erreur"}
# Hauteur d'une ligne de la liste, pour que l'icône y tienne
HAUTEUR_LIGNE = 26
# Lignes visibles sans ascenseur, au moins : la liste s'étire jusqu'au logo
LIGNES_TERRAINS = 15


# Nombre de terrains de chaque statut, sous la liste des terrains
def totaux(compteurs):
    n = Counter(c.statut for c in compteurs.values())
    return {statut: n[statut] for statut in LIBELLES}


class PanneauTerrains:
    """sur_terrain() est appelée quand l'utilisateur choisit un autre terrain, et sur_filtre()
    quand il masque ou montre les terrains vides : l'appelant rappelle alors afficher()."""

    def __init__(self, parent, palette, sur_terrain, sur_filtre, nettoyer_tout, restaurer_tout):
        self.palette = palette
        self.sur_terrain = sur_terrain
        self.compteurs = {}
        # Icônes des statuts, aux couleurs du thème
        self.icones = {}
        # Terrain dont les fiches sont affichées
        self.terrain_affiche = ""
        self.cadre = tk.LabelFrame(parent, text="Terrains")
        self.creer_liste()
        self.creer_totaux()
        self.masquer_vides = tk.BooleanVar(self.cadre, value=True)
        self.case_masquer_vides = tk.Checkbutton(self.cadre, text="Masquer les terrains sans rien à gérer",
                                                 variable=self.masquer_vides, command=sur_filtre)
        self.case_masquer_vides.pack(anchor="w", padx=5, pady=(5, 0))
        self.creer_boutons(nettoyer_tout, restaurer_tout)

    def creer_liste(self):
        cadre = tk.Frame(self.cadre)
        cadre.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar = tk.Scrollbar(cadre)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.arbre = ttk.Treeview(cadre, columns=("presentes", "retirees", "mods"), selectmode="browse",
                                  height=LIGNES_TERRAINS, yscrollcommand=scrollbar.set)
        self.arbre.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.arbre.yview)
        self.arbre.heading("#0", text="Terrain", anchor="w")
        self.arbre.column("#0", width=170, stretch=True)
        for colonne, titre in (("presentes", "DCS"), ("retirees", "Retirées"), ("mods", "Mods")):
            self.arbre.heading(colonne, text=titre)
            self.arbre.column(colonne, width=62, anchor="center", stretch=False)
        self.arbre.bind("<<TreeviewSelect>>", self.selection_changee)

    # Totaux par statut, sur deux colonnes
    def creer_totaux(self):
        cadre = tk.Frame(self.cadre)
        cadre.pack(fill=tk.X, padx=5)
        self.labels_totaux = {}
        for i, statut in enumerate(LIBELLES):
            label = tk.Label(cadre, text="", compound=tk.LEFT, anchor="w", padx=2)
            label.grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 15))
            self.labels_totaux[statut] = label

    # Les deux boutons, centrés, sur les deux tiers de la largeur de la colonne
    def creer_boutons(self, nettoyer_tout, restaurer_tout):
        cadre = tk.Frame(self.cadre)
        cadre.pack(fill=tk.X, padx=5, pady=(10, 5))
        cadre.grid_columnconfigure((0, 2), weight=1, uniform="tout")
        cadre.grid_columnconfigure(1, weight=4, uniform="tout")
        self.bouton_nettoyer_tout = tk.Button(cadre, text="Nettoyer tout", command=nettoyer_tout)
        self.bouton_nettoyer_tout.grid(row=0, column=1, sticky="ew", pady=(0, 5))
        InfoBulle(self.bouton_nettoyer_tout,
                  "Retirer les cartes de DCS de tous les terrains, après les avoir sauvegardées.\n"
                  "Les cartes des mods sont conservées.", self.palette)
        self.bouton_restaurer_tout = tk.Button(cadre, text="Restaurer tout", command=restaurer_tout)
        self.bouton_restaurer_tout.grid(row=1, column=1, sticky="ew")
        InfoBulle(self.bouton_restaurer_tout, "Remettre les cartes d'origine de DCS sur tous les terrains.",
                  self.palette)

    # Terrain sélectionné, ou chaîne vide
    def terrain(self):
        selection = self.arbre.selection()
        return selection[0] if selection else ""

    # La liste refait aussi sa sélection elle-même, après une action par exemple :
    # seul un nouveau terrain est signalé
    def selection_changee(self, event=None):
        if self.terrain() and self.terrain() != self.terrain_affiche:
            self.sur_terrain()

    # Remplit la liste des terrains, selon la case à cocher, et les totaux. Si le terrain
    # sélectionné n'est plus proposé, sélectionne le premier de la liste.
    def afficher(self, compteurs):
        self.compteurs = compteurs
        terrains = [t for t, c in compteurs.items() if c.statut != RIEN_A_GERER or not self.masquer_vides.get()]
        terrain = self.terrain()
        if list(self.arbre.get_children()) != terrains:
            self.arbre.delete(*self.arbre.get_children())
            for t in terrains:
                self.arbre.insert("", tk.END, iid=t)
        for t in terrains:
            c = compteurs[t]
            self.arbre.item(t, text=f" {t}", image=self.icones.get(c.statut, ""), tags=(c.statut,),
                            values=("?", "?", "?") if c.erreur else (c.presentes, c.retirees, c.mods))
        self.afficher_totaux()

        if terrain not in terrains:
            terrain = terrains[0] if terrains else ""
        if terrain and self.arbre.selection() != (terrain,):
            self.arbre.selection_set(terrain)
        if terrain:
            self.arbre.see(terrain)
        self.terrain_affiche = terrain

        # Les actions impossibles sont grisées
        for bouton, possible in ((self.bouton_nettoyer_tout, any(c.presentes for c in compteurs.values())),
                                 (self.bouton_restaurer_tout, any(c.retirees for c in compteurs.values()))):
            bouton.config(state=tk.NORMAL if possible else tk.DISABLED)

    def afficher_totaux(self):
        nombres = totaux(self.compteurs)
        for statut, nombre in nombres.items():
            self.labels_totaux[statut].config(text=f"{LIBELLES[statut]} : {nombre}", image=self.icones.get(statut, ""))
        # Cas rare : le total des terrains illisibles n'est affiché que s'il y en a
        if nombres[ILLISIBLE]:
            self.labels_totaux[ILLISIBLE].grid()
        else:
            self.labels_totaux[ILLISIBLE].grid_remove()

    # Redessine les icônes aux couleurs du thème. À appeler après Apparence.appliquer, qui change
    # le thème ttk et donc la hauteur des lignes.
    def appliquer_theme(self):
        ttk.Style(self.arbre).configure("Treeview", rowheight=HAUTEUR_LIGNE)
        palette = self.palette()
        for statut, label in self.labels_totaux.items():
            couleur = palette[COULEURS_ICONES.get(statut, "texte")]
            rvb = tuple(c // 257 for c in self.arbre.winfo_rgb(couleur))
            self.icones[statut] = ImageTk.PhotoImage(dessiner_icone(statut, rvb))
            label.config(image=self.icones[statut])
        for terrain in self.arbre.get_children():
            self.arbre.item(terrain, image=self.icones[self.compteurs[terrain].statut])
