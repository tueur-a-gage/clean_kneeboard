"""Ouverture de la fenêtre des tests : un test ne doit pas être ignoré sans bruit."""
import sys
import time
import tkinter as tk

import pytest
from outils import ESSAIS_FENETRE, ouvrir_fenetre


class TkCapricieux:
    """Remplace tk.Tk : échoue les `echecs` premières fois."""

    def __init__(self, echecs):
        self.echecs = echecs
        self.appels = 0

    def __call__(self):
        self.appels += 1
        if self.appels <= self.echecs:
            raise tk.TclError("couldn't connect to display")
        return "fenêtre"


# Ce que fait ouvrir_fenetre : « ouverte », « ignoré » ou « échec ».
# Un test ignoré à l'intérieur de ces tests les ferait ignorer eux aussi, d'où ce relevé.
def resultat_ouverture(monkeypatch, echecs):
    tk_capricieux = TkCapricieux(echecs)
    monkeypatch.setattr(tk, "Tk", tk_capricieux)
    monkeypatch.setattr(time, "sleep", lambda secondes: None)
    try:
        ouvrir_fenetre()
        return "ouverte"
    except pytest.skip.Exception:
        return "ignoré"
    except pytest.fail.Exception:
        return "échec"


def test_fenetre_ouverte_apres_une_erreur_passagere(monkeypatch):
    monkeypatch.setenv("CI", "true")
    assert resultat_ouverture(monkeypatch, echecs=ESSAIS_FENETRE - 1) == "ouverte"


# Sans affichage attendu, un seul essai : les tests de l'interface sont ignorés sans attendre
def test_sans_affichage_sous_linux_un_seul_essai(monkeypatch):
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    tk_capricieux = TkCapricieux(echecs=ESSAIS_FENETRE)
    monkeypatch.setattr(tk, "Tk", tk_capricieux)
    with pytest.raises(pytest.skip.Exception):
        ouvrir_fenetre()
    assert tk_capricieux.appels == 1


def test_sans_fenetre_dans_github_actions_le_test_echoue(monkeypatch):
    monkeypatch.setenv("CI", "true")
    monkeypatch.setattr(sys, "platform", "linux")
    assert resultat_ouverture(monkeypatch, echecs=ESSAIS_FENETRE) == "échec"


def test_sans_fenetre_sous_windows_le_test_echoue(monkeypatch):
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setattr(sys, "platform", "win32")
    assert resultat_ouverture(monkeypatch, echecs=ESSAIS_FENETRE) == "échec"


def test_sans_affichage_sous_linux_le_test_est_ignore(monkeypatch):
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    assert resultat_ouverture(monkeypatch, echecs=ESSAIS_FENETRE) == "ignoré"
