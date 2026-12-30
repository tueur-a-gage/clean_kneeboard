"""Fenêtre principale : assemble les panneaux et relie leurs actions aux opérations de metier.py."""
import os
import tkinter as tk
from dataclasses import replace
from tkinter import messagebox

from clean_kneeboard.chemins import ICONE
from clean_kneeboard.config import (
    THEME_PAR_DEFAUT,
    charger_mods,
    enregistrer_dossier,
    enregistrer_mod,
    enregistrer_theme,
)
from clean_kneeboard.installation import Installation
from clean_kneeboard.interface.apercu import TAILLE_CADRE_APERCU, Apercu
from clean_kneeboard.interface.apparence import Apparence
from clean_kneeboard.interface.entete import TITRE, Entete
from clean_kneeboard.interface.fenetre_mods import FenetreMods
from clean_kneeboard.interface.logo import Logo
from clean_kneeboard.interface.messages import ZoneMessages
from clean_kneeboard.interface.panneau_cartes import PanneauCartes
from clean_kneeboard.interface.panneau_dossier import PanneauDossier, demander_dossier_dcs
from clean_kneeboard.interface.panneau_terrains import PanneauTerrains
from clean_kneeboard.interface.resultats import detailler_echecs, resumer
from clean_kneeboard.interface.themes import THEMES
from clean_kneeboard.metier import (
    SauvegardeErreur,
    definir_prefixes_conserves,
    lister_fichiers_a_restaurer,
    lister_fichiers_a_supprimer,
    lister_fichiers_conserves,
    mods_configures,
    nettoyer_tous_les_terrains,
    restaurer_fichiers,
    restaurer_tous_les_terrains,
    supprimer_fichiers,
)
from clean_kneeboard.mods import prefixes_actifs

AUTEUR = "by Tag"


class Application:
    """Les panneaux ne se connaissent pas entre eux : ils signalent les actions de l'utilisateur
    à Application, qui agit sur les fichiers puis met à jour l'affichage."""

    def __init__(self, root, dossier_dcs, theme=THEME_PAR_DEFAUT, mods=(), erreur_config=""):
        self.root = root
        self.mods = list(mods)
        definir_prefixes_conserves(prefixes_actifs(self.mods))
        # Problème des mods dans config.json, affiché tant qu'il n'y a pas d'autre message
        self.erreur_config = erreur_config
        self.installation = Installation(dossier_dcs)
        self.apparence = Apparence(root)
        self.root.title(TITRE)
        try:
            self.root.iconbitmap(ICONE)
        except Exception as e:
            print(f"Erreur chargement icône : {e}")

        self.creer_panneaux()
        self.afficher_dossier()
        self.actualiser()
        self.appliquer_theme(theme if theme in THEMES else THEME_PAR_DEFAUT)

    # Sous la ligne du haut, trois colonnes : les terrains et le logo, les fiches du terrain
    # choisi, l'aperçu. Sous les fiches, les messages ; sous l'aperçu, le dossier de DCS.
    # Le bas du logo est au niveau du bouton du dossier.
    # L'ordre de création est celui du passage d'un widget à l'autre avec la touche Tab.
    def creer_panneaux(self):
        palette = self.apparence.palette
        self.entete = Entete(self.root, palette, sur_theme=self.choisir_theme,
                             ouvrir_mods=lambda: self.fenetre_mods.ouvrir(self.mods))
        self.fenetre_mods = FenetreMods(self.root, palette, sur_choix=self.choisir_mod)
        self.entete.cadre.pack(fill=tk.X, padx=10, pady=(10, 0))

        # Les listes des cartes ont une hauteur minimale et s'étirent : c'est l'aperçu qui fixe
        # la hauteur de la fenêtre, la même pour tous les thèmes
        cadre = tk.Frame(self.root)
        cadre.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        cadre.grid_rowconfigure(0, weight=1)
        cadre.grid_columnconfigure(1, weight=1)

        colonne_gauche = tk.Frame(cadre)
        colonne_gauche.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(0, 10))
        self.panneau_terrains = PanneauTerrains(
            colonne_gauche, palette, sur_terrain=self.actualiser, sur_filtre=self.actualiser,
            nettoyer_tout=self.nettoyer_tout, restaurer_tout=self.restaurer_tout)
        self.panneau_terrains.cadre.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.panneau_cartes = PanneauCartes(
            cadre, palette, sur_carte=self.afficher_carte,
            retirer_selection=self.supprimer_selection, retirer_tout=self.supprimer_tous_les_fichiers,
            remettre_selection=self.restaurer_selection, remettre_tout=self.restaurer_tous_les_fichiers)
        self.panneau_cartes.cadre.grid(row=0, column=1, sticky="nsew", padx=(0, 10))
        # Le choix du thème est au-dessus de la gauche de la colonne des cartes : la ligne du haut
        # et les colonnes ont la même marge à gauche
        self.panneau_cartes.cadre.bind(
            "<Configure>", lambda event: self.entete.aligner_theme(self.panneau_cartes.cadre.winfo_x()))

        self.apercu = Apercu(cadre, palette)
        self.apercu.cadre.grid(row=0, column=2, sticky="n")

        self.logo = Logo(colonne_gauche)
        self.logo.cadre.pack(side=tk.BOTTOM, pady=(10, 0))

        # Dans le coin en bas à gauche, à côté du logo. Avec place(), il n'occupe pas de place :
        # la hauteur de la fenêtre et la position du logo n'en dépendent pas.
        self.label_auteur = tk.Label(colonne_gauche, text=AUTEUR)
        self.label_auteur.place(x=0, rely=1, anchor="sw")

        self.messages = ZoneMessages(cadre, palette)
        self.messages.label.grid(row=1, column=1, sticky="sew", padx=(0, 10), pady=(10, 0))

        self.panneau_dossier = PanneauDossier(cadre, palette, largeur=TAILLE_CADRE_APERCU[0],
                                              choisir_dossier=self.choisir_dossier)
        self.panneau_dossier.cadre.grid(row=1, column=2, sticky="sew", pady=(10, 0))

    # --- Affichage ---

    # Recompte les fiches de tous les terrains, puis affiche celles du terrain choisi
    def actualiser(self):
        self.apercu.vider()
        self.entete.signaler_mods(mods_configures())
        # Le panneau choisit le terrain avant que les listes soient remplies, pour qu'elles
        # correspondent toujours au terrain sélectionné
        self.panneau_terrains.afficher(self.installation.compter())
        terrain = self.panneau_terrains.terrain()

        base_dir = self.installation.base_dir
        presentes, retirees, mods = [], [], []
        erreur = self.erreur_config if terrain else self.installation.message_aucun_terrain()
        if terrain:
            try:
                presentes = lister_fichiers_a_supprimer(base_dir, terrain)
                retirees = lister_fichiers_a_restaurer(base_dir, terrain)
                mods = lister_fichiers_conserves(base_dir, terrain)
            except OSError as e:
                presentes, retirees, mods = [], [], []
                erreur = f"Lecture de {terrain} impossible : {e}"
        self.panneau_cartes.afficher(terrain, presentes, retirees, mods)
        self.messages.afficher(erreur, erreur=bool(erreur))

    def afficher_carte(self, dossier, fichier):
        self.apercu.afficher(os.path.join(self.installation.base_dir, self.panneau_terrains.terrain(), dossier,
                                          fichier))

    def afficher_dossier(self):
        self.panneau_dossier.afficher(self.installation.dossier, *self.installation.etat())

    # À appeler après actualiser(), qui remplace le message affiché
    def afficher_resultat(self, resultat, action, tous_les_terrains=False):
        message = resumer(resultat, action, tous_les_terrains)
        self.messages.afficher(message, erreur=bool(resultat.echecs))
        if resultat.echecs:
            messagebox.showerror("Opération incomplète", f"{message}\n\n{detailler_echecs(resultat.echecs)}")

    # --- Thème ---

    def appliquer_theme(self, nom):
        self.apparence.appliquer(nom, listes_deroulantes=(self.entete.combo_themes,))
        self.entete.appliquer_theme(nom)
        self.messages.appliquer_theme()
        self.panneau_dossier.appliquer_theme()
        self.panneau_terrains.appliquer_theme()
        self.logo.afficher(THEMES[nom].logo)

    # Thème choisi par l'utilisateur : appliqué tout de suite et mémorisé
    def choisir_theme(self, nom):
        self.appliquer_theme(nom)
        try:
            enregistrer_theme(nom)
        except OSError as e:
            self.messages.afficher(f"Thème non mémorisé : {e}", erreur=True)

    # --- Mods ---

    # Mod coché ou décoché : pris en compte tout de suite et mémorisé. Aucun fichier n'est modifié :
    # ses cartes changent seulement de liste.
    def choisir_mod(self, mod, actif):
        choisi = replace(mod, actif=actif)
        self.mods = [choisi if (m.nom, m.prefixe) == (mod.nom, mod.prefixe) else m for m in self.mods]
        definir_prefixes_conserves(prefixes_actifs(self.mods))
        echec = ""
        try:
            enregistrer_mod(choisi)
            # Un fichier illisible vient d'être remplacé : son erreur n'est plus d'actualité
            self.erreur_config = charger_mods()[1]
        except OSError as e:
            echec = f"Choix des mods non mémorisé : {e}"
        self.actualiser()
        if echec:
            self.messages.afficher(echec, erreur=True)

    # --- Dossier de DCS ---

    # À l'ouverture, sans dossier utilisable : le demander. Si aucun dossier n'est mémorisé
    # ni trouvé dans le registre, une erreur explique d'abord pourquoi.
    def demander_dossier(self):
        if not self.installation.dossier:
            messagebox.showerror("Dossier de DCS World non trouvé",
                                 "L'installation de DCS World n'a pas été trouvée sur ce PC.\n\n"
                                 "Choisissez vous-même son dossier d'installation, celui qui contient Mods\\terrains.",
                                 parent=self.root)
        self.choisir_dossier()

    # Demande le dossier d'installation de DCS et le mémorise
    def choisir_dossier(self):
        dossier = demander_dossier_dcs(self.root, self.installation.dossier)
        if not dossier:
            return
        self.changer_dossier(dossier)
        try:
            enregistrer_dossier(dossier)
        except OSError as e:
            messagebox.showwarning("Dossier non mémorisé",
                                   f"Le dossier sera à choisir de nouveau au prochain lancement.\n\n{e}")

    def changer_dossier(self, dossier):
        self.installation = Installation(dossier)
        self.afficher_dossier()
        self.actualiser()

    # --- Actions sur les fiches du terrain choisi ---

    def supprimer_tous_les_fichiers(self):
        terrain = self.panneau_terrains.terrain()
        if not terrain:
            return
        fichiers = lister_fichiers_a_supprimer(self.installation.base_dir, terrain)
        if not fichiers:
            self.messages.afficher(f"Aucun fichier à supprimer pour {terrain}.")
            return
        self.supprimer(terrain, fichiers)

    def supprimer_selection(self):
        terrain = self.panneau_terrains.terrain()
        selection = self.panneau_cartes.selection_presentes()
        if not terrain or not selection:
            self.messages.afficher("Sélectionnez les fichiers à supprimer.", erreur=True)
            return
        # Ne garder que les fichiers encore supprimables, jamais ceux qui sont conservés
        fichiers = [f for f in lister_fichiers_a_supprimer(self.installation.base_dir, terrain) if f in selection]
        if not fichiers:
            self.actualiser()
            return
        self.supprimer(terrain, fichiers)

    # Sauvegarde puis supprime les fichiers du terrain
    def supprimer(self, terrain, fichiers):
        try:
            resultat = supprimer_fichiers(fichiers, self.installation.base_dir, terrain)
        except SauvegardeErreur as e:
            self.actualiser()
            self.messages.afficher("Suppression annulée, aucun fichier supprimé.", erreur=True)
            messagebox.showerror("Suppression annulée", f"{e}\n\nAucun fichier n'a été supprimé.")
            return
        self.actualiser()
        self.afficher_resultat(resultat, "supprimé(s)")

    def restaurer_tous_les_fichiers(self):
        terrain = self.panneau_terrains.terrain()
        if not terrain:
            return
        fichiers = lister_fichiers_a_restaurer(self.installation.base_dir, terrain)
        if not fichiers:
            self.messages.afficher(f"Aucun fichier à restaurer pour {terrain}.")
            return
        self.restaurer(terrain, fichiers)

    def restaurer_selection(self):
        terrain = self.panneau_terrains.terrain()
        fichiers = self.panneau_cartes.selection_retirees()
        if terrain and fichiers:
            self.restaurer(terrain, fichiers)

    def restaurer(self, terrain, fichiers):
        resultat = restaurer_fichiers(fichiers, self.installation.base_dir, terrain)
        self.actualiser()
        self.afficher_resultat(resultat, "restauré(s)")

    # --- Actions sur tous les terrains ---

    # Retire les fiches de DCS de tous les terrains ; celles des mods sont conservées
    def nettoyer_tout(self):
        resultat = nettoyer_tous_les_terrains(self.installation.base_dir, self.installation.terrains)
        self.actualiser()
        self.afficher_resultat(resultat, "supprimé(s)", tous_les_terrains=True)

    # Remet les fiches d'origine de tous les terrains
    def restaurer_tout(self):
        resultat = restaurer_tous_les_terrains(self.installation.base_dir, self.installation.terrains)
        self.actualiser()
        self.afficher_resultat(resultat, "restauré(s)", tous_les_terrains=True)
