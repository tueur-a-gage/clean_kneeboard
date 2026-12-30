"""Choix des mods à conserver, depuis la fenêtre principale."""
import tkinter as tk

from outils import couleur, etat, palette, refuser

from clean_kneeboard import config
from clean_kneeboard.interface import application
from clean_kneeboard.mods import MODS_LIVRES, Mod


def cartes_des_mods(app):
    return app.panneau_cartes.liste_mods.get(0, tk.END)


# Les listes sont mises à jour sans relancer l'application, et aucun fichier n'est touché (#80)
def test_cocher_puis_decocher_un_mod(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard/04_AD_Day_a.png", "A/Kneeboard/04_AD_Night_a.png",
                    terrains=["A"], mods=MODS_LIVRES)
    assert len(etat(app)[1]) == 3 and cartes_des_mods(app) == ()
    app.entete.bouton_mods.invoke()
    jour, nuit = app.fenetre_mods.cases

    jour.invoke()
    assert cartes_des_mods(app) == ("04_AD_Day_a.png",)
    nuit.invoke()
    assert cartes_des_mods(app) == ("04_AD_Day_a.png", "04_AD_Night_a.png")
    assert etat(app)[1] == ("a.png",)
    assert app.entete.label_alerte.cget("text") == ""
    assert [m.actif for m in config.charger_mods()[0]] == [True, True]

    jour.invoke()
    nuit.invoke()
    assert len(etat(app)[1]) == 3 and cartes_des_mods(app) == ()
    assert app.entete.label_alerte.cget("text") == "Pas de mods configurés"
    assert [m.actif for m in config.charger_mods()[0]] == [False, False]
    assert len(list((terrains / "A" / "Kneeboard").iterdir())) == 3
    assert not (terrains / "A" / "Kneeboard_origin").exists()


# Un mod coché dans la fenêtre est protégé dès le nettoyage suivant
def test_mod_coche_conserve_au_nettoyage(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard/04_AD_Night_a.png", terrains=["A"], mods=MODS_LIVRES)
    app.choisir_mod(MODS_LIVRES[1], True)
    app.nettoyer_tout()
    assert [f.name for f in (terrains / "A" / "Kneeboard").iterdir()] == ["04_AD_Night_a.png"]


# La fenêtre rouverte montre les derniers choix
def test_choix_affiche_a_la_reouverture(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"], mods=MODS_LIVRES)
    app.choisir_mod(MODS_LIVRES[1], True)
    app.entete.bouton_mods.invoke()
    assert [e.get() for e in app.fenetre_mods.etats] == [False, True]


def test_choix_non_memorise(creer_app, monkeypatch):
    monkeypatch.setattr(application, "enregistrer_mod", refuser)
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", "A/Kneeboard/a.png", terrains=["A"], mods=MODS_LIVRES)
    app.choisir_mod(MODS_LIVRES[0], True)
    assert cartes_des_mods(app) == ("04_AD_Day_a.png",)
    assert "disque plein" in app.messages.label.cget("text") and app.messages.erreur


# Le fichier illisible est remplacé et gardé à part : son erreur n'est plus affichée
def test_erreur_de_configuration_disparait_apres_un_choix(root, dcs, terrains):
    (terrains / "A" / "Kneeboard").mkdir(parents=True)
    (terrains / "A" / "Kneeboard" / "a.png").write_text("a")
    config.ecrire_config({})
    with open(config.chemin_config(), "w", encoding="utf-8") as f:
        f.write("{")
    mods, erreur = config.charger_mods()
    app = application.Application(root, str(dcs), mods=mods, erreur_config=erreur)
    assert "illisible" in app.messages.label.cget("text")
    app.choisir_mod(Mod("Minsky Day", "04_AD_Day"), True)
    assert app.messages.label.cget("text") == ""


# Le thème choisi change aussi les couleurs de la fenêtre des mods déjà ouverte
def test_theme_de_la_fenetre_ouverte(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.entete.bouton_mods.invoke()
    app.appliquer_theme("GCM Dark")
    assert couleur(app.fenetre_mods.fenetre, "background") == palette("GCM Dark")["fond"]
