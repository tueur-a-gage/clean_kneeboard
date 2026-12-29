import os
import sys
from types import SimpleNamespace

import pytest

from clean_kneeboard import detection

DCS, OPENBETA, INSTALLATEUR, STEAM = detection.EMPLACEMENTS


# Remplace le registre par un dictionnaire : emplacement -> dossier
@pytest.fixture
def registre(monkeypatch):
    contenu = {}
    monkeypatch.setattr(detection, "lire_registre", lambda *emplacement: contenu.get(emplacement, ""))
    return contenu


def installer(dossier):
    (dossier / "Mods" / "terrains").mkdir(parents=True)
    return str(dossier)


def test_rien_dans_le_registre(registre):
    assert detection.detecter_dossier_dcs() == ""


@pytest.mark.parametrize("emplacement", detection.EMPLACEMENTS)
def test_dossier_trouve_a_chaque_emplacement(registre, tmp_path, emplacement):
    registre[emplacement] = installer(tmp_path / "DCS World")
    assert detection.detecter_dossier_dcs() == str(tmp_path / "DCS World")


# L'installateur termine le chemin par un séparateur
def test_separateur_final_retire(registre, tmp_path):
    registre[INSTALLATEUR] = installer(tmp_path / "DCS World") + os.sep
    assert detection.detecter_dossier_dcs() == str(tmp_path / "DCS World")


def test_la_cle_de_dcs_passe_avant_steam(registre, tmp_path):
    registre[STEAM] = installer(tmp_path / "Steam")
    registre[DCS] = installer(tmp_path / "DCS World")
    assert detection.detecter_dossier_dcs() == str(tmp_path / "DCS World")


# Une installation supprimée ou déplacée peut rester dans le registre
def test_dossier_sans_terrains_ignore(registre, tmp_path):
    (tmp_path / "vide").mkdir()
    registre[DCS] = str(tmp_path / "absent")
    registre[OPENBETA] = str(tmp_path / "vide")
    registre[STEAM] = installer(tmp_path / "Steam")
    assert detection.detecter_dossier_dcs() == str(tmp_path / "Steam")


def test_sans_registre(monkeypatch):
    monkeypatch.setattr(detection, "winreg", None)
    assert detection.lire_registre(*DCS) == ""


class Cle:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


@pytest.mark.parametrize("contenu, attendu", [(r" S:\DCS World ", r"S:\DCS World"), (1, ""), (None, "")])
def test_lire_registre(monkeypatch, contenu, attendu):
    faux = SimpleNamespace(HKEY_CURRENT_USER=1, KEY_READ=1, KEY_WOW64_64KEY=2,
                           OpenKey=lambda *args: Cle(), QueryValueEx=lambda cle, valeur: (contenu, 1))
    monkeypatch.setattr(detection, "winreg", faux)
    assert detection.lire_registre(*DCS) == attendu


def test_cle_absente_ou_illisible(monkeypatch):
    def ouvrir(*args):
        raise PermissionError("accès refusé")

    monkeypatch.setattr(detection, "winreg", SimpleNamespace(HKEY_CURRENT_USER=1, KEY_READ=1, KEY_WOW64_64KEY=2,
                                                            OpenKey=ouvrir))
    assert detection.lire_registre(*DCS) == ""


# Vrai registre, en lecture seule, avec une valeur présente sur tous les Windows
@pytest.mark.skipif(sys.platform != "win32", reason="registre de Windows")
def test_vrai_registre():
    cle = r"SOFTWARE\Microsoft\Windows\CurrentVersion"
    assert os.path.isdir(detection.lire_registre("HKEY_LOCAL_MACHINE", cle, "ProgramFilesDir"))
    assert detection.lire_registre("HKEY_LOCAL_MACHINE", cle, "Valeur absente") == ""
    assert detection.lire_registre("HKEY_LOCAL_MACHINE", cle + r"\Clé absente", "Path") == ""
