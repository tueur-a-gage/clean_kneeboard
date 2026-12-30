"""Fenêtre de gestion des mods."""
import pytest
from outils import couleur, declencher, palette

from clean_kneeboard.interface.fenetre_mods import SANS_MOD, FenetreMods
from clean_kneeboard.mods import Mod

MODS = [Mod("Minsky Day", "04_AD_Day", True), Mod("Autre", "AUTRE_")]


@pytest.fixture
def gestion(root):
    choix = []
    gestion = FenetreMods(root, lambda: palette("VFA-103 Dark"), lambda mod, actif: choix.append((mod.nom, actif)))
    gestion.choix = choix
    return gestion


def test_une_case_par_mod(gestion):
    gestion.ouvrir(MODS)
    assert [case.cget("text") for case in gestion.cases] == ["Minsky Day (cartes 04_AD_Day…)", "Autre (cartes AUTRE_…)"]
    assert [etat.get() for etat in gestion.etats] == [True, False]
    assert gestion.choix == []


def test_cocher_et_decocher(gestion):
    gestion.ouvrir(MODS)
    gestion.cases[1].invoke()
    gestion.cases[0].invoke()
    assert gestion.choix == [("Autre", True), ("Minsky Day", False)]


def test_aucun_mod_connu(gestion):
    gestion.ouvrir([])
    assert gestion.cases == []
    assert SANS_MOD in [w.cget("text") for w in gestion.fenetre.winfo_children()]


def test_couleurs_du_theme(gestion):
    gestion.ouvrir(MODS)
    p = palette("VFA-103 Dark")
    assert couleur(gestion.fenetre, "background") == p["fond"]
    assert (couleur(gestion.cases[0], "foreground"), couleur(gestion.cases[0], "selectcolor")) == (p["texte"],
                                                                                                p["surface"])


def test_une_seule_fenetre_puis_rouverte(gestion):
    gestion.ouvrir(MODS)
    premiere = gestion.fenetre
    gestion.ouvrir(MODS)
    assert gestion.fenetre is premiere
    declencher(premiere, "<Escape>")
    assert not premiere.winfo_exists()
    gestion.ouvrir(MODS)
    assert gestion.fenetre is not premiere and len(gestion.cases) == 2
