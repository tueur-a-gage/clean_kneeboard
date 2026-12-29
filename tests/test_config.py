import json

import pytest

from clean_kneeboard import config


@pytest.fixture(autouse=True)
def appdata(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    # Sans cela, le résultat dépendrait de l'installation de DCS du PC qui lance les tests
    monkeypatch.setattr(config, "detecter_dossier_dcs", lambda: "")
    return tmp_path


# Aucun dossier par défaut : c'est à l'utilisateur de choisir (#40)
def test_aucun_dossier_sans_configuration_ni_detection():
    assert config.charger_dossier() == ""


# Au premier lancement, le dossier détecté est proposé (#40)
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
def test_configuration_invalide_ne_donne_aucun_dossier(appdata, contenu):
    fichier = appdata / "CleanKneeboard" / "config.json"
    fichier.parent.mkdir()
    fichier.write_text(contenu, encoding="utf-8")
    assert config.charger_dossier() == ""


def test_enregistrement_garde_les_accents(appdata):
    config.enregistrer_dossier("D:\\Jeux vidéo\\DCS World")
    texte = (appdata / "CleanKneeboard" / "config.json").read_text(encoding="utf-8")
    assert json.loads(texte) == {"dossier_dcs": "D:\\Jeux vidéo\\DCS World"}
    # Lisible tel quel : l'utilisateur modifie ce fichier à la main
    assert "Jeux vidéo" in texte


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
    # Le fichier invalide est gardé : il peut contenir des préfixes saisis à la main
    assert (fichier.parent / "config.invalide.json").read_text(encoding="utf-8") == "[]"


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


# Préfixes ajoutés à la main dans config.json (#39)
@pytest.mark.parametrize("contenu, prefixes", [
    ({"prefixes_conserves": ["04_AD_Day"]}, ["04_AD_Day"]),
    ({"prefixes_conserves": ["MOD_", " Carte_perso "]}, ["MOD_", "Carte_perso"]),
])
def test_prefixes(appdata, contenu, prefixes):
    ecrire_config(appdata, contenu)
    assert config.charger_prefixes() == (prefixes, "")


# Aucun mod défini : l'utilisateur doit le savoir, ses cartes seraient retirées
@pytest.mark.parametrize("contenu", [None, {}, {"theme": "VFA-103 Light"}, {"prefixes_conserves": []}])
def test_aucun_mod_defini_signale(appdata, contenu):
    if contenu is not None:
        ecrire_config(appdata, contenu)
    prefixes, erreur = config.charger_prefixes()
    assert (prefixes, erreur) == ([], "Pas de mods configurés")


@pytest.mark.parametrize("contenu, prefixes", [
    ({"prefixes_conserves": "MOD_"}, []),
    ({"prefixes_conserves": ["MOD_", 3]}, ["MOD_"]),
    ({"prefixes_conserves": ["MOD_", " "]}, ["MOD_"]),
])
def test_prefixes_mal_saisis_signales(appdata, contenu, prefixes):
    ecrire_config(appdata, contenu)
    valides, erreur = config.charger_prefixes()
    assert valides == prefixes and "prefixes_conserves" in erreur


# Virgule oubliée, contenu qui n'est pas un dictionnaire, ou texte qui n'est pas en UTF-8
@pytest.mark.parametrize("contenu", [b'{"theme": "x" "prefixes_conserves": ["MOD_"]}', b'["MOD_"]', b'{"a": "\xe9"}'])
def test_fichier_illisible_signale(appdata, contenu):
    ecrire_config(appdata, {})
    (appdata / "CleanKneeboard" / "config.json").write_bytes(contenu)
    prefixes, erreur = config.charger_prefixes()
    assert prefixes == [] and "illisible" in erreur


# Le Bloc-notes de Windows peut ajouter une marque au début du fichier
def test_fichier_enregistre_par_le_bloc_notes(appdata):
    ecrire_config(appdata, {})
    (appdata / "CleanKneeboard" / "config.json").write_text('{"prefixes_conserves": ["MOD_"]}', encoding="utf-8-sig")
    assert config.charger_prefixes() == (["MOD_"], "")


def test_enregistrer_le_theme_garde_les_prefixes(appdata):
    ecrire_config(appdata, {"prefixes_conserves": ["MOD_"]})
    config.enregistrer_theme("VFA-103 Dark")
    assert config.charger_prefixes() == (["MOD_"], "")
    assert not (appdata / "CleanKneeboard" / "config.invalide.json").exists()


# Au lancement, les réglages absents sont ajoutés, sans toucher aux autres (#39)
@pytest.mark.parametrize("contenu, attendu", [
    (None, {"theme": "Windows Light", "prefixes_conserves": []}),
    ({"theme": "VFA-103 Light"}, {"theme": "VFA-103 Light", "prefixes_conserves": []}),
    ({"dossier_dcs": "D", "prefixes_conserves": ["MOD_"]},
     {"dossier_dcs": "D", "prefixes_conserves": ["MOD_"], "theme": "Windows Light"}),
])
def test_completer_la_configuration(appdata, contenu, attendu):
    if contenu is not None:
        ecrire_config(appdata, contenu)
    config.completer_config()
    assert json.loads((appdata / "CleanKneeboard" / "config.json").read_text(encoding="utf-8")) == attendu


# Un fichier complet n'est pas réécrit, un fichier invalide n'est pas modifié
@pytest.mark.parametrize("texte", ['{"theme":"x",  "prefixes_conserves":["MOD_"]}', '{"prefixes_conserves": ["MOD_"'])
def test_configuration_laissee_telle_quelle(appdata, texte):
    ecrire_config(appdata, {})
    fichier = appdata / "CleanKneeboard" / "config.json"
    fichier.write_text(texte, encoding="utf-8")
    config.completer_config()
    assert fichier.read_text(encoding="utf-8") == texte
    assert [p.name for p in fichier.parent.iterdir()] == ["config.json"]
