"""Listes des fiches d'un terrain et leurs boutons."""
import tkinter as tk

import pytest
from outils import palette, selectionner

from clean_kneeboard.interface.panneau_cartes import LIGNES_MODS, PanneauCartes


# Panneau seul ; appels : ce qu'il a signalé
@pytest.fixture
def panneau(root):
    appels = []
    panneau = PanneauCartes(
        root, lambda: palette("VFA-103 Dark"), lambda *carte: appels.append(carte),
        *(lambda nom=nom: appels.append(nom) for nom in ("retirer", "retirer tout", "remettre", "remettre tout")))
    panneau.cadre.pack()
    panneau.appels = appels
    return panneau


def etats(panneau):
    return [str(b.cget("state")) for b in (panneau.bouton_retirer_selection, panneau.bouton_retirer_tout,
                                           panneau.bouton_remettre_selection, panneau.bouton_remettre_tout)]


def test_afficher(panneau):
    panneau.afficher("Syria", ["a", "b"], ["c"], ["d", "e", "f"])
    assert panneau.liste_presentes.get(0, tk.END) == ("a", "b")
    assert panneau.liste_retirees.get(0, tk.END) == ("c",)
    assert panneau.liste_mods.get(0, tk.END) == ("d", "e", "f")
    textes = [w.cget("text") for w in (panneau.cadre, panneau.label_presentes, panneau.label_retirees,
                                       panneau.label_mods)]
    assert textes == ["Cartes de Syria", "Cartes DCS (2)", "Retirées (1)", "Cartes des mods (3)"]
    # Les nouvelles fiches remplacent les précédentes
    panneau.afficher("", [], [], [])
    assert panneau.liste_presentes.size() == panneau.liste_retirees.size() == panneau.liste_mods.size() == 0
    assert panneau.cadre.cget("text") == "Cartes du terrain"


# Une seule liste a une sélection à la fois, et chaque fiche est signalée avec son dossier
def test_selectionner_dans_une_liste_vide_les_autres(panneau):
    panneau.afficher("A", ["a", "b"], ["c"], ["d"])
    listes = (panneau.liste_presentes, panneau.liste_retirees, panneau.liste_mods)
    for liste in listes:
        selectionner(liste, 0)
        assert [autre.curselection() for autre in listes] == [(0,) if autre is liste else () for autre in listes]
    assert panneau.appels == [("Kneeboard", "a"), ("Kneeboard_origin", "c"), ("Kneeboard", "d")]


def test_selection_multiple(panneau):
    panneau.afficher("A", ["a", "b", "c"], ["d", "e"], [])
    selectionner(panneau.liste_presentes, 0, 2)
    assert (panneau.selection_presentes(), panneau.selection_retirees()) == (["a", "c"], [])
    selectionner(panneau.liste_retirees, 0, 1)
    assert (panneau.selection_presentes(), panneau.selection_retirees()) == ([], ["d", "e"])
    assert panneau.appels == [("Kneeboard", "a"), ("Kneeboard_origin", "d")]


# Fiche désélectionnée avec Ctrl : rien à montrer, et le bouton est de nouveau grisé
def test_deselectionner(panneau):
    panneau.afficher("A", ["a"], [], [])
    selectionner(panneau.liste_presentes, 0)
    selectionner(panneau.liste_presentes)
    assert panneau.appels == [("Kneeboard", "a")]
    assert etats(panneau)[0] == "disabled"


def test_boutons_grises(panneau):
    panneau.afficher("A", [], [], ["m"])
    selectionner(panneau.liste_mods, 0)
    assert etats(panneau) == ["disabled"] * 4
    panneau.afficher("A", ["a"], ["b"], [])
    assert etats(panneau) == ["disabled", "normal", "disabled", "normal"]
    selectionner(panneau.liste_presentes, 0)
    assert etats(panneau) == ["normal", "normal", "disabled", "normal"]
    selectionner(panneau.liste_retirees, 0)
    assert etats(panneau) == ["disabled", "normal", "normal", "normal"]


def test_boutons(panneau):
    for bouton, texte in ((panneau.bouton_retirer_selection, "▼"), (panneau.bouton_retirer_tout, "▼▼"),
                          (panneau.bouton_remettre_selection, "▲"), (panneau.bouton_remettre_tout, "▲▲")):
        assert bouton.cget("text") == texte
        bouton.config(state="normal")
        bouton.invoke()
    assert panneau.appels == ["retirer", "retirer tout", "remettre", "remettre tout"]


# La sélection ne disparaît pas quand on clique ailleurs, par exemple sur un bouton
def test_la_selection_ne_depend_pas_du_presse_papiers(panneau, root):
    panneau.afficher("A", ["a"], [], [])
    selectionner(panneau.liste_presentes, 0)
    entree = tk.Entry(root)
    entree.insert(0, "texte")
    entree.selection_range(0, tk.END)
    root.update()
    assert panneau.liste_presentes.curselection() == (0,)


# La liste des cartes des mods montre 5 lignes, sans s'étirer ; les deux autres s'étirent
def test_liste_des_mods_sur_cinq_lignes(panneau):
    assert int(panneau.liste_mods.cget("height")) == LIGNES_MODS == 5
    assert not int(panneau.liste_mods.master.pack_info()["expand"])
    for liste in (panneau.liste_presentes, panneau.liste_retirees):
        assert int(liste.master.pack_info()["expand"])


def test_ascenseurs_et_bulles_d_aide(panneau):
    for liste in (panneau.liste_presentes, panneau.liste_retirees, panneau.liste_mods):
        ascenseur, = (w for w in liste.master.winfo_children() if w.winfo_class() == "Scrollbar")
        assert "yview" in ascenseur.cget("command")
    for bouton in (panneau.bouton_retirer_selection, panneau.bouton_retirer_tout,
                   panneau.bouton_remettre_selection, panneau.bouton_remettre_tout):
        assert bouton.bind("<Enter>")
