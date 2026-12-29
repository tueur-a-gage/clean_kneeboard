"""Colonne du milieu : les fiches du terrain choisi."""
import tkinter as tk

from clean_kneeboard.interface.infobulle import InfoBulle
from clean_kneeboard.metier import DOSSIER_KNEEBOARD, DOSSIER_SAUVEGARDE

# Lignes visibles dans la liste des cartes des mods
LIGNES_MODS = 5


# Liste avec son ascenseur. Une liste étirée prend la hauteur libre de la colonne.
def creer_liste(parent, lignes=5, etirer=True):
    cadre = tk.Frame(parent)
    cadre.pack(fill=tk.BOTH, expand=etirer, padx=5, pady=(0, 5))
    scrollbar = tk.Scrollbar(cadre)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    liste = tk.Listbox(cadre, width=52, height=lignes, selectmode=tk.EXTENDED, exportselection=False,
                       yscrollcommand=scrollbar.set)
    liste.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.config(command=liste.yview)
    return liste


def selection(liste):
    return [liste.get(i) for i in liste.curselection()]


class PanneauCartes:
    """Les fiches de DCS au-dessus, les fiches retirées en dessous, et entre les deux les boutons
    qui les font passer de l'une à l'autre. En bas, les cartes des mods, sans action.

    sur_carte(dossier, fichier) est appelée quand l'utilisateur sélectionne une fiche."""

    def __init__(self, parent, palette, sur_carte, retirer_selection, retirer_tout, remettre_selection,
                 remettre_tout):
        self.palette = palette
        self.sur_carte = sur_carte
        self.cadre = tk.LabelFrame(parent, text="Cartes du terrain")

        self.label_presentes = tk.Label(self.cadre, text="", anchor="w")
        self.label_presentes.pack(fill=tk.X, padx=5, pady=(5, 0))
        self.liste_presentes = creer_liste(self.cadre)

        cadre_boutons = tk.Frame(self.cadre)
        cadre_boutons.pack(pady=5)
        self.bouton_retirer_selection = self.creer_bouton(
            cadre_boutons, "▼", retirer_selection, "Retirer les cartes sélectionnées, après les avoir sauvegardées")
        self.bouton_retirer_tout = self.creer_bouton(
            cadre_boutons, "▼▼", retirer_tout,
            "Retirer toutes les cartes de DCS de ce terrain, après les avoir sauvegardées")
        self.bouton_remettre_selection = self.creer_bouton(
            cadre_boutons, "▲", remettre_selection, "Remettre les cartes sélectionnées")
        self.bouton_remettre_tout = self.creer_bouton(
            cadre_boutons, "▲▲", remettre_tout, "Remettre toutes les cartes retirées de ce terrain")

        self.label_retirees = tk.Label(self.cadre, text="", anchor="w")
        self.label_retirees.pack(fill=tk.X, padx=5)
        self.liste_retirees = creer_liste(self.cadre)

        # Les cartes des mods installées dans Kneeboard : conservées, aucune action
        self.label_mods = tk.Label(self.cadre, text="", anchor="w")
        self.label_mods.pack(fill=tk.X, padx=5, pady=(10, 0))
        self.liste_mods = creer_liste(self.cadre, LIGNES_MODS, etirer=False)

        # Chaque liste, et le dossier de ses fiches
        self.dossiers = {self.liste_presentes: DOSSIER_KNEEBOARD, self.liste_retirees: DOSSIER_SAUVEGARDE,
                         self.liste_mods: DOSSIER_KNEEBOARD}
        for liste in self.dossiers:
            liste.bind("<<ListboxSelect>>", self.selection_changee)

    def creer_bouton(self, parent, texte, commande, aide):
        bouton = tk.Button(parent, text=texte, width=4, command=commande)
        bouton.pack(side=tk.LEFT, padx=3)
        InfoBulle(bouton, aide, self.palette)
        return bouton

    # Remplit les listes avec les fiches du terrain ; terrain vide s'il n'y en a pas
    def afficher(self, terrain, presentes, retirees, mods):
        for liste, fichiers in ((self.liste_presentes, presentes), (self.liste_retirees, retirees),
                                (self.liste_mods, mods)):
            liste.delete(0, tk.END)
            liste.insert(tk.END, *fichiers)
        self.cadre.config(text=f"Cartes de {terrain}" if terrain else "Cartes du terrain")
        self.label_presentes.config(text=f"Cartes DCS ({len(presentes)})")
        self.label_retirees.config(text=f"Retirées ({len(retirees)})")
        self.label_mods.config(text=f"Cartes des mods ({len(mods)})")
        self.mettre_a_jour_boutons()

    # Fiches sélectionnées, à retirer ou à remettre
    def selection_presentes(self):
        return selection(self.liste_presentes)

    def selection_retirees(self):
        return selection(self.liste_retirees)

    # Une seule liste a une sélection à la fois : sélectionner dans une liste vide les autres
    def selection_changee(self, event):
        fichiers = selection(event.widget)
        if fichiers:
            for autre in self.dossiers:
                if autre is not event.widget:
                    autre.selection_clear(0, tk.END)
            self.sur_carte(self.dossiers[event.widget], fichiers[0])
        self.mettre_a_jour_boutons()

    # Les actions impossibles sont grisées
    def mettre_a_jour_boutons(self):
        for bouton, possible in ((self.bouton_retirer_selection, self.liste_presentes.curselection()),
                                 (self.bouton_retirer_tout, self.liste_presentes.size()),
                                 (self.bouton_remettre_selection, self.liste_retirees.curselection()),
                                 (self.bouton_remettre_tout, self.liste_retirees.size())):
            bouton.config(state=tk.NORMAL if possible else tk.DISABLED)
