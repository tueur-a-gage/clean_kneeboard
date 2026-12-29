"""Fonctions communes aux tests de l'interface."""
import os
import re
import sys
import time
import tkinter as tk

import pytest
from PIL import Image

from clean_kneeboard.interface.themes import THEMES

ESSAIS_FENETRE = 3


# Ouvre la fenêtre Tk des tests. Sans affichage (Linux sans serveur graphique),
# les tests de l'interface sont ignorés. Sous Windows et dans GitHub Actions, il y a
# toujours un affichage : une erreur de Tk y est réessayée, puis fait échouer le test,
# pour qu'un test ne disparaisse pas sans bruit.
def ouvrir_fenetre():
    affichage_attendu = sys.platform == "win32" or bool(os.environ.get("CI"))
    essais = ESSAIS_FENETRE if affichage_attendu else 1
    for essai in range(1, essais + 1):
        try:
            return tk.Tk()
        except tk.TclError as e:
            erreur = e
            if essai < essais:
                time.sleep(1)
    if affichage_attendu:
        pytest.fail(f"Tk n'a pas pu ouvrir de fenêtre : {erreur}")
    pytest.skip(f"Pas d'affichage disponible : {erreur}")


# Lance ce qui est relié à l'événement, comme Tk le ferait : il ne livre pas les événements
# <<ListboxSelect>>, <<TreeviewSelect>>… à une fenêtre cachée, comme celle des tests
def declencher(widget, evenement):
    script = widget.bind(evenement)
    assert script, f"{evenement} n'est relié à rien"
    widget.tk.eval(re.sub(r"%(.)", lambda m: str(widget) if m[1] == "W" else "0", script))


# Comme un clic dans une liste
def selectionner(liste, *lignes):
    liste.selection_clear(0, tk.END)
    for numero in lignes:
        liste.selection_set(numero)
    declencher(liste, "<<ListboxSelect>>")


def choisir_terrain(app, terrain):
    app.panneau_terrains.arbre.selection_set(terrain)
    declencher(app.panneau_terrains.arbre, "<<TreeviewSelect>>")


def choisir_theme(app, nom):
    app.entete.combo_themes.set(nom)
    declencher(app.entete.combo_themes, "<<ComboboxSelected>>")


# Terrain sélectionné, fiches présentes et fiches retirées
def etat(app):
    return (
        app.panneau_terrains.terrain(),
        app.panneau_cartes.liste_presentes.get(0, tk.END),
        app.panneau_cartes.liste_retirees.get(0, tk.END),
    )


# Terrains proposés dans la liste
def choix(app):
    return app.panneau_terrains.arbre.get_children()


# Statut et compteurs d'un terrain dans la liste ; son icône est celle du statut
def ligne(app, terrain):
    item = app.panneau_terrains.arbre.item(terrain)
    statut = app.panneau_terrains.arbre.item(terrain, "tags")[0]
    assert item["text"] == f" {terrain}"
    assert str(item["image"][0]) == str(app.panneau_terrains.icones[statut])
    return statut, tuple(int(v) for v in item["values"])


def etats_des_boutons(app):
    cartes, terrains = app.panneau_cartes, app.panneau_terrains
    boutons = {
        "retirer_selection": cartes.bouton_retirer_selection, "retirer_tout": cartes.bouton_retirer_tout,
        "remettre_selection": cartes.bouton_remettre_selection, "remettre_tout": cartes.bouton_remettre_tout,
        "nettoyer_tout": terrains.bouton_nettoyer_tout, "restaurer_tout": terrains.bouton_restaurer_tout,
    }
    return {nom: str(bouton.cget("state")) for nom, bouton in boutons.items()}


def creer_image(chemin, taille):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", taille, "white").save(chemin)


def couleur(widget, option):
    return widget.cget(option).lower()


def palette(nom):
    return THEMES[nom].palette


# Remplace une écriture sur le disque qui échoue
def refuser(*args):
    raise OSError("disque plein")
