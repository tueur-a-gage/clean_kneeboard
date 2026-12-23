import os

import pytest

import metier

TERRAIN = "Caucasus"


@pytest.fixture
def kneeboard(tmp_path):
    dossier = tmp_path / TERRAIN / "Kneeboard"
    dossier.mkdir(parents=True)
    for nom in ("04_AD_Day_base.png", "a.png", "b.png"):
        (dossier / nom).write_text(f"contenu {nom}")
    return dossier


@pytest.fixture
def origin(tmp_path):
    return tmp_path / TERRAIN / "Kneeboard_origin"


def supprimer_tout(base_dir):
    fichiers = metier.lister_fichiers_a_supprimer(base_dir, TERRAIN)
    return metier.supprimer_fichiers(fichiers, base_dir, TERRAIN)


def noms(dossier):
    return sorted(p.name for p in dossier.iterdir())


def test_suppression_sauvegarde_et_conserve_les_04_ad(tmp_path, kneeboard, origin):
    resultat = supprimer_tout(tmp_path)
    assert sorted(resultat.reussis) == ["a.png", "b.png"]
    assert resultat.echecs == {}
    assert noms(kneeboard) == ["04_AD_Day_base.png"]
    assert noms(origin) == ["a.png", "b.png"]


def test_suppression_puis_restauration_redonne_le_contenu(tmp_path, kneeboard):
    supprimer_tout(tmp_path)
    metier.restaurer_fichiers(["a.png"], tmp_path, TERRAIN)
    assert (kneeboard / "a.png").read_text() == "contenu a.png"


def test_suppression_ignore_les_sous_dossiers(tmp_path, kneeboard):
    (kneeboard / "0sub").mkdir()
    assert supprimer_tout(tmp_path).echecs == {}
    assert noms(kneeboard) == ["04_AD_Day_base.png", "0sub"]


def test_sauvegarde_differente_jamais_ecrasee(tmp_path, kneeboard, origin):
    origin.mkdir()
    (origin / "a.png").write_text("ancienne version")
    supprimer_tout(tmp_path)
    assert (origin / "a.png").read_text() == "ancienne version"
    assert (origin / "a (2).png").read_text() == "contenu a.png"


def test_sauvegarde_identique_pas_dupliquee(tmp_path, kneeboard, origin):
    origin.mkdir()
    (origin / "a.png").write_text("contenu a.png")
    supprimer_tout(tmp_path)
    assert noms(origin) == ["a.png", "b.png"]


def test_echec_de_sauvegarde_annule_la_suppression(tmp_path, kneeboard, origin, monkeypatch):
    copie_reelle = metier.shutil.copy2

    def copie_partielle(src, dest):
        if os.path.basename(src) == "b.png":
            with open(dest, "w") as f:
                f.write("tronqué")
            raise OSError("disque plein")
        return copie_reelle(src, dest)

    monkeypatch.setattr(metier.shutil, "copy2", copie_partielle)
    with pytest.raises(metier.SauvegardeErreur, match="b.png"):
        supprimer_tout(tmp_path)
    assert noms(kneeboard) == ["04_AD_Day_base.png", "a.png", "b.png"]
    assert "b.png" not in noms(origin)
    assert not [nom for nom in noms(origin) if nom.endswith(".tmp")]


def test_suppression_continue_apres_une_erreur(tmp_path, kneeboard, monkeypatch):
    suppression_reelle = os.remove

    def suppression(chemin):
        if os.path.basename(chemin) == "a.png":
            raise PermissionError("fichier verrouillé")
        suppression_reelle(chemin)

    monkeypatch.setattr(metier.os, "remove", suppression)
    resultat = supprimer_tout(tmp_path)
    assert resultat.reussis == ["b.png"]
    assert list(resultat.echecs) == ["a.png"]
    assert noms(kneeboard) == ["04_AD_Day_base.png", "a.png"]


def test_restauration_cree_kneeboard_et_signale_les_echecs(tmp_path, origin):
    origin.mkdir(parents=True)
    (origin / "a.png").write_text("a")
    resultat = metier.restaurer_fichiers(["absent.png", "a.png"], tmp_path, TERRAIN)
    assert resultat.reussis == ["a.png"]
    assert list(resultat.echecs) == ["absent.png"]
    assert noms(tmp_path / TERRAIN / "Kneeboard") == ["a.png"]


def test_lister_terrains_dossier_absent(tmp_path):
    assert metier.lister_terrains(str(tmp_path / "absent")) == []


def test_lister_terrains_tries_sans_les_fichiers(tmp_path):
    for nom in ("Syria", "caucasus", "Nevada"):
        (tmp_path / nom).mkdir()
    (tmp_path / "lisez-moi.txt").write_text("")
    assert metier.lister_terrains(str(tmp_path)) == ["caucasus", "Nevada", "Syria"]


def test_dossier_des_terrains_de_dcs(tmp_path):
    assert metier.dossier_terrains(str(tmp_path)) == str(tmp_path / "Mods" / "terrains")


@pytest.mark.parametrize("dossier, dossier_dcs", [
    (r"S:\DCS World", r"S:\DCS World"),
    (r"S:\DCS World\Mods\terrains", r"S:\DCS World"),
    (r"S:\DCS World\Mods", r"S:\DCS World"),
    (r"S:\DCS World\MODS\Terrains\\", r"S:\DCS World"),
    ("/mnt/s/DCS World/Mods/terrains/", "/mnt/s/DCS World"),
    (r"S:\DCS World\Mods\aircraft", r"S:\DCS World\Mods\aircraft"),
    (r"S:\Mods terrains", r"S:\Mods terrains"),
])
def test_dossier_dcs_depuis(dossier, dossier_dcs):
    assert metier.dossier_dcs_depuis(dossier) == dossier_dcs


# os.listdir ne trie pas : sous Linux, l'ordre dépend du système de fichiers
@pytest.mark.parametrize("dossier, lister", [
    ("Kneeboard", metier.lister_fichiers_a_supprimer),
    ("Kneeboard_origin", metier.lister_fichiers_origin),
])
def test_listes_triees_sans_tenir_compte_de_la_casse(tmp_path, monkeypatch, dossier, lister):
    chemin = tmp_path / TERRAIN / dossier
    chemin.mkdir(parents=True)
    for nom in ("c.png", "B.png", "a.png"):
        (chemin / nom).write_text(nom)
    monkeypatch.setattr(metier.os, "listdir", lambda d: ["c.png", "B.png", "a.png"])
    assert lister(str(tmp_path), TERRAIN) == ["a.png", "B.png", "c.png"]


# Un fichier est soit à supprimer, soit à restaurer : une sauvegarde déjà
# présente dans Kneeboard n'est plus à restaurer (Windows ignore la casse)
def test_fichiers_a_restaurer_absents_du_kneeboard(tmp_path, kneeboard, origin):
    origin.mkdir()
    for nom in ("A.PNG", "c.png", "04_AD_Day_base.png"):
        (origin / nom).write_text(nom)
    assert metier.lister_fichiers_a_restaurer(str(tmp_path), TERRAIN) == ["c.png"]


def test_fichiers_a_restaurer_sans_kneeboard(tmp_path, origin):
    origin.mkdir(parents=True)
    (origin / "a.png").write_text("a")
    assert metier.lister_fichiers_a_restaurer(str(tmp_path), TERRAIN) == ["a.png"]


def test_un_fichier_n_est_jamais_dans_les_deux_listes(tmp_path, kneeboard):
    base_dir = str(tmp_path)
    supprimer_tout(base_dir)
    assert metier.lister_fichiers_a_restaurer(base_dir, TERRAIN) == ["a.png", "b.png"]
    metier.restaurer_fichiers(["a.png"], base_dir, TERRAIN)
    assert metier.lister_fichiers_a_supprimer(base_dir, TERRAIN) == ["a.png"]
    assert metier.lister_fichiers_a_restaurer(base_dir, TERRAIN) == ["b.png"]


def test_terrain_dont_tout_est_restaure_n_est_pas_vide(tmp_path, kneeboard):
    supprimer_tout(str(tmp_path))
    metier.restaurer_fichiers(["a.png", "b.png"], str(tmp_path), TERRAIN)
    assert not metier.terrain_vide(str(tmp_path), TERRAIN)


def test_terrain_vide_si_seules_les_fiches_conservees_sont_sauvegardees(tmp_path, kneeboard, origin):
    for nom in ("a.png", "b.png"):
        (kneeboard / nom).unlink()
    origin.mkdir()
    (origin / "04_AD_Day_base.png").write_text("04_AD")
    assert metier.terrain_vide(str(tmp_path), TERRAIN)


# Fiches des mods de kneeboards, conservées : 04_AD_Day pour le mod de Minsk
@pytest.mark.parametrize("nom, conservee", [
    ("04_AD_Day_Caucasus_01.png", True),
    ("04_ad_day_caucasus_01.png", True),   # Windows ignore la casse
    ("04_AD_Night_Caucasus_01.png", False),
    ("04_GND_UG5X_Kobuleti.png", False),
    ("Nellis_AFB_01.png", False),
])
def test_fiches_conservees(nom, conservee):
    assert metier.est_conservee(nom) == conservee


def test_seules_les_fiches_conservees_restent(tmp_path, kneeboard):
    (kneeboard / "04_AD_Night_x.png").write_text("nuit")
    assert metier.lister_fichiers_a_supprimer(str(tmp_path), TERRAIN) == ["04_AD_Night_x.png", "a.png", "b.png"]


def test_plusieurs_prefixes_conserves(tmp_path, kneeboard, monkeypatch):
    monkeypatch.setattr(metier, "PREFIXES_CONSERVES", ("04_AD_Day", "MOD2_"))
    (kneeboard / "MOD2_carte.png").write_text("mod 2")
    assert metier.lister_fichiers_a_supprimer(str(tmp_path), TERRAIN) == ["a.png", "b.png"]
