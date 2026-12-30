"""Listes, disposition des panneaux et messages de l'application."""
import os
import sys
import tkinter as tk
from tkinter import messagebox

import pytest
from outils import choisir_terrain, choix, creer_image, declencher, etat, etats_des_boutons, ligne, selectionner

from clean_kneeboard import metier
from clean_kneeboard.chemins import ICONE
from clean_kneeboard.interface.application import Application
from clean_kneeboard.interface.themes import THEMES


def test_titre(creer_app):
    app = creer_app()
    assert app.root.title() == "Gestion des kneeboards de terrain"
    assert app.entete.label_titre.cget("text") == "Gestion des kneeboards de terrain"


def test_terrain_sans_sauvegarde_reste_visible(creer_app):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", "B/Kneeboard_origin/b0.png", terrains=["A", "B"])
    assert choix(app) == ("A", "B")
    assert etat(app) == ("A", ("a.png",), ())


def test_listes_du_terrain_selectionne_quand_le_filtre_en_change(creer_app):
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    assert choix(app) == ("B",)
    assert etat(app) == ("B", ("b.png",), ())

    app.panneau_terrains.case_masquer_vides.invoke()  # afficher les terrains vides
    choisir_terrain(app, "A")
    assert choix(app) == ("A", "B")
    assert etat(app) == ("A", (), ())

    app.panneau_terrains.case_masquer_vides.invoke()  # les masquer à nouveau
    assert etat(app) == ("B", ("b.png",), ())


def test_aucun_terrain_a_afficher(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    (terrains / "A/Kneeboard/a.png").unlink()
    app.actualiser()
    assert etat(app) == ("", (), ())
    assert choix(app) == ()


def test_terrains_tous_masques(creer_app):
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", terrains=["A"])
    assert "décochez « Masquer les terrains sans rien à gérer »" in app.messages.label.cget("text")


def test_liste_des_terrains_avec_statut_et_compteurs(creer_app):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard/04_AD_Day_a.png",
                    "B/Kneeboard_origin/b.png", "B/Kneeboard/04_AD_Day_b.png",
                    "C/Kneeboard/c.png", "C/Kneeboard_origin/c0.png",
                    "D/Kneeboard/04_AD_Day_d.png", terrains=["A", "B", "C", "D"])
    assert choix(app) == ("A", "B", "C")
    assert ligne(app, "A") == ("d'origine", (1, 0, 1))
    assert ligne(app, "B") == ("nettoyé", (0, 1, 1))
    assert ligne(app, "C") == ("partiel", (1, 1, 0))
    textes = [label.cget("text") for label in app.panneau_terrains.labels_totaux.values() if label.winfo_manager()]
    assert textes == ["Nettoyés : 1", "D'origine : 1", "Partiels : 1", "Rien à gérer : 1"]
    app.panneau_terrains.case_masquer_vides.invoke()
    assert choix(app) == ("A", "B", "C", "D")
    assert ligne(app, "D") == ("rien à gérer", (0, 0, 1))


def test_choisir_un_terrain_affiche_ses_cartes(creer_app):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", "B/Kneeboard_origin/b0.png", terrains=["A", "B"])
    choisir_terrain(app, "B")
    assert etat(app) == ("B", ("b.png",), ("b0.png",))
    assert app.panneau_cartes.cadre.cget("text") == "Cartes de B"
    assert app.panneau_cartes.label_presentes.cget("text") == "Cartes DCS (1)"
    assert app.panneau_cartes.label_retirees.cget("text") == "Retirées (1)"


# Quand la liste des terrains est reconstruite (ici par la case à cocher), elle refait
# la sélection du terrain : cela ne doit pas recharger les cartes une seconde fois
def test_pas_de_rechargement_en_double(creer_app, root, monkeypatch):
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    root.update()
    appels = []
    compter = app.installation.compter
    monkeypatch.setattr(app.installation, "compter", lambda: (appels.append(1), compter())[1])
    app.panneau_terrains.case_masquer_vides.invoke()
    root.update()
    assert choix(app) == ("A", "B")
    assert len(appels) == 1
    assert app.panneau_terrains.terrain() == "B"


def test_liste_des_cartes_des_mods(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard/04_AD_Day_b.png", "A/Kneeboard/04_AD_Day_a.png",
                    "A/Kneeboard_origin/04_AD_Day_c.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    assert app.panneau_cartes.liste_mods.get(0, tk.END) == ("04_AD_Day_a.png", "04_AD_Day_b.png")
    assert app.panneau_cartes.label_mods.cget("text") == "Cartes des mods (2)"
    choisir_terrain(app, "B")
    assert app.panneau_cartes.liste_mods.get(0, tk.END) == ()
    assert app.panneau_cartes.label_mods.cget("text") == "Cartes des mods (0)"


# L'aperçu montre le fichier sélectionné : une seule liste a une sélection à la fois
def test_selectionner_dans_une_liste_vide_l_autre(creer_app, terrains):
    app = creer_app(terrains=["A"])
    creer_image(terrains / "A/Kneeboard/a.png", (10, 20))
    creer_image(terrains / "A/Kneeboard_origin/o.png", (20, 10))
    app.actualiser()
    gauche, droite = app.panneau_cartes.liste_presentes, app.panneau_cartes.liste_retirees

    selectionner(gauche, 0)
    assert (gauche.curselection(), droite.curselection()) == ((0,), ())
    assert app.apercu.image.width() < app.apercu.image.height()

    selectionner(droite, 0)
    assert (gauche.curselection(), droite.curselection()) == ((), (0,))
    assert app.apercu.image.width() > app.apercu.image.height()

    selectionner(gauche, 0)
    assert (gauche.curselection(), droite.curselection()) == ((0,), ())
    # Chaque aperçu remplace le précédent, au lieu de s'ajouter en dessous
    assert len(app.apercu.cadre.winfo_children()) == 1
    app.actualiser()
    vide, = app.apercu.cadre.winfo_children()
    assert vide.cget("text") == "Aucun fichier sélectionné"


# Une carte d'un mod s'affiche dans l'aperçu ; les autres listes sont désélectionnées
# et aucune action ne s'applique à elle
def test_selectionner_une_carte_d_un_mod(creer_app, terrains):
    app = creer_app(terrains=["A"])
    creer_image(terrains / "A/Kneeboard/a.png", (10, 20))
    creer_image(terrains / "A/Kneeboard/04_AD_Day_m.png", (30, 10))
    app.actualiser()
    selectionner(app.panneau_cartes.liste_presentes, 0)
    selectionner(app.panneau_cartes.liste_mods, 0)
    assert app.panneau_cartes.liste_presentes.curselection() == ()
    assert app.apercu.image.width() > app.apercu.image.height()
    assert etats_des_boutons(app)["retirer_selection"] == "disabled"


def test_boutons_grises_selon_les_listes_et_la_selection(creer_app):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard_origin/b.png", terrains=["A", "B"])
    assert etats_des_boutons(app) == {
        "retirer_selection": "disabled", "retirer_tout": "normal",
        "remettre_selection": "disabled", "remettre_tout": "disabled",
        "nettoyer_tout": "normal", "restaurer_tout": "normal",
    }
    selectionner(app.panneau_cartes.liste_presentes, 0)
    assert etats_des_boutons(app)["retirer_selection"] == "normal"

    choisir_terrain(app, "B")
    assert etats_des_boutons(app) == {
        "retirer_selection": "disabled", "retirer_tout": "disabled",
        "remettre_selection": "disabled", "remettre_tout": "normal",
        "nettoyer_tout": "normal", "restaurer_tout": "normal",
    }
    selectionner(app.panneau_cartes.liste_retirees, 0)
    assert etats_des_boutons(app)["remettre_selection"] == "normal"


def test_boutons_grises_sans_terrain(creer_app):
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", terrains=["A"])
    assert set(etats_des_boutons(app).values()) == {"disabled"}


def test_selection_videe_par_l_autre_liste_grise_son_bouton(creer_app):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard_origin/o.png", terrains=["A"])
    selectionner(app.panneau_cartes.liste_presentes, 0)
    selectionner(app.panneau_cartes.liste_retirees, 0)
    etats = etats_des_boutons(app)
    assert (etats["retirer_selection"], etats["remettre_selection"]) == ("disabled", "normal")


# Un terrain illisible est signalé, et les autres restent utilisables (#34)
def test_terrain_illisible(creer_app, monkeypatch):
    listdir = os.listdir

    def lister(chemin):
        if os.path.basename(os.path.dirname(str(chemin))) == "B":
            raise PermissionError("accès refusé")
        return listdir(chemin)

    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", terrains=("A", "B"))
    assert not app.panneau_terrains.labels_totaux[metier.ILLISIBLE].winfo_manager()
    monkeypatch.setattr(os, "listdir", lister)
    app.actualiser()
    assert choix(app) == ("A", "B")
    assert app.panneau_terrains.labels_totaux[metier.ILLISIBLE].winfo_manager() == "grid"
    assert app.panneau_terrains.arbre.item("B", "values") == ("?", "?", "?")
    choisir_terrain(app, "B")
    assert etat(app) == ("B", (), ())
    assert "accès refusé" in app.messages.label.cget("text") and app.messages.erreur
    choisir_terrain(app, "A")
    assert etat(app) == ("A", ("a.png",), ())
    assert app.messages.label.cget("text") == ""


# Sans mod configuré, la ligne du haut le signale, sans fenêtre ni blocage (#39, #78)
def test_pas_de_mods_configures(creer_app, monkeypatch):
    monkeypatch.setattr(messagebox, "showerror", lambda *args, **options: pytest.fail("fenêtre ouverte"))
    metier.definir_prefixes_conserves([])
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    alerte = app.entete.label_alerte
    assert (alerte.cget("text"), app.messages.label.cget("text")) == ("Pas de mods configurés", "")
    assert etats_des_boutons(app)["nettoyer_tout"] == "normal"
    # Le résultat d'une action ne la remplace pas
    app.supprimer_tous_les_fichiers()
    assert app.messages.label.cget("text") == "1 fichier(s) supprimé(s)."
    assert alerte.cget("text") == "Pas de mods configurés"
    # Elle disparaît dès qu'un mod est configuré
    metier.definir_prefixes_conserves(["MOD_"])
    app.actualiser()
    assert alerte.cget("text") == ""


# Les autres problèmes de config.json restent dans la zone des messages, jusqu'au résultat d'une action
def test_erreur_de_configuration_dans_les_messages(root, dcs, terrains):
    for terrain in ("A", "B"):
        (terrains / terrain / "Kneeboard").mkdir(parents=True)
        (terrains / terrain / "Kneeboard" / "a.png").write_text("a")
    app = Application(root, str(dcs), erreur_config="config.json est illisible")
    assert app.messages.label.cget("text") == "config.json est illisible" and app.messages.erreur
    app.supprimer_tous_les_fichiers()
    assert app.messages.label.cget("text") == "1 fichier(s) supprimé(s)."
    choisir_terrain(app, "B")
    assert app.messages.label.cget("text") == "config.json est illisible"


# L'alerte tient dans la ligne du haut : elle n'élargit la fenêtre dans aucun thème
@pytest.mark.parametrize("nom", THEMES)
def test_alerte_sans_mod_n_elargit_pas_la_fenetre(creer_app, nom):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.appliquer_theme(nom)
    app.root.update_idletasks()
    # Fenêtre cachée : l'alignement du thème sur les cartes n'est pas toujours déjà fait
    app.entete.aligner_theme(app.panneau_cartes.cadre.winfo_x())
    app.root.update_idletasks()
    largeur = app.root.winfo_reqwidth()
    app.entete.signaler_mods(False)
    app.root.update_idletasks()
    assert app.root.winfo_reqwidth() == largeur


# Le dossier de DCS est en bas à droite, sous l'aperçu.
# La fenêtre des tests est masquée : la disposition se vérifie par la structure.
def test_dossier_sous_l_apercu(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    apercu, dossier = app.apercu.cadre.grid_info(), app.panneau_dossier.cadre.grid_info()
    assert apercu["column"] == dossier["column"] == 2
    assert (apercu["row"], dossier["row"]) == (0, 1)
    assert "s" in dossier["sticky"]


# Le choix du thème commence au-dessus de la gauche de la colonne des cartes, et la ligne du haut
# a la même marge à gauche que les colonnes
def test_choix_du_theme_aligne_sur_la_colonne_des_cartes(creer_app, monkeypatch):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    haut, cartes = app.entete.cadre, app.panneau_cartes.cadre
    monkeypatch.setattr(cartes, "winfo_x", lambda: 395)
    declencher(cartes, "<Configure>")
    assert int(haut.grid_columnconfigure(0, "minsize")) == 395
    assert haut.pack_info()["padx"] == cartes.master.pack_info()["padx"]
    assert app.root.pack_slaves()[0] == haut


# Le logo est en bas de la colonne des terrains, qui descend jusqu'au bas de la ligne
# du dossier de DCS et du choix du thème : son bas est à leur niveau
def test_logo_au_niveau_du_dossier(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    cadre = app.logo.label.master
    colonne = cadre.master
    assert cadre.pack_info()["side"] == "bottom"
    # Centré sous les terrains
    assert cadre.pack_info()["anchor"] == "center"
    # La liste des terrains s'étire jusqu'au logo
    terrains = app.panneau_terrains.cadre
    assert terrains.master == colonne
    assert int(terrains.pack_info()["expand"]) and terrains.pack_info()["fill"] == "both"
    info = colonne.grid_info()
    assert (info["row"], info["column"], info["rowspan"]) == (0, 0, 2)
    assert "s" in info["sticky"]


# « by Tag » est dans le coin en bas à gauche : il ne déplace pas le logo, ne le recouvre pas
# et n'agrandit pas la fenêtre (#79)
@pytest.mark.parametrize("nom", THEMES)
def test_auteur_en_bas_a_gauche(creer_app, nom):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.appliquer_theme(nom)
    auteur, logo = app.label_auteur, app.logo.cadre
    assert auteur.cget("text") == "by Tag"
    colonne = auteur.master
    assert colonne == logo.master
    info = auteur.place_info()
    assert (int(info["x"]), float(info["rely"]), info["anchor"]) == (0, 1, "sw")
    app.root.update_idletasks()
    assert auteur.winfo_reqwidth() <= (colonne.winfo_reqwidth() - logo.winfo_reqwidth()) // 2
    taille = app.root.winfo_reqwidth(), app.root.winfo_reqheight()
    auteur.place_forget()
    app.root.update_idletasks()
    assert (app.root.winfo_reqwidth(), app.root.winfo_reqheight()) == taille


# Une icône illisible n'empêche pas d'ouvrir l'application
def test_icone_illisible(creer_app, monkeypatch, capsys):
    def icone(*args):
        raise tk.TclError("icône illisible")

    monkeypatch.setattr(tk.Tk, "iconbitmap", icone)
    creer_app("A/Kneeboard/a.png", terrains=["A"])
    assert "icône illisible" in capsys.readouterr().out


# L'application s'ouvre même si son icône est illisible : seul ce test le signalerait
@pytest.mark.skipif(sys.platform != "win32", reason="icônes .ico de Windows")
def test_windows_lit_l_icone(root):
    root.iconbitmap(ICONE)
