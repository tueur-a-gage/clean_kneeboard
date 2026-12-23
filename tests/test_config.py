import json

import pytest

import config


@pytest.fixture(autouse=True)
def appdata(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    # Sans cela, le résultat dépendrait de l'installation de DCS du PC qui lance les tests
    monkeypatch.setattr(config, "detecter_dossier_dcs", lambda: "")
    return tmp_path


def test_dossier_par_defaut_sans_configuration():
    assert config.charger_dossier() == config.DOSSIER_PAR_DEFAUT


def test_dossier_par_defaut():
    assert config.DOSSIER_PAR_DEFAUT == r"S:\DCS World"


# Au premier lancement, le dossier détecté passe avant le dossier par défaut (#40)
def test_dossier_detecte_sans_configuration(monkeypatch):
    monkeypatch.setattr(config, "detecter_dossier_dcs", lambda: r"E:\DCS World")
    assert config.charger_dossier() == r"E:\DCS World"


@pytest.mark.parametrize("contenu, attendu", [
    ({"dossier_dcs": r"D:\DCS"}, r"D:\DCS"),
    ({"dossier_terrains": r"D:\DCS\Mods\terrains"}, r"D:\DCS"),
])
def test_le_dossier_choisi_passe_avant_la_detection(appdata, monkeypatch, contenu, attendu):
    monkeypatch.setattr(config, "detecter_dossier_dcs", lambda: r"E:\DCS World")
    ecrire_config(appdata, contenu)
    assert config.charger_dossier() == attendu


def test_dossier_enregistre_puis_relu(appdata):
    config.enregistrer_dossier(r"D:\Jeux\DCS World")
    assert config.charger_dossier() == r"D:\Jeux\DCS World"
    assert (appdata / "CleanKneeboard" / "config.json").exists()


def ecrire_config(appdata, contenu):
    fichier = appdata / "CleanKneeboard" / "config.json"
    fichier.parent.mkdir()
    fichier.write_text(json.dumps(contenu), encoding="utf-8")


# Les versions 1.x mémorisaient le dossier Mods\terrains
@pytest.mark.parametrize("ancien, dossier_dcs", [
    (r"S:\DCS World\Mods\terrains", r"S:\DCS World"),
    (r"D:\Jeux\DCS World\mods\Terrains\\", r"D:\Jeux\DCS World"),
    ("/mnt/s/DCS World/Mods/terrains", "/mnt/s/DCS World"),
    (r"D:\Autre\dossier", r"D:\Autre\dossier"),
])
def test_ancien_dossier_des_terrains_converti(appdata, ancien, dossier_dcs):
    ecrire_config(appdata, {"dossier_terrains": ancien, "theme": "VFA-103 Dark"})
    assert config.charger_dossier() == dossier_dcs


def test_le_dossier_de_dcs_passe_avant_l_ancien_dossier(appdata):
    ecrire_config(appdata, {"dossier_terrains": r"S:\Ancien\Mods\terrains", "dossier_dcs": r"D:\DCS World"})
    assert config.charger_dossier() == r"D:\DCS World"


@pytest.mark.parametrize("contenu", ["pas du json", "{}", '{"dossier_dcs": 3}', '{"dossier_dcs": ""}',
                                     '{"dossier_terrains": 3}', '{"dossier_terrains": ""}'])
def test_configuration_invalide_donne_le_dossier_par_defaut(appdata, contenu):
    fichier = appdata / "CleanKneeboard" / "config.json"
    fichier.parent.mkdir()
    fichier.write_text(contenu, encoding="utf-8")
    assert config.charger_dossier() == config.DOSSIER_PAR_DEFAUT


def test_enregistrement_garde_les_accents(appdata):
    config.enregistrer_dossier("D:\\Jeux vidéo\\DCS World")
    contenu = json.loads((appdata / "CleanKneeboard" / "config.json").read_text(encoding="utf-8"))
    assert contenu == {"dossier_dcs": "D:\\Jeux vidéo\\DCS World"}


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
    config.enregistrer_dossier(r"D:\DCS")
    config.enregistrer_theme("VFA-103 Dark")
    assert config.charger_dossier() == r"D:\DCS"
    assert config.charger_theme() == "VFA-103 Dark"


def test_enregistrer_le_dossier_garde_le_theme():
    config.enregistrer_theme("VFA-103 Dark")
    config.enregistrer_dossier(r"D:\DCS")
    assert config.charger_theme() == "VFA-103 Dark"


def test_enregistrer_remplace_une_configuration_invalide(appdata):
    fichier = appdata / "CleanKneeboard" / "config.json"
    fichier.parent.mkdir()
    fichier.write_text("[]", encoding="utf-8")
    config.enregistrer_theme("VFA-103 Dark")
    assert config.charger_theme() == "VFA-103 Dark"


def test_journal_a_cote_de_la_configuration(appdata):
    config.journaliser("première erreur")
    config.journaliser("deuxième erreur")
    journal = appdata / "CleanKneeboard" / "erreurs.log"
    assert config.chemin_journal() == str(journal)
    contenu = journal.read_text(encoding="utf-8")
    assert contenu.index("première erreur") < contenu.index("deuxième erreur")


def test_journal_trop_gros_recommence(monkeypatch):
    monkeypatch.setattr(config, "TAILLE_MAX_JOURNAL", 10)
    config.journaliser("ancienne erreur")
    config.journaliser("nouvelle erreur")
    with open(config.chemin_journal(), encoding="utf-8") as f:
        contenu = f.read()
    assert "nouvelle erreur" in contenu and "ancienne erreur" not in contenu
