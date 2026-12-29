"""Actions sur les fiches, de la sélection au résultat affiché."""
from tkinter import messagebox

import pytest
from outils import choix, etat, etats_des_boutons, ligne, refuser, selectionner

from clean_kneeboard import metier
from clean_kneeboard.interface import application
from clean_kneeboard.interface.application import Application
from clean_kneeboard.metier import Resultat


def test_la_suppression_porte_sur_les_fichiers_affiches(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", "B/Kneeboard_origin/b0.png", terrains=["A", "B"])
    app.supprimer_tous_les_fichiers()
    assert not (terrains / "A/Kneeboard/a.png").exists()
    assert (terrains / "B/Kneeboard/b.png").exists()


def test_fichier_restaure_quitte_la_liste_de_droite(creer_app, terrains):
    app = creer_app("A/Kneeboard_origin/a.png", "A/Kneeboard_origin/b.png", terrains=["A"])
    selectionner(app.panneau_cartes.liste_retirees, 0)
    app.restaurer_selection()
    assert etat(app) == ("A", ("a.png",), ("b.png",))
    assert app.messages.label.cget("text") == "1 fichier(s) restauré(s)."


def test_supprimer_la_selection(creer_app, terrains):
    app = creer_app("A/Kneeboard/04_AD_Day_x.png", "A/Kneeboard/a.png", "A/Kneeboard/b.png", "A/Kneeboard/c.png",
                    terrains=["A"])
    app.panneau_cartes.liste_presentes.selection_set(0)
    app.panneau_cartes.liste_presentes.selection_set(2)
    app.supprimer_selection()
    assert sorted(p.name for p in (terrains / "A/Kneeboard").iterdir()) == ["04_AD_Day_x.png", "b.png"]
    assert sorted(p.name for p in (terrains / "A/Kneeboard_origin").iterdir()) == ["a.png", "c.png"]
    assert etat(app) == ("A", ("b.png",), ("a.png", "c.png"))


def test_supprimer_la_selection_sans_selection(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.supprimer_selection()
    assert (terrains / "A/Kneeboard/a.png").exists()
    assert "Sélectionnez" in app.messages.label.cget("text") and app.messages.erreur


def test_tout_restaurer(creer_app, terrains):
    app = creer_app("A/Kneeboard/04_AD_Day_x.png", "A/Kneeboard_origin/a.png", "A/Kneeboard_origin/b.png",
                    terrains=["A"])
    app.restaurer_tous_les_fichiers()
    assert sorted(p.name for p in (terrains / "A/Kneeboard").iterdir()) == ["04_AD_Day_x.png", "a.png", "b.png"]
    assert "2 fichier(s) restauré(s)" in app.messages.label.cget("text")
    assert etat(app) == ("A", ("a.png", "b.png"), ())


def test_nettoyer_tout(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard/04_AD_Day_a.png", "B/Kneeboard/b1.png", "B/Kneeboard/b2.png",
                    "C/Kneeboard_origin/c.png", terrains=["A", "B", "C"])
    app.nettoyer_tout()
    assert sorted(p.name for p in (terrains / "A/Kneeboard").iterdir()) == ["04_AD_Day_a.png"]
    assert sorted(p.name for p in (terrains / "B/Kneeboard_origin").iterdir()) == ["b1.png", "b2.png"]
    assert app.messages.label.cget("text") == "3 fichier(s) supprimé(s) sur 2 terrain(s)."
    assert [ligne(app, t)[0] for t in choix(app)] == ["nettoyé", "nettoyé", "nettoyé"]
    etats = etats_des_boutons(app)
    assert (etats["nettoyer_tout"], etats["restaurer_tout"]) == ("disabled", "normal")


def test_restaurer_tout(creer_app, terrains):
    app = creer_app("A/Kneeboard_origin/a.png", "B/Kneeboard_origin/b.png", "B/Kneeboard/c.png", terrains=["A", "B"])
    app.restaurer_tout()
    assert (terrains / "A/Kneeboard/a.png").exists()
    assert (terrains / "B/Kneeboard/b.png").exists()
    # Les cartes sont déplacées : les dossiers de sauvegarde vides sont supprimés
    assert not (terrains / "A/Kneeboard_origin").exists()
    assert not (terrains / "B/Kneeboard_origin").exists()
    assert app.messages.label.cget("text") == "2 fichier(s) restauré(s) sur 2 terrain(s)."
    etats = etats_des_boutons(app)
    assert (etats["nettoyer_tout"], etats["restaurer_tout"]) == ("normal", "disabled")


def test_nettoyer_tout_signale_un_terrain_en_echec(creer_app, monkeypatch):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    erreurs = []
    monkeypatch.setattr(messagebox, "showerror", lambda titre, texte: erreurs.append(texte))
    monkeypatch.setattr(application, "nettoyer_tous_les_terrains", lambda base_dir, terrains:
                        Resultat(reussis=["A/a.png"], echecs={"B": "disque plein"}))
    app.nettoyer_tout()
    assert app.messages.erreur
    assert app.messages.label.cget("text") == "1 fichier(s) supprimé(s) sur 1 terrain(s). 1 échec(s)."
    assert "B : disque plein" in erreurs[0]


# Les sauvegardes périmées supprimées par une restauration sont annoncées (#36)
def test_message_des_sauvegardes_perimees(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard_origin/a.png", "A/Kneeboard_origin/b.png", terrains=("A",))
    app.restaurer_tous_les_fichiers()
    assert app.messages.label.cget("text") == "1 fichier(s) restauré(s). 1 sauvegarde(s) périmée(s) supprimée(s)."
    assert (terrains / "A/Kneeboard/a.png").read_text() == "A/Kneeboard/a.png"
    assert not (terrains / "A/Kneeboard_origin").exists()


# Chaque bouton lance son action, et pas celle d'un autre
@pytest.mark.parametrize("panneau, bouton, action", [
    ("panneau_cartes", "bouton_retirer_selection", "supprimer_selection"),
    ("panneau_cartes", "bouton_retirer_tout", "supprimer_tous_les_fichiers"),
    ("panneau_cartes", "bouton_remettre_selection", "restaurer_selection"),
    ("panneau_cartes", "bouton_remettre_tout", "restaurer_tous_les_fichiers"),
    ("panneau_terrains", "bouton_nettoyer_tout", "nettoyer_tout"),
    ("panneau_terrains", "bouton_restaurer_tout", "restaurer_tout"),
    ("panneau_dossier", "bouton_dossier", "choisir_dossier"),
])
def test_chaque_bouton_lance_son_action(creer_app, monkeypatch, panneau, bouton, action):
    appels = []
    monkeypatch.setattr(Application, action, lambda app: appels.append(action))
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    widget = getattr(getattr(app, panneau), bouton)
    widget.config(state="normal")
    widget.invoke()
    assert appels == [action]


# Une sauvegarde impossible annule tout : l'utilisateur en est prévenu, les cartes restent
def test_suppression_annulee_signalee(creer_app, terrains, monkeypatch):
    erreurs = []
    monkeypatch.setattr(messagebox, "showerror", lambda titre, texte: erreurs.append(texte))
    monkeypatch.setattr(metier.shutil, "copy2", refuser)
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.supprimer_tous_les_fichiers()
    assert (terrains / "A/Kneeboard/a.png").exists()
    assert etat(app) == ("A", ("a.png",), ())
    assert app.messages.label.cget("text") == "Suppression annulée, aucun fichier supprimé." and app.messages.erreur
    assert len(erreurs) == 1 and "disque plein" in erreurs[0]


# Les échecs sont annoncés dans la zone des messages, et détaillés dans une fenêtre
def test_echecs_detailles(creer_app, monkeypatch):
    textes = []
    monkeypatch.setattr(messagebox, "showerror", lambda titre, texte: textes.append(texte))
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.afficher_resultat(Resultat(echecs={"a.png": "accès refusé"}), "supprimé(s)")
    assert app.messages.label.cget("text") == "0 fichier(s) supprimé(s). 1 échec(s)." and app.messages.erreur
    assert textes == ["0 fichier(s) supprimé(s). 1 échec(s).\n\na.png : accès refusé"]


# Cartes retirées ou remises par un autre programme depuis l'affichage des listes
@pytest.mark.parametrize("dossier, action, message", [
    ("Kneeboard", "supprimer_tous_les_fichiers", "Aucun fichier à supprimer pour A."),
    ("Kneeboard_origin", "restaurer_tous_les_fichiers", "Aucun fichier à restaurer pour A."),
])
def test_plus_rien_a_faire_pour_le_terrain(creer_app, terrains, dossier, action, message):
    app = creer_app(f"A/{dossier}/a.png", terrains=["A"])
    (terrains / "A" / dossier / "a.png").unlink()
    getattr(app, action)()
    assert app.messages.label.cget("text") == message


def test_carte_selectionnee_disparue(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard/b.png", terrains=["A"])
    selectionner(app.panneau_cartes.liste_presentes, 0)
    (terrains / "A/Kneeboard/a.png").unlink()
    app.supprimer_selection()
    assert etat(app) == ("A", ("b.png",), ())
    assert (terrains / "A/Kneeboard/b.png").exists()


# Les boutons sont grisés, mais une action lancée quand même ne doit toucher à rien
@pytest.mark.parametrize("action", ["supprimer_tous_les_fichiers", "supprimer_selection",
                                    "restaurer_tous_les_fichiers", "restaurer_selection"])
def test_action_sans_terrain(creer_app, terrains, action):
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", terrains=["A"])
    getattr(app, action)()
    assert [p.name for p in terrains.rglob("*.png")] == ["04_AD_Day_a.png"]
