"""Choix du dossier de DCS et dossiers inutilisables."""
import os
from tkinter import filedialog, messagebox

import pytest
from outils import couleur, etat, etats_des_boutons, refuser

from clean_kneeboard import config, metier
from clean_kneeboard.interface import application
from clean_kneeboard.interface.application import Application


def test_dossier_introuvable_au_demarrage(root, tmp_path):
    app = Application(root, str(tmp_path / "absent"))
    assert etat(app) == ("", (), ())
    assert "Dossier introuvable" in app.messages.label.cget("text")
    assert app.panneau_dossier.label_etat.cget("text") == "✖ Dossier introuvable"
    assert not app.panneau_dossier.valide


# Un dossier qui existe mais n'est pas une installation de DCS
def test_dossier_sans_mods_terrains(root, tmp_path):
    app = Application(root, str(tmp_path))
    assert app.panneau_dossier.label_etat.cget("text") == "✖ Mods\\terrains introuvable : ce n'est pas un dossier DCS"
    assert "Pas de dossier Mods\\terrains" in app.messages.label.cget("text")
    assert not app.panneau_dossier.valide


def test_dossier_dcs_valide(creer_app, dcs, terrains):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    assert app.installation.base_dir == str(terrains)
    assert app.panneau_dossier.label_dossier.cget("text") == str(dcs)
    assert app.panneau_dossier.label_etat.cget("text") == "✔ 2 terrains trouvés, 2 avec des cartes"
    assert app.panneau_dossier.valide


# L'utilisateur choisit le dossier de DCS, ou par erreur Mods ou Mods\terrains :
# c'est le dossier de DCS qui est retenu et mémorisé
@pytest.mark.parametrize("choisi", ["", "Mods", "Mods/terrains"])
def test_changer_de_dossier(root, tmp_path, monkeypatch, choisi):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    installation = tmp_path / "DCS World"
    (installation / "Mods" / "terrains" / "Syria" / "Kneeboard").mkdir(parents=True)
    (installation / "Mods" / "terrains" / "Syria" / "Kneeboard" / "s.png").write_text("s")
    app = Application(root, str(tmp_path / "absent"))

    monkeypatch.setattr(filedialog, "askdirectory", lambda **kwargs: str(installation / choisi))
    app.choisir_dossier()

    assert app.installation.dossier == str(installation)
    assert app.installation.base_dir == str(installation / "Mods" / "terrains")
    assert app.panneau_dossier.label_dossier.cget("text") == str(installation)
    assert app.panneau_dossier.label_etat.cget("text") == "✔ 1 terrain trouvé, 1 avec des cartes"
    assert couleur(app.panneau_dossier.label_etat, "foreground") == app.apparence.palette()["succes"].lower()
    assert etat(app) == ("Syria", ("s.png",), ())
    assert config.charger_dossier() == str(installation)


def test_choix_de_dossier_annule(root, tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    app = Application(root, str(tmp_path / "absent"))
    monkeypatch.setattr(filedialog, "askdirectory", lambda **kwargs: "")
    app.choisir_dossier()
    assert app.installation.dossier == str(tmp_path / "absent")
    assert not (tmp_path / "appdata").exists()


def test_dossier_sans_terrain(root, terrains, dcs):
    app = Application(root, str(dcs))
    assert "Aucun terrain dans" in app.messages.label.cget("text")
    assert app.panneau_dossier.label_etat.cget("text") == "✔ 0 terrain trouvé"


# DCS introuvable : le problème est signalé et rien n'est possible (#40)
def test_aucun_dossier_de_dcs(root):
    app = Application(root, "")
    assert app.panneau_dossier.label_etat.cget("text") == "✖ Aucun dossier choisi"
    assert "non trouvé" in app.messages.label.cget("text") and app.messages.erreur
    assert set(etats_des_boutons(app).values()) == {"disabled"}


# À l'ouverture, l'erreur n'est affichée que si aucun dossier n'est connu, puis le dossier est demandé
@pytest.mark.parametrize("connu, attendu", [(False, ["erreur", "choix"]), (True, ["choix"])])
def test_demander_le_dossier_a_l_ouverture(root, tmp_path, monkeypatch, connu, attendu):
    appels = []
    monkeypatch.setattr(messagebox, "showerror", lambda *args, **options: appels.append("erreur"))
    monkeypatch.setattr(filedialog, "askdirectory", lambda **options: appels.append("choix") or "")
    app = Application(root, str(tmp_path / "absent") if connu else "")
    app.demander_dossier()
    assert appels == attendu


# Le dossier choisi sert quand même, et l'utilisateur est prévenu
def test_dossier_non_memorise(root, tmp_path, monkeypatch):
    avertissements = []
    monkeypatch.setattr(application, "enregistrer_dossier", refuser)
    monkeypatch.setattr(messagebox, "showwarning", lambda titre, texte: avertissements.append(texte))
    monkeypatch.setattr(filedialog, "askdirectory", lambda **options: str(tmp_path))
    app = Application(root, "")
    app.choisir_dossier()
    assert app.installation.dossier == str(tmp_path)
    assert len(avertissements) == 1 and "disque plein" in avertissements[0]


# Le dossier Mods\terrains existe, mais ne peut pas être lu
@pytest.fixture
def terrains_illisibles(terrains, monkeypatch):
    listdir = os.listdir

    def lister(chemin):
        if str(chemin) == str(terrains):
            raise PermissionError("accès refusé")
        return listdir(chemin)

    monkeypatch.setattr(metier.os, "listdir", lister)


def verifier_dossier_illisible(app):
    assert app.installation.terrains == [] and etat(app) == ("", (), ())
    assert app.panneau_dossier.label_etat.cget("text") == "✖ Mods\\terrains ne peut pas être lu"
    assert not app.panneau_dossier.valide
    message = app.messages.label.cget("text")
    assert "accès refusé" in message and "Changer de dossier…" in message and app.messages.erreur
    assert set(etats_des_boutons(app).values()) == {"disabled"}


# L'application s'ouvre quand même, pour pouvoir choisir un autre dossier (#63)
def test_dossier_des_terrains_illisible_au_demarrage(root, dcs, terrains_illisibles, tmp_path, monkeypatch):
    app = Application(root, str(dcs))
    verifier_dossier_illisible(app)
    autre = tmp_path / "autre"
    (autre / "Mods" / "terrains" / "Syria" / "Kneeboard").mkdir(parents=True)
    (autre / "Mods" / "terrains" / "Syria" / "Kneeboard" / "s.png").write_text("s")
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setattr(filedialog, "askdirectory", lambda **options: str(autre))
    app.panneau_dossier.bouton_dossier.invoke()
    assert etat(app) == ("Syria", ("s.png",), ()) and app.panneau_dossier.valide


# Un dossier illisible choisi ensuite ne laisse pas les terrains du précédent à l'écran (#63)
def test_choisir_un_dossier_des_terrains_illisible(root, dcs, terrains_illisibles, tmp_path):
    autre = tmp_path / "autre"
    (autre / "Mods" / "terrains" / "Syria" / "Kneeboard").mkdir(parents=True)
    (autre / "Mods" / "terrains" / "Syria" / "Kneeboard" / "s.png").write_text("s")
    app = Application(root, str(autre))
    assert etat(app)[0] == "Syria"
    app.changer_dossier(str(dcs))
    verifier_dossier_illisible(app)
