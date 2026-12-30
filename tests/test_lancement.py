"""Lancement de l'application."""
import time
import tkinter as tk
from types import SimpleNamespace

import pytest
from outils import refuser

from clean_kneeboard import config, lancement, metier
from clean_kneeboard.interface.application import Application
from clean_kneeboard.interface.signalement import SignalerErreur


# Lance l'application et laisse passer un instant ; renvoie ce qui a été observé
@pytest.fixture
def lancer(root, tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setattr(config, "detecter_dossier_dcs", lambda: "")
    vu = SimpleNamespace(demandes=0, fichier=tmp_path / "appdata" / "CleanKneeboard" / "config.json")
    creer = Application.__init__

    def __init__(app, *args, **options):
        creer(app, *args, **options)
        vu.app = app

    def demander(app):
        vu.demandes += 1

    def mainloop():
        fin = time.monotonic() + 0.4
        while time.monotonic() < fin:
            root.update()
            time.sleep(0.02)
        vu.signaler = root.report_callback_exception
        vu.theme, vu.dossier = vu.app.apparence.theme, vu.app.installation.dossier
        vu.message = vu.app.messages.label.cget("text")
        vu.alerte = vu.app.entete.label_alerte.cget("text")

    monkeypatch.setattr(Application, "__init__", __init__)
    monkeypatch.setattr(Application, "demander_dossier", demander)
    # Tk n'accepte pas les images dans une seconde fenêtre principale : celle des tests est utilisée
    monkeypatch.setattr(tk, "Tk", lambda: root)
    monkeypatch.setattr(root, "mainloop", mainloop)

    def executer(**contenu):
        if contenu:
            config.ecrire_config(contenu)
        lancement.lancer()
        return vu

    return executer


# Premier lancement : config.json est créé et le dossier est demandé
def test_premier_lancement(lancer):
    vu = lancer()
    assert '"nom": "Minsky Day"' in vu.fichier.read_text(encoding="utf-8")
    assert (vu.theme, vu.dossier, vu.demandes) == ("Windows Light", "", 1)
    assert vu.alerte == "Pas de mods configurés"
    assert isinstance(vu.signaler, SignalerErreur)


# Les réglages sont appliqués avant l'ouverture : sans cela, les cartes des mods seraient retirées
def test_lancement_avec_une_configuration(lancer, dcs, terrains):
    (terrains / "A" / "Kneeboard").mkdir(parents=True)
    for nom in ("MOD_a.png", "04_AD_Day_a.png"):
        (terrains / "A" / "Kneeboard" / nom).write_text(nom)
    vu = lancer(dossier_dcs=str(dcs), theme="VFA-103 Dark", prefixes_conserves=["MOD_"])
    assert (vu.theme, vu.dossier, vu.demandes, vu.message) == ("VFA-103 Dark", str(dcs), 0, "")
    assert vu.alerte == ""
    assert metier.lister_fichiers_a_supprimer(str(terrains), "A") == ["04_AD_Day_a.png"]


def test_lancement_sans_mod_defini(lancer, dcs, terrains):
    (terrains / "A" / "Kneeboard").mkdir(parents=True)
    (terrains / "A" / "Kneeboard" / "a.png").write_text("a")
    vu = lancer(dossier_dcs=str(dcs))
    assert (vu.alerte, vu.message) == ("Pas de mods configurés", "")


# config.json ne peut pas être écrit : l'application s'ouvre quand même
def test_lancement_sans_pouvoir_ecrire_la_configuration(lancer, monkeypatch, capsys):
    monkeypatch.setattr(lancement, "completer_config", refuser)
    assert lancer().demandes == 1
    assert "disque plein" in capsys.readouterr().out
