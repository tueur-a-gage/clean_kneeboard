"""Éléments communs à tous les tests."""
import sys
import tkinter as tk
from tkinter import messagebox

import pytest
from outils import ouvrir_fenetre

from clean_kneeboard import metier
from clean_kneeboard.interface.application import Application
from clean_kneeboard.mods import Mod

# Mod Minsky Day, actif : la plupart des tests en ont besoin
MODS_DES_TESTS = (Mod("Minsky Day", "04_AD_Day", True),)


@pytest.fixture(autouse=True)
def prefixes_conserves(monkeypatch):
    monkeypatch.setattr(metier, "prefixes_conserves", ("04_AD_Day",))


# Aucun test ne lit ni n'écrit la vraie configuration de l'utilisateur
@pytest.fixture(autouse=True)
def configuration_isolee(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))


# Les suppressions et restaurations se font sans demander de confirmation
@pytest.fixture(autouse=True)
def sans_confirmation(monkeypatch):
    monkeypatch.setattr(messagebox, "askyesno",
                        lambda *args, **kwargs: pytest.fail("confirmation demandée"))


# Tk ne lit les icônes .ico que sous Windows : ailleurs, chaque test afficherait une erreur
@pytest.fixture
def root(monkeypatch):
    if sys.platform != "win32":
        monkeypatch.setattr(tk.Tk, "iconbitmap", lambda *args: None)
    fenetre = ouvrir_fenetre()
    fenetre.withdraw()
    yield fenetre
    fenetre.destroy()


# Dossier d'installation de DCS des tests, et son dossier des terrains
@pytest.fixture
def dcs(tmp_path):
    return tmp_path / "DCS World"


@pytest.fixture
def terrains(dcs):
    dossier = dcs / "Mods" / "terrains"
    dossier.mkdir(parents=True)
    return dossier


# Application ouverte sur ces fichiers, avec ces terrains
@pytest.fixture
def creer_app(root, dcs, terrains):
    def creer(*fichiers, terrains=(), mods=MODS_DES_TESTS):
        for fichier in fichiers:
            chemin = dossier_terrains / fichier
            chemin.parent.mkdir(parents=True, exist_ok=True)
            chemin.write_text(fichier)
        for terrain in terrains:
            (dossier_terrains / terrain).mkdir(exist_ok=True)
        return Application(root, str(dcs), mods=mods)

    dossier_terrains = terrains

    return creer
