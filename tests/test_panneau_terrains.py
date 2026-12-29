"""Liste des terrains, totaux et boutons « tout »."""
from tkinter import ttk

import pytest
from outils import declencher, palette

from clean_kneeboard.interface import panneau_terrains
from clean_kneeboard.interface.icones import dessiner_icone
from clean_kneeboard.interface.panneau_terrains import HAUTEUR_LIGNE, LIBELLES, LIGNES_TERRAINS, PanneauTerrains
from clean_kneeboard.metier import Compteurs

COMPTEURS = {
    "A": Compteurs(presentes=1, mods=1), "B": Compteurs(retirees=1), "C": Compteurs(presentes=1, retirees=2),
    "D": Compteurs(mods=1), "E": Compteurs(erreur="accès refusé"),
}


# Panneau seul ; appels : ce qu'il a signalé
@pytest.fixture
def panneau(root):
    appels = []
    panneau = PanneauTerrains(root, lambda: palette("VFA-103 Dark"), *(
        lambda nom=nom: appels.append(nom) for nom in ("terrain", "filtre", "nettoyer", "restaurer")))
    panneau.cadre.pack()
    panneau.appels = appels
    return panneau


def test_lignes_et_totaux(panneau):
    panneau.afficher(COMPTEURS)
    lignes = {t: tuple(str(v) for v in panneau.arbre.item(t, "values")) for t in panneau.arbre.get_children()}
    assert lignes == {"A": ("1", "0", "1"), "B": ("0", "1", "0"), "C": ("1", "2", "0"), "E": ("?", "?", "?")}
    assert [label.cget("text") for label in panneau.labels_totaux.values()] == [
        "Nettoyés : 1", "D'origine : 1", "Partiels : 1", "Rien à gérer : 1", "Illisibles : 1"]


# Le total des terrains illisibles n'est affiché que s'il y en a
def test_total_des_illisibles(panneau):
    panneau.afficher(COMPTEURS)
    assert panneau.labels_totaux["illisible"].winfo_manager() == "grid"
    panneau.afficher({"A": COMPTEURS["A"]})
    assert not panneau.labels_totaux["illisible"].winfo_manager()


def test_filtre(panneau):
    panneau.case_masquer_vides.invoke()
    assert panneau.appels == ["filtre"]
    panneau.afficher(COMPTEURS)
    assert panneau.arbre.get_children() == ("A", "B", "C", "D", "E")


# Le terrain sélectionné le reste, ou à défaut le premier le devient
def test_terrain_selectionne(panneau):
    panneau.afficher(COMPTEURS)
    assert panneau.terrain() == "A"
    panneau.arbre.selection_set("C")
    panneau.afficher(COMPTEURS)
    assert panneau.terrain() == "C"
    panneau.afficher({"A": COMPTEURS["A"]})
    assert panneau.terrain() == "A"
    panneau.afficher({})
    assert panneau.terrain() == ""


# Seul un nouveau terrain est signalé
def test_choix_d_un_terrain(panneau):
    panneau.afficher(COMPTEURS)
    declencher(panneau.arbre, "<<TreeviewSelect>>")
    assert panneau.appels == []
    panneau.arbre.selection_set("B")
    declencher(panneau.arbre, "<<TreeviewSelect>>")
    assert panneau.appels == ["terrain"]


@pytest.mark.parametrize("terrain, etats", [("A", ("normal", "disabled")), ("B", ("disabled", "normal")),
                                            ("C", ("normal", "normal")), ("D", ("disabled", "disabled"))])
def test_boutons_grises(panneau, terrain, etats):
    panneau.afficher({terrain: COMPTEURS[terrain]})
    assert tuple(str(b.cget("state")) for b in (panneau.bouton_nettoyer_tout, panneau.bouton_restaurer_tout)) == etats


def test_boutons(panneau):
    panneau.afficher(COMPTEURS)
    for bouton, texte in ((panneau.bouton_nettoyer_tout, "Nettoyer tout"),
                          (panneau.bouton_restaurer_tout, "Restaurer tout")):
        assert bouton.cget("text") == texte
        bouton.invoke()
    assert panneau.appels == ["nettoyer", "restaurer"]


def test_boutons_sur_deux_tiers_de_la_colonne(panneau, root):
    root.update()
    cadre = panneau.bouton_nettoyer_tout.master
    for bouton in (panneau.bouton_nettoyer_tout, panneau.bouton_restaurer_tout):
        assert bouton.winfo_width() == pytest.approx(cadre.winfo_width() * 2 / 3, abs=2)


def test_icones_aux_couleurs_du_theme(panneau):
    panneau.afficher(COMPTEURS)
    panneau.appliquer_theme()
    for terrain in panneau.arbre.get_children():
        statut = COMPTEURS[terrain].statut
        assert str(panneau.arbre.item(terrain, "image")[0]) == str(panneau.icones[statut])
        assert str(panneau.labels_totaux[statut].cget("image")) == str(panneau.icones[statut])
    assert int(ttk.Style(panneau.arbre).lookup("Treeview", "rowheight")) == HAUTEUR_LIGNE


# Coche dans la couleur de réussite, croix dans celle des erreurs, les autres dans celle du texte
def test_couleur_de_chaque_icone(panneau, monkeypatch):
    couleurs = {}
    monkeypatch.setattr(panneau_terrains, "dessiner_icone",
                        lambda statut, rvb: couleurs.update({statut: rvb}) or dessiner_icone(statut, rvb))
    panneau.appliquer_theme()
    p = palette("VFA-103 Dark")
    attendu = {statut: p["texte"] for statut in LIBELLES} | {"nettoyé": p["succes"], "illisible": p["erreur"]}
    assert {statut: "#%02x%02x%02x" % rvb for statut, rvb in couleurs.items()} == attendu


# La liste montre au moins LIGNES_TERRAINS lignes, et s'étire
def test_hauteur_de_la_liste(panneau):
    assert int(panneau.arbre.cget("height")) == LIGNES_TERRAINS == 15
    for widget in (panneau.arbre, panneau.arbre.master):
        assert int(widget.pack_info()["expand"])
        assert widget.pack_info()["fill"] == "both"


# Le terrain sélectionné reste visible dans une liste plus longue que la fenêtre
def test_defilement_jusqu_au_terrain(panneau, monkeypatch):
    vus = []
    monkeypatch.setattr(panneau.arbre, "see", vus.append)
    panneau.afficher(COMPTEURS)
    panneau.afficher({})
    assert vus == ["A"]


def test_ascenseur_et_bulles_d_aide(panneau):
    ascenseur, = (w for w in panneau.arbre.master.winfo_children() if w.winfo_class() == "Scrollbar")
    assert "yview" in ascenseur.cget("command")
    for bouton in (panneau.bouton_nettoyer_tout, panneau.bouton_restaurer_tout):
        assert bouton.bind("<Enter>")
