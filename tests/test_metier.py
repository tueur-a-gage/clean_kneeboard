import os
import stat
import sys

import pytest

from clean_kneeboard import metier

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


def test_sauvegarde_perimee_remplacee(tmp_path, kneeboard, origin):
    origin.mkdir()
    (origin / "a.png").write_text("ancienne version")
    supprimer_tout(tmp_path)
    assert noms(origin) == ["a.png", "b.png"]
    assert (origin / "a.png").read_text() == "contenu a.png"


# Seule une sauvegarde périmée est remplacée : une sauvegarde identique n'est pas réécrite
def test_sauvegarde_identique_pas_reecrite(tmp_path, kneeboard, origin, monkeypatch):
    origin.mkdir()
    (origin / "a.png").write_text("contenu a.png")
    copies = []
    copie_reelle = metier.shutil.copy2
    monkeypatch.setattr(metier.shutil, "copy2",
                        lambda src, dest: (copies.append(os.path.basename(src)), copie_reelle(src, dest)))
    supprimer_tout(tmp_path)
    assert copies == ["b.png"]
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
    assert metier.dossier_terrains("") == ""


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


def test_terrain_dont_tout_est_restaure_est_d_origine(tmp_path, kneeboard):
    supprimer_tout(str(tmp_path))
    metier.restaurer_fichiers(["a.png", "b.png"], str(tmp_path), TERRAIN)
    assert metier.compter(str(tmp_path), TERRAIN).statut == metier.D_ORIGINE


def test_rien_a_gerer_si_seules_les_fiches_conservees_sont_sauvegardees(tmp_path, kneeboard, origin):
    for nom in ("a.png", "b.png"):
        (kneeboard / nom).unlink()
    origin.mkdir()
    (origin / "04_AD_Day_base.png").write_text("04_AD")
    assert metier.compter(str(tmp_path), TERRAIN).statut == metier.RIEN_A_GERER


# Fiches des mods de kneeboards, conservées : 04_AD_Day pour le mod Minsky Day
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


def test_plusieurs_prefixes_conserves(tmp_path, kneeboard):
    metier.definir_prefixes_conserves(["04_AD_Day", "MOD2_"])
    (kneeboard / "MOD2_carte.png").write_text("mod 2")
    assert metier.lister_fichiers_a_supprimer(str(tmp_path), TERRAIN) == ["a.png", "b.png"]


def creer(base, *fichiers):
    for fichier in fichiers:
        chemin = base / fichier
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(f"contenu {fichier}")


def test_fiches_conservees_du_kneeboard(tmp_path, kneeboard):
    (kneeboard / "04_AD_Day_sous_dossier.png").mkdir()
    assert metier.lister_fichiers_conserves(tmp_path, TERRAIN) == ["04_AD_Day_base.png"]
    assert metier.lister_fichiers_conserves(tmp_path, "Absent") == []


@pytest.mark.parametrize("fichiers, compteurs, statut", [
    (["T/Kneeboard/a.png", "T/Kneeboard/04_AD_Day_x.png"], (1, 0, 1), metier.D_ORIGINE),
    (["T/Kneeboard_origin/a.png", "T/Kneeboard/04_AD_Day_x.png"], (0, 1, 1), metier.NETTOYE),
    (["T/Kneeboard/a.png", "T/Kneeboard_origin/a.png", "T/Kneeboard_origin/b.png"], (1, 1, 0), metier.PARTIEL),
    (["T/Kneeboard/04_AD_Day_x.png", "T/Kneeboard/04_AD_Day_y.png"], (0, 0, 2), metier.RIEN_A_GERER),
    ([], (0, 0, 0), metier.RIEN_A_GERER),
])
def test_compteurs_et_statut(tmp_path, fichiers, compteurs, statut):
    (tmp_path / "T").mkdir()
    creer(tmp_path, *fichiers)
    c = metier.compter(tmp_path, "T")
    assert (c.presentes, c.retirees, c.mods) == compteurs
    assert c.statut == statut


def test_nettoyer_tous_les_terrains(tmp_path):
    creer(tmp_path, "A/Kneeboard/a.png", "A/Kneeboard/04_AD_Day_a.png",
          "B/Kneeboard/b1.png", "B/Kneeboard/b2.png", "C/Kneeboard/04_AD_Day_c.png", "D/Kneeboard_origin/d.png")
    resultat = metier.nettoyer_tous_les_terrains(tmp_path, ["A", "B", "C", "D"])
    assert sorted(resultat.reussis) == ["A/a.png", "B/b1.png", "B/b2.png"]
    assert resultat.echecs == {}
    assert noms(tmp_path / "A/Kneeboard") == ["04_AD_Day_a.png"]
    assert noms(tmp_path / "A/Kneeboard_origin") == ["a.png"]
    assert not (tmp_path / "B/Kneeboard").exists() or noms(tmp_path / "B/Kneeboard") == []
    assert noms(tmp_path / "B/Kneeboard_origin") == ["b1.png", "b2.png"]
    assert noms(tmp_path / "C/Kneeboard") == ["04_AD_Day_c.png"]
    assert not (tmp_path / "C/Kneeboard_origin").exists()


# Une sauvegarde impossible sur un terrain ne touche pas ce terrain, mais les autres sont nettoyés
def test_nettoyer_tout_un_terrain_en_echec(tmp_path, monkeypatch):
    creer(tmp_path, "A/Kneeboard/a.png", "B/Kneeboard/b.png", "C/Kneeboard/c.png")
    copie_reelle = metier.shutil.copy2

    def copie(src, dest):
        if os.path.basename(src) == "b.png":
            raise OSError("disque plein")
        return copie_reelle(src, dest)

    monkeypatch.setattr(metier.shutil, "copy2", copie)
    resultat = metier.nettoyer_tous_les_terrains(tmp_path, ["A", "B", "C"])
    assert resultat.reussis == ["A/a.png", "C/c.png"]
    assert list(resultat.echecs) == ["B"]
    assert "disque plein" in resultat.echecs["B"]
    assert noms(tmp_path / "B/Kneeboard") == ["b.png"]


def test_restaurer_tous_les_terrains(tmp_path):
    creer(tmp_path, "A/Kneeboard/04_AD_Day_a.png", "A/Kneeboard_origin/a.png",
          "B/Kneeboard_origin/b.png", "B/Kneeboard/b.png", "C/Kneeboard/c.png")
    resultat = metier.restaurer_tous_les_terrains(tmp_path, ["A", "B", "C"])
    assert resultat.reussis == ["A/a.png"]
    assert resultat.echecs == {}
    assert noms(tmp_path / "A/Kneeboard") == ["04_AD_Day_a.png", "a.png"]


def test_restaurer_tout_signale_les_echecs_avec_le_terrain(tmp_path, monkeypatch):
    creer(tmp_path, "A/Kneeboard_origin/a.png", "B/Kneeboard_origin/b.png")

    def copie(src, dest):
        raise OSError("lecture seule")

    monkeypatch.setattr(metier.shutil, "copy2", copie)
    resultat = metier.restaurer_tous_les_terrains(tmp_path, ["A", "B"])
    assert resultat.reussis == []
    assert sorted(resultat.echecs) == ["A/a.png", "B/b.png"]


# Restaurer déplace la carte : sa sauvegarde est retirée de Kneeboard_origin,
# et le dossier est supprimé une fois vide
def test_restaurer_retire_la_sauvegarde_et_le_dossier_vide(tmp_path, kneeboard, origin):
    supprimer_tout(tmp_path)
    resultat = metier.restaurer_fichiers(["a.png"], tmp_path, TERRAIN)
    assert resultat.reussis == ["a.png"] and resultat.echecs == {}
    assert noms(origin) == ["b.png"]
    assert (kneeboard / "a.png").read_text() == "contenu a.png"
    metier.restaurer_fichiers(["b.png"], tmp_path, TERRAIN)
    assert not origin.exists()
    assert noms(kneeboard) == ["04_AD_Day_base.png", "a.png", "b.png"]


def test_dossier_de_sauvegarde_non_vide_conserve(tmp_path, origin):
    creer(tmp_path, f"{TERRAIN}/Kneeboard_origin/a.png", f"{TERRAIN}/Kneeboard_origin/notes/n.txt")
    metier.restaurer_fichiers(["a.png"], tmp_path, TERRAIN)
    assert noms(origin) == ["notes"]


# Une copie qui échoue ne touche pas à la sauvegarde
def test_copie_echouee_garde_la_sauvegarde(tmp_path, monkeypatch):
    creer(tmp_path, f"{TERRAIN}/Kneeboard_origin/a.png")
    monkeypatch.setattr(metier.shutil, "copy2", lambda src, dest: (_ for _ in ()).throw(OSError("disque plein")))
    resultat = metier.restaurer_fichiers(["a.png"], tmp_path, TERRAIN)
    assert resultat.reussis == [] and "disque plein" in resultat.echecs["a.png"]
    sauvegarde = f"{TERRAIN}/Kneeboard_origin/a.png"
    assert (tmp_path / sauvegarde).read_text() == f"contenu {sauvegarde}"


# La copie est de nouveau comparée une fois en place : différente, elle ne fait pas supprimer la sauvegarde
def test_copie_differente_garde_la_sauvegarde(tmp_path, monkeypatch):
    creer(tmp_path, f"{TERRAIN}/Kneeboard_origin/a.png")
    comparaisons = iter([True, False])
    monkeypatch.setattr(metier, "sont_identiques", lambda *args: next(comparaisons))
    resultat = metier.restaurer_fichiers(["a.png"], tmp_path, TERRAIN)
    assert resultat.reussis == ["a.png"]
    assert "sauvegarde est conservée" in resultat.echecs["a.png"]
    assert noms(tmp_path / TERRAIN / "Kneeboard_origin") == ["a.png"]


# La sauvegarde ne peut pas être supprimée : la carte reste restaurée, l'échec est signalé
def test_sauvegarde_impossible_a_supprimer(tmp_path, monkeypatch):
    creer(tmp_path, f"{TERRAIN}/Kneeboard_origin/a.png")
    supprimer = metier.os.remove

    def remove(chemin):
        if "Kneeboard_origin" in str(chemin):
            raise OSError("accès refusé")
        supprimer(chemin)

    monkeypatch.setattr(metier.os, "remove", remove)
    resultat = metier.restaurer_fichiers(["a.png"], tmp_path, TERRAIN)
    assert resultat.reussis == ["a.png"]
    assert "accès refusé" in resultat.echecs["a.png"]
    assert noms(tmp_path / TERRAIN / "Kneeboard") == ["a.png"]
    assert noms(tmp_path / TERRAIN / "Kneeboard_origin") == ["a.png"]


def test_restaurer_tous_les_terrains_fait_le_menage(tmp_path):
    creer(tmp_path, "A/Kneeboard_origin/a.png", "B/Kneeboard_origin/b.png", "B/Kneeboard/04_AD_Day_b.png")
    metier.restaurer_tous_les_terrains(tmp_path, ["A", "B"])
    assert not (tmp_path / "A/Kneeboard_origin").exists()
    assert not (tmp_path / "B/Kneeboard_origin").exists()
    assert noms(tmp_path / "B/Kneeboard") == ["04_AD_Day_b.png", "b.png"]


# Une carte remise par DCS depuis l'affichage de la liste fait foi : elle n'est pas remplacée,
# et sa sauvegarde périmée est supprimée (#32, #36)
@pytest.mark.parametrize("sauvegarde", ["ancienne version", "contenu a.png"])
def test_restaurer_une_carte_deja_presente(tmp_path, kneeboard, origin, sauvegarde):
    origin.mkdir()
    (origin / "a.png").write_text(sauvegarde)
    resultat = metier.restaurer_fichiers(["a.png"], tmp_path, TERRAIN)
    assert (resultat.reussis, resultat.perimees, resultat.echecs) == ([], ["a.png"], {})
    assert (kneeboard / "a.png").read_text() == "contenu a.png"
    assert not origin.exists()


# Un dossier du même nom que la carte n'est pas une version de la carte
def test_restaurer_un_nom_deja_pris_garde_la_sauvegarde(tmp_path, kneeboard, origin):
    creer(tmp_path, f"{TERRAIN}/Kneeboard_origin/c.png")
    (kneeboard / "c.png").mkdir()
    resultat = metier.restaurer_fichiers(["c.png"], tmp_path, TERRAIN)
    assert list(resultat.echecs) == ["c.png"] and resultat.perimees == []
    assert noms(origin) == ["c.png"]


# Copie de même taille et de même date que l'original, mais au contenu abîmé, sans erreur signalée
def copie_abimee(src, dest):
    with open(src, "rb") as f:
        contenu = f.read()
    with open(dest, "wb") as f:
        f.write(b"?" * len(contenu))
    metier.shutil.copystat(src, dest)


# Une sauvegarde abîmée ne permet pas de supprimer la carte (#33)
def test_sauvegarde_abimee_annule_la_suppression(tmp_path, kneeboard, origin, monkeypatch):
    monkeypatch.setattr(metier.shutil, "copy2", copie_abimee)
    with pytest.raises(metier.SauvegardeErreur, match="diffère de l'original"):
        supprimer_tout(tmp_path)
    assert noms(kneeboard) == ["04_AD_Day_base.png", "a.png", "b.png"]
    assert noms(origin) == []


def test_restauration_abimee_garde_la_sauvegarde(tmp_path, origin, monkeypatch):
    creer(tmp_path, f"{TERRAIN}/Kneeboard_origin/a.png")
    monkeypatch.setattr(metier.shutil, "copy2", copie_abimee)
    resultat = metier.restaurer_fichiers(["a.png"], tmp_path, TERRAIN)
    assert resultat.reussis == [] and list(resultat.echecs) == ["a.png"]
    assert noms(origin) == ["a.png"]
    assert noms(tmp_path / TERRAIN / "Kneeboard") == []


# Le contenu est relu même si un fichier de même nom, taille et date a déjà été comparé
def test_comparaison_sans_cache(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for contenu, identiques in (("abc", True), ("xyz", False)):
        a.write_text("abc")
        b.write_text(contenu)
        for fichier in (a, b):
            os.utime(fichier, (1000, 1000))
        assert metier.sont_identiques(a, b) == identiques


# Dossier qui ne peut pas être lu, sur un seul terrain
def rendre_illisible(monkeypatch, terrain):
    listdir = os.listdir

    def lister(chemin):
        if os.path.basename(os.path.dirname(str(chemin))) == terrain:
            raise PermissionError("accès refusé")
        return listdir(chemin)

    monkeypatch.setattr(metier.os, "listdir", lister)


# Un terrain illisible n'interrompt pas les actions sur les autres (#34)
@pytest.mark.parametrize("action, depart, arrivee", [
    (metier.nettoyer_tous_les_terrains, "Kneeboard", "Kneeboard_origin"),
    (metier.restaurer_tous_les_terrains, "Kneeboard_origin", "Kneeboard"),
])
def test_terrain_illisible_n_interrompt_pas_les_autres(tmp_path, monkeypatch, action, depart, arrivee):
    creer(tmp_path, *(f"{t}/{depart}/c.png" for t in "ABC"))
    rendre_illisible(monkeypatch, "B")
    resultat = action(tmp_path, ["A", "B", "C"])
    assert resultat.reussis == ["A/c.png", "C/c.png"]
    assert list(resultat.echecs) == ["B"] and "accès refusé" in resultat.echecs["B"]
    assert (tmp_path / "C" / arrivee / "c.png").exists()
    assert (tmp_path / "B" / depart / "c.png").exists()


def test_compter_un_terrain_illisible(tmp_path, monkeypatch):
    creer(tmp_path, "B/Kneeboard/c.png")
    rendre_illisible(monkeypatch, "B")
    compteurs = metier.compter(tmp_path, "B")
    assert compteurs.statut == metier.ILLISIBLE and "accès refusé" in compteurs.erreur


# Une copie interrompue par un arrêt brutal n'est pas une carte (#35)
def test_copie_interrompue_absente_des_listes(tmp_path, monkeypatch):
    class Arret(BaseException):
        pass

    def arreter(*args):
        raise Arret

    creer(tmp_path, f"{TERRAIN}/Kneeboard/a.png", f"{TERRAIN}/Kneeboard/04_AD_Day_a.png",
          f"{TERRAIN}/Kneeboard_origin/b.png")
    dossier = tmp_path / TERRAIN
    monkeypatch.setattr(metier.os, "replace", arreter)
    for src, dest in (("Kneeboard/a.png", "Kneeboard_origin/a.png"), ("Kneeboard_origin/b.png", "Kneeboard/b.png"),
                      ("Kneeboard/04_AD_Day_a.png", "Kneeboard/04_AD_Day_b.png")):
        with pytest.raises(Arret):
            metier.copier_fichier(str(dossier / src), str(dossier / dest))
    assert len(noms(dossier / "Kneeboard")) == 4 and len(noms(dossier / "Kneeboard_origin")) == 2
    assert metier.lister_fichiers_a_supprimer(tmp_path, TERRAIN) == ["a.png"]
    assert metier.lister_fichiers_origin(tmp_path, TERRAIN) == ["b.png"]
    assert metier.lister_fichiers_conserves(tmp_path, TERRAIN) == ["04_AD_Day_a.png"]


# Contenu des fichiers d'un dossier, selon leur chemin
def contenus(dossier):
    return {p.relative_to(dossier).as_posix(): p.read_text() for p in dossier.rglob("*") if p.is_file()}


# DCS met à jour une carte déjà retirée : seule la version récente est gardée puis
# restaurée, et Kneeboard_origin est supprimé (#36)
def test_mise_a_jour_de_dcs_puis_restauration(tmp_path):
    kneeboard, origin = tmp_path / "T/Kneeboard", tmp_path / "T/Kneeboard_origin"
    kneeboard.mkdir(parents=True)
    for version in ("v1", "v2", "v3"):
        (kneeboard / "a.png").write_text(version)
        assert metier.nettoyer_tous_les_terrains(tmp_path, ["T"]).echecs == {}
        assert contenus(origin) == {"a.png": version}
    assert metier.restaurer_tous_les_terrains(tmp_path, ["T"]).reussis == ["T/a.png"]
    assert contenus(kneeboard) == {"a.png": "v3"}
    assert not origin.exists()


# Restaurer supprime aussi les sauvegardes périmées, même d'un terrain sans rien à restaurer
def test_restaurer_tout_supprime_les_sauvegardes_perimees(tmp_path):
    creer(tmp_path, "A/Kneeboard/a.png", "A/Kneeboard_origin/a.png", "A/Kneeboard_origin/b.png",
          "B/Kneeboard/c.png", "B/Kneeboard_origin/c.png")
    resultat = metier.restaurer_tous_les_terrains(tmp_path, ["A", "B"])
    assert (resultat.reussis, resultat.perimees, resultat.echecs) == (["A/b.png"], ["A/a.png", "B/c.png"], {})
    assert contenus(tmp_path / "A") == {"Kneeboard/a.png": "contenu A/Kneeboard/a.png",
                                        "Kneeboard/b.png": "contenu A/Kneeboard_origin/b.png"}
    assert contenus(tmp_path / "B") == {"Kneeboard/c.png": "contenu B/Kneeboard/c.png"}
    assert not (tmp_path / "B/Kneeboard_origin").exists()


def test_sauvegarde_perimee_impossible_a_supprimer(tmp_path, kneeboard, origin, monkeypatch):
    def remove(chemin):
        raise PermissionError("accès refusé")

    origin.mkdir()
    (origin / "a.png").write_text("ancienne version")
    monkeypatch.setattr(metier.os, "remove", remove)
    resultat = metier.restaurer_fichiers(["a.png"], tmp_path, TERRAIN)
    assert (resultat.reussis, resultat.perimees) == ([], [])
    assert "accès refusé" in resultat.echecs["a.png"]
    assert (kneeboard / "a.png").read_text() == "contenu a.png"


# La sauvegarde n'est pas remplacée tant que la nouvelle copie n'est pas vérifiée
def test_copie_abimee_ne_remplace_pas_la_sauvegarde(tmp_path, kneeboard, origin, monkeypatch):
    origin.mkdir()
    (origin / "a.png").write_text("ancienne version")
    monkeypatch.setattr(metier.shutil, "copy2", copie_abimee)
    with pytest.raises(metier.SauvegardeErreur):
        supprimer_tout(tmp_path)
    assert contenus(origin) == {"a.png": "ancienne version"}
    assert (kneeboard / "a.png").read_text() == "contenu a.png"


def test_dossier_du_meme_nom_que_la_carte_annule_la_suppression(tmp_path, kneeboard, origin):
    (origin / "a.png").mkdir(parents=True)
    with pytest.raises(metier.SauvegardeErreur, match="n'est pas un fichier"):
        supprimer_tout(tmp_path)
    assert noms(kneeboard) == ["04_AD_Day_base.png", "a.png", "b.png"]


# Aucun préfixe n'est écrit dans le code : sans configuration, rien n'est conservé (#39)
@pytest.mark.parametrize("prefixes", [[], [""]])
def test_sans_prefixe_aucune_fiche_conservee(prefixes):
    metier.definir_prefixes_conserves(prefixes)
    assert not metier.est_conservee("04_AD_Day_base.png")


def test_nettoyer_conserve_les_mods_definis(tmp_path, kneeboard, origin):
    metier.definir_prefixes_conserves(["04_AD_Day", "MOD_", ""])
    (kneeboard / "mod_carte.png").write_text("carte d'un mod")
    assert metier.lister_fichiers_conserves(tmp_path, TERRAIN) == ["04_AD_Day_base.png", "mod_carte.png"]
    metier.nettoyer_tous_les_terrains(tmp_path, [TERRAIN])
    assert noms(kneeboard) == ["04_AD_Day_base.png", "mod_carte.png"]
    assert noms(origin) == ["a.png", "b.png"]


# DCS réinstalle la carte pendant la restauration : elle fait foi, et n'est pas remplacée
def test_carte_apparue_pendant_la_restauration(tmp_path, kneeboard, origin, monkeypatch):
    creer(tmp_path, f"{TERRAIN}/Kneeboard_origin/c.png")
    monkeypatch.setattr(metier, "supprimer_sauvegardes_perimees",
                        lambda *args: (kneeboard / "c.png").write_text("version de DCS"))
    resultat = metier.restaurer_fichiers(["c.png"], tmp_path, TERRAIN)
    assert resultat.reussis == [] and "déjà pris" in resultat.echecs["c.png"]
    assert (kneeboard / "c.png").read_text() == "version de DCS"
    assert noms(origin) == ["c.png"]


# Le dossier vide qui ne peut pas être supprimé n'empêche pas la restauration
def test_dossier_de_sauvegarde_vide_impossible_a_supprimer(tmp_path, origin, monkeypatch):
    def rmdir(chemin):
        raise PermissionError("accès refusé")

    creer(tmp_path, f"{TERRAIN}/Kneeboard_origin/a.png")
    monkeypatch.setattr(metier.os, "rmdir", rmdir)
    resultat = metier.restaurer_fichiers(["a.png"], tmp_path, TERRAIN)
    assert (resultat.reussis, resultat.echecs) == (["a.png"], {})
    assert noms(origin) == []


# Le nom de la copie temporaire dépasse 255 caractères : la carte ne peut pas être sauvegardée
def test_nom_trop_long_annule_la_suppression(tmp_path, kneeboard, origin):
    long = "c" * 245 + ".png"
    try:
        (kneeboard / long).write_text("carte")
    except OSError as e:
        pytest.skip(f"chemins longs désactivés sur ce PC : {e}")
    with pytest.raises(metier.SauvegardeErreur):
        supprimer_tout(tmp_path)
    assert noms(kneeboard) == ["04_AD_Day_base.png", "a.png", "b.png", long]
    assert long not in noms(origin)


# --- Comportement réel de Windows, que Linux ne reproduit pas ---

windows = pytest.mark.skipif(sys.platform != "win32", reason="règles de fichiers de Windows")


# Une carte ouverte, par exemple par DCS, ne peut pas être supprimée
@windows
def test_carte_verrouillee_sous_windows(tmp_path, kneeboard, origin):
    with open(kneeboard / "a.png"):
        resultat = supprimer_tout(tmp_path)
    assert resultat.reussis == ["b.png"] and list(resultat.echecs) == ["a.png"]
    assert (kneeboard / "a.png").read_text() == "contenu a.png"
    assert noms(origin) == ["a.png", "b.png"]


@windows
def test_sauvegarde_verrouillee_sous_windows(tmp_path, kneeboard, origin):
    supprimer_tout(tmp_path)
    with open(origin / "a.png"):
        resultat = metier.restaurer_fichiers(["a.png", "b.png"], tmp_path, TERRAIN)
    assert resultat.reussis == ["a.png", "b.png"] and list(resultat.echecs) == ["a.png"]
    assert noms(kneeboard) == ["04_AD_Day_base.png", "a.png", "b.png"]
    assert noms(origin) == ["a.png"]


# Windows refuse de supprimer un fichier en lecture seule : l'échec est signalé, rien n'est perdu
@windows
def test_carte_en_lecture_seule_sous_windows(tmp_path, kneeboard, origin):
    os.chmod(kneeboard / "a.png", stat.S_IREAD)
    try:
        resultat = supprimer_tout(tmp_path)
        assert resultat.reussis == ["b.png"] and list(resultat.echecs) == ["a.png"]
        assert (kneeboard / "a.png").read_text() == (origin / "a.png").read_text() == "contenu a.png"
    finally:
        for dossier in (kneeboard, origin):
            os.chmod(dossier / "a.png", stat.S_IWRITE)


# Une sauvegarde dont le nom ne diffère que par la casse est celle de la même carte
@windows
def test_casse_des_noms_sous_windows(tmp_path, kneeboard, origin):
    creer(tmp_path, f"{TERRAIN}/Kneeboard_origin/A.PNG")
    resultat = metier.restaurer_fichiers(["A.PNG"], tmp_path, TERRAIN)
    assert (resultat.reussis, resultat.perimees, resultat.echecs) == ([], ["A.PNG"], {})
    assert (kneeboard / "a.png").read_text() == "contenu a.png"
    assert not origin.exists()
