"""Erreurs imprévues : message et journal."""
import re
import sys
import tkinter as tk
from tkinter import messagebox

import pytest

from clean_kneeboard import config
from clean_kneeboard.interface import signalement
from clean_kneeboard.interface.signalement import SignalerErreur


# Fenêtre dont les erreurs imprévues sont signalées, et liste des messages affichés
@pytest.fixture
def erreurs(root, tmp_path, monkeypatch):
    messages = []
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setattr(messagebox, "showerror", lambda titre, texte, **options: messages.append(texte))
    root.report_callback_exception = SignalerErreur(root)
    return messages


def lire_journal():
    with open(config.chemin_journal(), encoding="utf-8") as f:
        return f.read()


# L'exe n'a pas de console : une erreur imprévue doit être affichée et journalisée (#37)
def test_erreur_imprevue_affichee_et_journalisee(root, erreurs, monkeypatch):
    monkeypatch.setattr(sys, "stderr", None)
    tk.Button(root, command=lambda: 1 / 0).invoke()  # appel direct par Tcl, comme un clic
    assert len(erreurs) == 1
    assert "ZeroDivisionError" in erreurs[0] and config.chemin_journal() in erreurs[0]
    assert "Traceback" in lire_journal()


def test_erreur_affichee_meme_sans_journal(root, erreurs, monkeypatch):
    def journaliser(texte):
        raise OSError("disque plein")

    monkeypatch.setattr(signalement, "journaliser", journaliser)
    tk.Button(root, command=lambda: 1 / 0).invoke()
    assert "ZeroDivisionError" in erreurs[0] and "disque plein" in erreurs[0]


# Une erreur répétée pendant que le message est ouvert n'en ouvre pas d'autres
def test_un_seul_message_d_erreur_a_la_fois(root, erreurs, monkeypatch):
    bouton = tk.Button(root, command=lambda: 1 / 0)

    def afficher(titre, texte, **options):
        erreurs.append(texte)
        if len(erreurs) < 5:
            bouton.invoke()

    monkeypatch.setattr(messagebox, "showerror", afficher)
    bouton.invoke()
    assert len(erreurs) == 1
    assert len(re.findall(r"^\d{4}-\d\d-\d\d ", lire_journal(), re.MULTILINE)) == 2
    bouton.invoke()
    assert len(erreurs) == 2
