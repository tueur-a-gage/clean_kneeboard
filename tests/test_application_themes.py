"""Thème appliqué à toute l'application."""
from tkinter import ttk

import pytest
from outils import choisir_theme, couleur, ligne, palette, refuser

from clean_kneeboard import config
from clean_kneeboard.interface import application, themes
from clean_kneeboard.interface.application import Application
from clean_kneeboard.interface.panneau_terrains import HAUTEUR_LIGNE
from clean_kneeboard.interface.themes import THEMES


@pytest.mark.parametrize("nom", [nom for nom, theme in THEMES.items() if theme.palette])
def test_theme_applique_aux_widgets(creer_app, nom):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.appliquer_theme(nom)
    p = palette(nom)
    liste = app.panneau_cartes.liste_presentes
    assert couleur(app.root, "background") == p["fond"]
    assert (couleur(liste, "background"), couleur(liste, "foreground")) == (p["surface"], p["texte"])
    assert couleur(liste, "selectbackground") == p["selection"]
    assert couleur(app.entete.label_titre, "foreground") == p["titre"]
    assert couleur(app.panneau_dossier.bouton_dossier, "background") == p["bouton"]
    assert couleur(app.panneau_terrains.case_masquer_vides, "selectcolor") == p["surface"]


@pytest.mark.parametrize("nom, logo", [
    ("Windows Light", "3rd-Wing.png"),
    ("Windows Dark", "3rd-Wing.png"),
    ("VFA-103 Dark", "VFA-103.png"),
    ("VFA-103 Light", "VFA-103.png"),
    ("GCM Light", "GCM.png"),
    ("VF-31 Dark", "VF-31.png"),
])
def test_logo_selon_le_theme(creer_app, monkeypatch, nom, logo):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    logos = []
    monkeypatch.setattr(app.logo, "afficher", logos.append)
    app.appliquer_theme(nom)
    assert logos == [logo]


def test_couleur_de_l_etat_du_dossier_selon_le_theme(root, tmp_path, creer_app):
    app = creer_app()
    app.appliquer_theme("VFA-103 Dark")
    assert couleur(app.panneau_dossier.label_etat, "foreground") == palette("VFA-103 Dark")["succes"]
    app.changer_dossier(str(tmp_path / "absent"))
    assert couleur(app.panneau_dossier.label_etat, "foreground") == palette("VFA-103 Dark")["erreur"]
    app.appliquer_theme("VFA-103 Light")
    assert couleur(app.panneau_dossier.label_etat, "foreground") == palette("VFA-103 Light")["erreur"]


def test_couleurs_des_messages_selon_le_theme(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.appliquer_theme("VFA-103 Light")
    app.messages.afficher("erreur", erreur=True)
    assert couleur(app.messages.label, "foreground") == palette("VFA-103 Light")["erreur"]
    # Le message affiché change de couleur avec le thème
    app.appliquer_theme("VFA-103 Dark")
    assert couleur(app.messages.label, "foreground") == palette("VFA-103 Dark")["erreur"]
    app.messages.afficher("ok")
    assert couleur(app.messages.label, "foreground") == palette("VFA-103 Dark")["succes"]


def test_retour_au_theme_windows_light(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    widgets = (app.root, app.panneau_cartes.liste_presentes, app.panneau_dossier.bouton_dossier)
    avant = [couleur(widget, "background") for widget in widgets]
    app.appliquer_theme("VFA-103 Dark")
    assert [couleur(widget, "background") for widget in widgets] != avant
    app.appliquer_theme("Windows Light")
    assert [couleur(widget, "background") for widget in widgets] == avant


def test_choix_du_theme_memorise(creer_app, tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    choisir_theme(app, "VFA-103 Dark")
    assert config.charger_theme() == "VFA-103 Dark"
    assert app.apparence.theme == "VFA-103 Dark"


def test_theme_au_demarrage(root, tmp_path):
    app = Application(root, str(tmp_path), theme="VFA-103 Dark")
    assert app.entete.combo_themes.get() == "VFA-103 Dark"
    assert couleur(app.root, "background") == palette("VFA-103 Dark")["fond"]


# Un thème disparu, par exemple « Pavillon noir » d'une version d'essai, donne le thème par défaut
def test_theme_inconnu_au_demarrage(root, tmp_path):
    app = Application(root, str(tmp_path), theme="Pavillon noir")
    assert app.apparence.theme == "Windows Light"
    assert app.entete.combo_themes.get() == "Windows Light"


def test_theme_non_memorise(creer_app, monkeypatch):
    monkeypatch.setattr(application, "enregistrer_theme", refuser)
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    choisir_theme(app, "VFA-103 Dark")
    assert app.apparence.theme == "VFA-103 Dark"
    assert "disque plein" in app.messages.label.cget("text") and app.messages.erreur


@pytest.mark.parametrize("nom", [nom for nom, theme in THEMES.items() if theme.palette])
def test_bouton_grise_lisible_dans_chaque_theme(creer_app, nom):
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", terrains=["A"])
    app.panneau_terrains.case_masquer_vides.invoke()
    app.appliquer_theme(nom)
    p = palette(nom)
    gris = couleur(app.panneau_cartes.bouton_retirer_tout, "disabledforeground")
    assert gris not in (p["bouton"], p["texte_bouton"])
    assert gris == themes.melanger(p["texte_bouton"], p["bouton"])


def test_liste_des_terrains_aux_couleurs_du_theme(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.appliquer_theme("VFA-103 Dark")
    style = ttk.Style(app.root)
    assert style.lookup("Treeview", "background").lower() == palette("VFA-103 Dark")["surface"]
    assert style.lookup("Treeview.Heading", "background").lower() == palette("VFA-103 Dark")["bouton"]


def test_icones_et_hauteur_des_lignes_suivent_le_theme(creer_app):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard_origin/b.png", terrains=["A", "B"])
    panneau = app.panneau_terrains
    avant = str(panneau.icones["nettoyé"])
    app.appliquer_theme("VFA-103 Dark")
    assert str(panneau.icones["nettoyé"]) != avant
    assert ligne(app, "B")[0] == "nettoyé"
    assert str(panneau.labels_totaux["nettoyé"].cget("image")) == str(panneau.icones["nettoyé"])
    assert int(ttk.Style(app.root).lookup("Treeview", "rowheight")) == HAUTEUR_LIGNE
