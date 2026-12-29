"""Installation de DCS : état du dossier et message affiché, sans interface."""
import pytest
from outils import refuser

from clean_kneeboard import metier
from clean_kneeboard.installation import Installation


def creer(terrains, *fichiers):
    for fichier in fichiers:
        chemin = terrains / fichier
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(fichier)


# DCS introuvable : l'application ne cherche pas dans son propre dossier, et le signale (#40)
def test_aucun_dossier(tmp_path, monkeypatch):
    (tmp_path / "Mods" / "terrains" / "A").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    installation = Installation("")
    assert (installation.base_dir, installation.terrains) == ("", [])
    assert installation.etat() == ("✖ Aucun dossier choisi", False)
    assert "non trouvé" in installation.message_aucun_terrain()


def test_dossier_introuvable(tmp_path):
    installation = Installation(str(tmp_path / "absent"))
    assert installation.terrains == []
    assert installation.etat() == ("✖ Dossier introuvable", False)
    assert "Dossier introuvable" in installation.message_aucun_terrain()


# Un dossier qui existe mais n'est pas une installation de DCS
def test_dossier_sans_mods_terrains(tmp_path):
    installation = Installation(str(tmp_path))
    assert installation.etat() == ("✖ Mods\\terrains introuvable : ce n'est pas un dossier DCS", False)
    assert "Pas de dossier Mods\\terrains" in installation.message_aucun_terrain()


# Un dossier illisible n'arrête pas l'application (#63)
def test_dossier_illisible(dcs, terrains, monkeypatch):
    monkeypatch.setattr(metier.os, "listdir", refuser)
    installation = Installation(str(dcs))
    assert installation.terrains == []
    assert installation.etat() == ("✖ Mods\\terrains ne peut pas être lu", False)
    assert "disque plein" in installation.message_aucun_terrain()


def test_dossier_sans_terrain(dcs, terrains):
    installation = Installation(str(dcs))
    assert installation.etat() == ("✔ 0 terrain trouvé", True)
    assert installation.message_aucun_terrain() == f"Aucun terrain dans {terrains}"


# Un terrain a des cartes s'il a des cartes de DCS, présentes ou retirées : un terrain
# qui n'a que des cartes de mods, ou aucune carte, n'en a pas
@pytest.mark.parametrize("fichiers, texte", [
    (("A/Kneeboard/a.png",), "✔ 1 terrain trouvé, 1 avec des cartes"),
    (("A/Kneeboard/a.png", "B/Kneeboard_origin/b.png", "C/Kneeboard/04_AD_Day_c.png", "D/notes.txt"),
     "✔ 4 terrains trouvés, 2 avec des cartes"),
    (("C/Kneeboard/04_AD_Day_c.png", "D/notes.txt"), "✔ 2 terrains trouvés, aucun avec des cartes"),
])
def test_nombre_de_terrains_avec_des_cartes(dcs, terrains, fichiers, texte):
    creer(terrains, *fichiers)
    assert Installation(str(dcs)).etat() == (texte, True)


def test_compter(dcs, terrains):
    creer(terrains, "A/Kneeboard/a.png", "B/Kneeboard_origin/b.png")
    compteurs = Installation(str(dcs)).compter()
    assert {t: (c.presentes, c.retirees) for t, c in compteurs.items()} == {"A": (1, 0), "B": (0, 1)}
