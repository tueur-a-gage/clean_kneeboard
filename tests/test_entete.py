"""Ligne du haut : titre, choix du thème et version."""
import pytest
from outils import couleur, declencher, palette

from clean_kneeboard.interface import entete
from clean_kneeboard.interface.entete import Entete
from clean_kneeboard.interface.themes import THEMES


@pytest.fixture
def themes_choisis():
    return []


@pytest.fixture
def ligne_du_haut(root, themes_choisis):
    ligne = Entete(root, lambda: palette("VFA-103 Dark"), themes_choisis.append,
                   lambda: themes_choisis.append("mods"))
    ligne.cadre.pack()
    return ligne


@pytest.mark.parametrize("version, texte", [("1.3.0", "version 1.3.0"),
                                             ("dev", "version de développement")])
def test_numero_de_version(root, monkeypatch, version, texte):
    monkeypatch.setattr(entete, "VERSION", version)
    assert Entete(root, dict, print, print).label_version.cget("text") == texte


# De gauche à droite : le titre, le choix du thème, l'alerte et le numéro de version
def test_disposition(ligne_du_haut):
    titre, theme, alerte, version = (w.grid_info() for w in (
        ligne_du_haut.label_titre, ligne_du_haut.combo_themes.master, ligne_du_haut.label_alerte,
        ligne_du_haut.label_version))
    assert titre["row"] == theme["row"] == alerte["row"] == version["row"] == 0
    assert titre["column"] < theme["column"] < alerte["column"] < version["column"]
    # L'alerte est centrée dans la place restante
    assert alerte["sticky"] == "" and ligne_du_haut.cadre.grid_columnconfigure(alerte["column"], "weight") == 1
    assert (theme["sticky"], version["sticky"]) == ("w", "e")
    assert ligne_du_haut.label_titre.cget("text") == "Gestion des kneeboards de terrain"


def test_choix_d_un_theme(ligne_du_haut, themes_choisis):
    assert ligne_du_haut.combo_themes.cget("values") == tuple(THEMES)
    ligne_du_haut.combo_themes.set("GCM Light")
    declencher(ligne_du_haut.combo_themes, "<<ComboboxSelected>>")
    assert themes_choisis == ["GCM Light"]


def test_appliquer_theme(ligne_du_haut, themes_choisis):
    ligne_du_haut.appliquer_theme("VFA-103 Dark")
    assert ligne_du_haut.combo_themes.get() == "VFA-103 Dark"
    assert couleur(ligne_du_haut.label_titre, "foreground") == palette("VFA-103 Dark")["titre"]
    assert themes_choisis == []


# Le bouton des mods est à droite du choix du thème
def test_bouton_des_mods(ligne_du_haut, themes_choisis):
    assert ligne_du_haut.bouton_mods.master.pack_slaves()[-2:] == [ligne_du_haut.combo_themes,
                                                                  ligne_du_haut.bouton_mods]
    ligne_du_haut.bouton_mods.invoke()
    assert themes_choisis == ["mods"]


# En gras, et dans le rouge des erreurs du thème
def test_alerte_sans_mod(ligne_du_haut):
    alerte = ligne_du_haut.label_alerte
    ligne_du_haut.appliquer_theme("VFA-103 Dark")
    ligne_du_haut.signaler_mods(False)
    assert alerte.cget("text") == "Pas de mods configurés"
    assert "bold" in str(alerte.cget("font"))
    assert couleur(alerte, "foreground") == palette("VFA-103 Dark")["erreur"]
    ligne_du_haut.signaler_mods(True)
    assert alerte.cget("text") == ""


# La colonne du titre a la largeur demandée : le thème commence à cette distance du bord
def test_aligner_le_theme(ligne_du_haut):
    ligne_du_haut.aligner_theme(395)
    colonne = ligne_du_haut.combo_themes.master.grid_info()["column"]
    assert int(ligne_du_haut.cadre.grid_columnconfigure(colonne - 1, "minsize")) == 395


# À la fermeture, la ligne du haut est détruite avant la colonne des cartes
def test_aligner_le_theme_pendant_la_fermeture(ligne_du_haut):
    ligne_du_haut.cadre.destroy()
    ligne_du_haut.aligner_theme(395)
