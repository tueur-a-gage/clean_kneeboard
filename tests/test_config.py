import json

import pytest

from clean_kneeboard import config
from clean_kneeboard.mods import MODS_LIVRES, Mod, prefixes_actifs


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
    # Le fichier invalide est gardé : il peut contenir des mods saisis à la main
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


def lire_fichier(appdata, nom="config.json"):
    return json.loads((appdata / "CleanKneeboard" / nom).read_text(encoding="utf-8"))


def mod(nom, prefixe, actif):
    return {"nom": nom, "prefixe": prefixe, "actif": actif}


JOUR, NUIT = mod("Minsky Day", "04_AD_Day", False), mod("Minsky Night", "04_AD_Night", False)
JOUR_ACTIF = {**JOUR, "actif": True}


# Au lancement, le thème et les mods livrés sont ajoutés s'ils manquent, et les préfixes des
# versions précédentes sont convertis, sans toucher aux autres réglages (#39, #80)
@pytest.mark.parametrize("contenu, attendu", [
    (None, {"theme": "Windows Light", "mods": [JOUR, NUIT]}),
    ({"theme": "VFA-103 Light"}, {"theme": "VFA-103 Light", "mods": [JOUR, NUIT]}),
    ({"dossier_dcs": "D", "prefixes_conserves": []},
     {"dossier_dcs": "D", "theme": "Windows Light", "mods": [JOUR, NUIT]}),
    ({"theme": "x", "prefixes_conserves": ["04_ad_day", " MOD_ "]},
     {"theme": "x", "mods": [JOUR_ACTIF, NUIT, mod("MOD_", "MOD_", True)]}),
    # Une ancienne liste ajoutée à côté de la nouvelle
    ({"theme": "x", "mods": [JOUR], "prefixes_conserves": ["04_AD_Day"]}, {"theme": "x", "mods": [JOUR_ACTIF]}),
])
def test_completer_la_configuration(appdata, contenu, attendu):
    if contenu is not None:
        ecrire_config(appdata, contenu)
    config.completer_config()
    assert lire_fichier(appdata) == attendu


# Un fichier complet n'est pas réécrit : un mod retiré à la main ne revient pas.
# Un fichier invalide n'est pas modifié.
@pytest.mark.parametrize("texte", ['{"theme":"x",  "mods":[]}', '{"mods": [', '{"theme":"x", "mods": "MOD_"}',
                                   '{"theme":"x", "prefixes_conserves": ["MOD_", 3]}'])
def test_configuration_laissee_telle_quelle(appdata, texte):
    ecrire_config(appdata, {})
    fichier = appdata / "CleanKneeboard" / "config.json"
    fichier.write_text(texte, encoding="utf-8")
    config.completer_config()
    assert fichier.read_text(encoding="utf-8") == texte
    assert [p.name for p in fichier.parent.iterdir()] == ["config.json"]


def test_charger_les_mods(appdata):
    ecrire_config(appdata, {"mods": [JOUR_ACTIF, {"nom": " Autre ", "prefixe": " AUTRE_ "}]})
    assert config.charger_mods() == ([Mod("Minsky Day", "04_AD_Day", True), Mod("Autre", "AUTRE_", False)], "")


def test_mods_sans_configuration():
    assert config.charger_mods() == (list(MODS_LIVRES), "")
    assert not any(m.actif for m in MODS_LIVRES)


def test_tous_les_mods_retires_a_la_main(appdata):
    ecrire_config(appdata, {"mods": []})
    assert config.charger_mods() == ([], "")


@pytest.mark.parametrize("invalide", ["MOD_", {"nom": "x"}, {"nom": "x", "prefixe": " "}, {"nom": 3, "prefixe": "x"},
                                      {"nom": "x", "prefixe": "x", "actif": "true"}])
def test_mod_mal_saisi_signale(appdata, invalide):
    ecrire_config(appdata, {"mods": [invalide, JOUR_ACTIF]})
    mods, erreur = config.charger_mods()
    assert mods == [Mod("Minsky Day", "04_AD_Day", True)]
    assert "élément(s) 1 ignoré(s)" in erreur


# Les anciens préfixes valides sont conservés même si un autre est mal saisi
@pytest.mark.parametrize("prefixes, actifs", [("MOD_", []), (["MOD_", 3], ["MOD_"]), (["MOD_", " "], ["MOD_"])])
def test_anciens_prefixes_mal_saisis_signales(appdata, prefixes, actifs):
    ecrire_config(appdata, {"prefixes_conserves": prefixes})
    mods, erreur = config.charger_mods()
    assert prefixes_actifs(mods) == actifs and "prefixes_conserves" in erreur


# Virgule oubliée, contenu qui n'est pas un dictionnaire, ou texte qui n'est pas en UTF-8
@pytest.mark.parametrize("contenu", [b'{"theme": "x" "mods": []}', b'["MOD_"]', b'{"a": "\xe9"}'])
def test_fichier_illisible_signale(appdata, contenu):
    ecrire_config(appdata, {})
    (appdata / "CleanKneeboard" / "config.json").write_bytes(contenu)
    mods, erreur = config.charger_mods()
    assert prefixes_actifs(mods) == [] and "illisible" in erreur


# Le Bloc-notes de Windows peut ajouter une marque au début du fichier
def test_fichier_enregistre_par_le_bloc_notes(appdata):
    ecrire_config(appdata, {})
    (appdata / "CleanKneeboard" / "config.json").write_text(json.dumps({"mods": [JOUR_ACTIF]}), encoding="utf-8-sig")
    assert config.charger_mods() == ([Mod("Minsky Day", "04_AD_Day", True)], "")


def test_enregistrer_le_theme_garde_les_mods(appdata):
    ecrire_config(appdata, {"mods": [JOUR_ACTIF]})
    config.enregistrer_theme("VFA-103 Dark")
    assert lire_fichier(appdata) == {"mods": [JOUR_ACTIF], "theme": "VFA-103 Dark"}
    assert not (appdata / "CleanKneeboard" / "config.invalide.json").exists()


# Seul l'état du mod change : les autres réglages et les éléments mal saisis sont gardés
def test_enregistrer_un_mod(appdata):
    ecrire_config(appdata, {"theme": "x", "mods": ["mal saisi", JOUR, {**NUIT, "note": "n"}]})
    config.enregistrer_mod(Mod("Minsky Night", "04_AD_Night", True))
    assert lire_fichier(appdata) == {"theme": "x", "mods": ["mal saisi", JOUR, {**NUIT, "note": "n", "actif": True}]}
    config.enregistrer_mod(Mod("Minsky Night", "04_AD_Night", False))
    assert lire_fichier(appdata)["mods"][2]["actif"] is False
    assert not (appdata / "CleanKneeboard" / "config.invalide.json").exists()


# Si la liste des mods est à refaire, le fichier d'origine est gardé
@pytest.mark.parametrize("texte", ['{"mods": [', '{"mods": "MOD_"}', '{"prefixes_conserves": "MOD_"}'])
def test_enregistrer_un_mod_dans_un_fichier_invalide(appdata, texte):
    ecrire_config(appdata, {})
    dossier = appdata / "CleanKneeboard"
    (dossier / "config.json").write_text(texte, encoding="utf-8")
    config.enregistrer_mod(Mod("Minsky Day", "04_AD_Day", True))
    assert lire_fichier(appdata) == {"mods": [JOUR_ACTIF, NUIT]}
    assert (dossier / "config.invalide.json").read_text(encoding="utf-8") == texte
