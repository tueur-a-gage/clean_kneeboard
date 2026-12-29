"""Interface de l'application : réunit ses parties et met à jour les listes."""
import tkinter as tk
from collections import Counter
from tkinter import ttk

from clean_kneeboard.actions import Actions
from clean_kneeboard.apercu import Apercu
from clean_kneeboard.apparence import Apparence
from clean_kneeboard.choix_dossier import ChoixDossier
from clean_kneeboard.config import THEME_PAR_DEFAUT
from clean_kneeboard.fenetre import LIBELLES, TITRE, Fenetre
from clean_kneeboard.images import ICONE
from clean_kneeboard.metier import (
    ILLISIBLE,
    RIEN_A_GERER,
    compter,
    dossier_terrains,
    lister_fichiers_a_restaurer,
    lister_fichiers_a_supprimer,
    lister_fichiers_conserves,
)
from clean_kneeboard.themes import THEMES, palette_systeme


# Nombre de terrains de chaque statut, sous la liste des terrains
def totaux(compteurs):
    n = Counter(c.statut for c in compteurs.values())
    return {statut: n[statut] for statut in LIBELLES}


class Application(Fenetre, Apparence, Apercu, ChoixDossier, Actions):
    """Fenêtre principale. Chaque partie a son module ; toutes partagent les attributs créés ici
    et par Fenetre."""

    def __init__(self, root, dossier_dcs, theme=THEME_PAR_DEFAUT, erreur_config=""):
        self.root = root
        # Problème des mods dans config.json, affiché tant qu'il n'y a pas d'autre message
        self.erreur_config = erreur_config
        # Dossier d'installation de DCS, choisi par l'utilisateur, et son dossier des terrains
        self.dossier_dcs = dossier_dcs
        self.base_dir = dossier_terrains(dossier_dcs)
        # Couleurs du système, relevées avant d'appliquer un thème
        self.palette_classique = palette_systeme(root)
        self.theme_ttk_systeme = ttk.Style(root).theme_use()
        self.theme = THEME_PAR_DEFAUT
        self.message_erreur = False
        self.root.title(TITRE)

        # Case à cocher "Masquer les terrains vides"
        self.masquer_terrains_vides_var = tk.BooleanVar(value=True)

        try:
            self.root.iconbitmap(ICONE)
        except Exception as e:
            print(f"Erreur chargement icône : {e}")

        # Terrains, et compteurs de leurs fiches
        self.charger_terrains()
        self.compteurs = {}
        # Terrain dont les fiches sont affichées
        self.terrain_affiche = ""
        self.apercu_img = None
        # Icônes des statuts, aux couleurs du thème
        self.icones = {}

        # Création de l'interface
        self.create_widgets()

        # Mise à jour des listes (après que tout soit créé)
        self.afficher_etat_dossier()
        self.mettre_a_jour_listes()
        self.appliquer_theme(theme if theme in THEMES else THEME_PAR_DEFAUT)

    def terrain_selectionne(self):
        selection = self.arbre_terrains.selection()
        return selection[0] if selection else ""

    # Terrain choisi dans la liste. La liste se met aussi à jour elle-même
    # (après une action, par exemple) : seul un nouveau terrain recharge les fiches.
    def terrain_choisi(self, event=None):
        terrain = self.terrain_selectionne()
        if terrain and terrain != self.terrain_affiche:
            self.mettre_a_jour_listes()

    def choisir_terrain(self, terrain):
        self.arbre_terrains.selection_set(terrain)
        self.terrain_choisi()

    # Recompte les fiches de tous les terrains, puis affiche celles du terrain choisi
    def mettre_a_jour_listes(self, event=None):
        self.vider_apercu()

        # Choisir le terrain avant de remplir les listes, pour qu'elles
        # correspondent toujours au terrain sélectionné
        terrain = self.filtrer_terrains()
        self.terrain_affiche = terrain

        presentes, retirees, mods = [], [], []
        erreur = ""
        if terrain:
            try:
                presentes = lister_fichiers_a_supprimer(self.base_dir, terrain)
                retirees = lister_fichiers_a_restaurer(self.base_dir, terrain)
                mods = lister_fichiers_conserves(self.base_dir, terrain)
            except OSError as e:
                presentes, retirees, mods = [], [], []
                erreur = f"Lecture de {terrain} impossible : {e}"
        for liste, fichiers in ((self.listbox_fichiers_a_supprimer, presentes),
                                (self.listbox_fichiers_a_restaurer, retirees), (self.listbox_mods, mods)):
            liste.delete(0, tk.END)
            for fichier in fichiers:
                liste.insert(tk.END, fichier)
        self.frame_fiches.config(text=f"Cartes de {terrain}" if terrain else "Cartes du terrain")
        self.label_presentes.config(text=f"Cartes DCS ({len(presentes)})")
        self.label_retirees.config(text=f"Retirées ({len(retirees)})")
        self.label_mods.config(text=f"Cartes des mods ({len(mods)})")
        self.mettre_a_jour_boutons()

        if terrain:
            erreur = erreur or self.erreur_config
            self.afficher_message(erreur, erreur=bool(erreur))
        else:
            self.afficher_message(self.message_aucun_terrain(), erreur=True)

    # Les actions impossibles sont grisées
    def mettre_a_jour_boutons(self):
        def etat(possible):
            return tk.NORMAL if possible else tk.DISABLED

        presentes, retirees = self.listbox_fichiers_a_supprimer, self.listbox_fichiers_a_restaurer
        self.bouton_retirer_selection.config(state=etat(presentes.curselection()))
        self.bouton_retirer_tout.config(state=etat(presentes.size()))
        self.bouton_remettre_selection.config(state=etat(retirees.curselection()))
        self.bouton_remettre_tout.config(state=etat(retirees.size()))
        self.bouton_nettoyer_tout.config(state=etat(any(c.presentes for c in self.compteurs.values())))
        self.bouton_restaurer_tout.config(state=etat(any(c.retirees for c in self.compteurs.values())))

    # Recompte les fiches de chaque terrain et remplit la liste des terrains, selon la
    # case à cocher. Renvoie le terrain sélectionné : si le terrain actuel n'est plus
    # proposé, le premier de la liste.
    def filtrer_terrains(self):
        self.compteurs = {t: compter(self.base_dir, t) for t in self.terrains}
        terrains = self.terrains
        if self.masquer_terrains_vides_var.get():
            terrains = [t for t in terrains if self.compteurs[t].statut != RIEN_A_GERER]

        terrain = self.terrain_selectionne()
        arbre = self.arbre_terrains
        if list(arbre.get_children()) != terrains:
            arbre.delete(*arbre.get_children())
            for t in terrains:
                arbre.insert("", tk.END, iid=t)
        for t in terrains:
            c = self.compteurs[t]
            arbre.item(t, text=f" {t}", image=self.icones.get(c.statut, ""), tags=(c.statut,),
                       values=("?", "?", "?") if c.erreur else (c.presentes, c.retirees, c.mods))
        for statut, nombre in totaux(self.compteurs).items():
            self.labels_totaux[statut].config(text=f"{LIBELLES[statut]} : {nombre}", image=self.icones.get(statut, ""))
        # Cas rare : le total des terrains illisibles n'est affiché que s'il y en a
        if any(c.erreur for c in self.compteurs.values()):
            self.labels_totaux[ILLISIBLE].grid()
        else:
            self.labels_totaux[ILLISIBLE].grid_remove()

        if terrain not in terrains:
            terrain = terrains[0] if terrains else ""
        if terrain and arbre.selection() != (terrain,):
            arbre.selection_set(terrain)
        if terrain:
            arbre.see(terrain)
        return terrain
