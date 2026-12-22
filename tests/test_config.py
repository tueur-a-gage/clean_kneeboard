import json

import pytest

import config


@pytest.fixture(autouse=True)
def appdata(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    return tmp_path


def test_dossier_par_defaut_sans_configuration():
    assert config.charger_dossier() == config.DOSSIER_PAR_DEFAUT


def test_dossier_enregistre_puis_relu(appdata):
    config.enregistrer_dossier(r"D:\Jeux\DCS World\Mods\terrains")
    assert config.charger_dossier() == r"D:\Jeux\DCS World\Mods\terrains"
    assert (appdata / "CleanKneeboard" / "config.json").exists()


@pytest.mark.parametrize("contenu", ["pas du json", "{}", '{"dossier_terrains": 3}', '{"dossier_terrains": ""}'])
def test_configuration_invalide_donne_le_dossier_par_defaut(appdata, contenu):
    fichier = appdata / "CleanKneeboard" / "config.json"
    fichier.parent.mkdir()
    fichier.write_text(contenu, encoding="utf-8")
    assert config.charger_dossier() == config.DOSSIER_PAR_DEFAUT


def test_enregistrement_garde_les_accents(appdata):
    config.enregistrer_dossier("D:\\Jeux vidéo\\terrains")
    contenu = json.loads((appdata / "CleanKneeboard" / "config.json").read_text(encoding="utf-8"))
    assert contenu == {"dossier_terrains": "D:\\Jeux vidéo\\terrains"}


def test_theme_par_defaut_sans_configuration():
    assert config.charger_theme() == config.THEME_PAR_DEFAUT


def test_theme_enregistre_puis_relu():
    config.enregistrer_theme("VFA-103 Dark")
    assert config.charger_theme() == "VFA-103 Dark"


@pytest.mark.parametrize("contenu", ["pas du json", "[]", '{"theme": 3}', '{"theme": ""}'])
def test_theme_invalide_donne_le_theme_par_defaut(appdata, contenu):
    fichier = appdata / "CleanKneeboard" / "config.json"
    fichier.parent.mkdir()
    fichier.write_text(contenu, encoding="utf-8")
    assert config.charger_theme() == config.THEME_PAR_DEFAUT


# Le dossier et le thème sont dans le même fichier : enregistrer l'un ne perd pas l'autre
def test_enregistrer_le_theme_garde_le_dossier():
    config.enregistrer_dossier(r"D:\DCS\Mods\terrains")
    config.enregistrer_theme("VFA-103 Dark")
    assert config.charger_dossier() == r"D:\DCS\Mods\terrains"
    assert config.charger_theme() == "VFA-103 Dark"


def test_enregistrer_le_dossier_garde_le_theme():
    config.enregistrer_theme("VFA-103 Dark")
    config.enregistrer_dossier(r"D:\DCS\Mods\terrains")
    assert config.charger_theme() == "VFA-103 Dark"


def test_enregistrer_remplace_une_configuration_invalide(appdata):
    fichier = appdata / "CleanKneeboard" / "config.json"
    fichier.parent.mkdir()
    fichier.write_text("[]", encoding="utf-8")
    config.enregistrer_theme("VFA-103 Dark")
    assert config.charger_theme() == "VFA-103 Dark"
