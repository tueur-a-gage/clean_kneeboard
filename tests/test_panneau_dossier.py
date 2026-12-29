"""Dossier de DCS et fenêtre pour le choisir."""
from tkinter import filedialog

import pytest
from outils import couleur, palette

from clean_kneeboard.interface.panneau_dossier import PanneauDossier, demander_dossier_dcs


@pytest.fixture
def panneau(root):
    appels = []
    panneau = PanneauDossier(root, lambda: palette("VFA-103 Dark"), 520, lambda: appels.append("choisir"))
    panneau.cadre.pack()
    panneau.appels = appels
    return panneau


@pytest.mark.parametrize("valide, role", [(True, "succes"), (False, "erreur")])
def test_afficher(panneau, valide, role):
    panneau.afficher("S:\\DCS World", "état", valide)
    assert panneau.label_dossier.cget("text") == "S:\\DCS World"
    assert panneau.label_etat.cget("text") == "état"
    assert couleur(panneau.label_etat, "foreground") == palette("VFA-103 Dark")[role]


def test_bouton(panneau):
    assert panneau.bouton_dossier.cget("text") == "Changer de dossier…"
    panneau.bouton_dossier.invoke()
    assert panneau.appels == ["choisir"]


# Sur deux lignes : le chemin, puis l'état et le bouton
def test_disposition(panneau):
    chemin, etat = panneau.label_dossier.master, panneau.label_etat.master
    assert panneau.cadre.pack_slaves() == [chemin, etat]
    assert panneau.bouton_dossier.master == etat


# Un chemin long passe à la ligne : la colonne garde la largeur de l'aperçu
def test_chemin_long_n_elargit_pas_la_colonne(panneau, root):
    panneau.afficher("Un dossier au nom très long " * 6, "", False)
    root.update_idletasks()
    assert panneau.cadre.winfo_reqwidth() <= 520


# L'utilisateur choisit le dossier de DCS, ou par erreur Mods ou Mods\terrains
@pytest.mark.parametrize("choisi", ["", "Mods", "Mods/terrains"])
def test_demander_le_dossier(root, dcs, monkeypatch, choisi):
    monkeypatch.setattr(filedialog, "askdirectory", lambda **options: str(dcs / choisi))
    assert demander_dossier_dcs(root, "") == str(dcs)


def test_choix_annule(root, monkeypatch):
    monkeypatch.setattr(filedialog, "askdirectory", lambda **options: "")
    assert demander_dossier_dcs(root, "") == ""


# La fenêtre de choix s'ouvre sur le dossier actuel, s'il existe encore
@pytest.mark.parametrize("existe", [True, False])
def test_dossier_propose_pour_le_choix(root, tmp_path, monkeypatch, existe):
    options = {}
    monkeypatch.setattr(filedialog, "askdirectory", lambda **recues: options.update(recues) or "")
    demander_dossier_dcs(root, str(tmp_path if existe else tmp_path / "absent"))
    assert options["initialdir"] == (str(tmp_path) if existe else None)
    assert options["mustexist"]
