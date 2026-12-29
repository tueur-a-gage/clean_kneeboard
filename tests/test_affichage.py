import os
import re
import sys
import time
import tkinter as tk
from types import SimpleNamespace

import pytest

import affichage
import config
import metier
import themes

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


# Tk ne lit les icônes .ico que sous Windows : ailleurs, chaque test afficherait une erreur
@pytest.fixture
def root(monkeypatch):
    if sys.platform != "win32":
        monkeypatch.setattr(tk.Tk, "iconbitmap", lambda *args: None)
    fenetre = ouvrir_fenetre()
    fenetre.withdraw()
    yield fenetre
    fenetre.destroy()


# Les suppressions et restaurations se font sans demander de confirmation
@pytest.fixture(autouse=True)
def sans_confirmation(monkeypatch):
    monkeypatch.setattr(affichage.messagebox, "askyesno",
                        lambda *args, **kwargs: pytest.fail("confirmation demandée"))


# Dossier d'installation de DCS des tests, et son dossier des terrains
@pytest.fixture
def dcs(tmp_path):
    return tmp_path / "DCS World"


@pytest.fixture
def terrains(dcs):
    dossier = dcs / "Mods" / "terrains"
    dossier.mkdir(parents=True)
    return dossier


@pytest.fixture
def creer_app(root, dcs, terrains, monkeypatch):
    def creer(*fichiers, terrains=()):
        for fichier in fichiers:
            chemin = dossier_terrains / fichier
            chemin.parent.mkdir(parents=True, exist_ok=True)
            chemin.write_text(fichier)
        for terrain in terrains:
            (dossier_terrains / terrain).mkdir(exist_ok=True)
        monkeypatch.setattr(affichage, "lister_terrains", lambda base_dir: list(terrains))
        return affichage.Application(root, str(dcs))

    dossier_terrains = terrains

    return creer


def etat(app):
    return (
        app.terrain_selectionne(),
        app.listbox_fichiers_a_supprimer.get(0, tk.END),
        app.listbox_fichiers_a_restaurer.get(0, tk.END),
    )


def choix(app):
    return app.arbre_terrains.get_children()


def test_terrain_sans_sauvegarde_reste_visible(creer_app):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", "B/Kneeboard_origin/b0.png", terrains=["A", "B"])
    assert choix(app) == ("A", "B")
    assert etat(app) == ("A", ("a.png",), ())


def test_listes_du_terrain_selectionne_quand_le_filtre_en_change(creer_app):
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    assert choix(app) == ("B",)
    assert etat(app) == ("B", ("b.png",), ())

    app.check_terrains_vides.invoke()  # afficher les terrains vides
    app.choisir_terrain("A")
    assert choix(app) == ("A", "B")
    assert etat(app) == ("A", (), ())

    app.check_terrains_vides.invoke()  # les masquer à nouveau
    assert etat(app) == ("B", ("b.png",), ())


def test_la_suppression_porte_sur_les_fichiers_affiches(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", "B/Kneeboard_origin/b0.png", terrains=["A", "B"])
    app.supprimer_tous_les_fichiers()
    assert not (terrains / "A/Kneeboard/a.png").exists()
    assert (terrains / "B/Kneeboard/b.png").exists()


def test_aucun_terrain_a_afficher(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    (terrains / "A/Kneeboard/a.png").unlink()
    app.mettre_a_jour_listes()
    assert etat(app) == ("", (), ())
    assert choix(app) == ()


def test_dossier_introuvable_au_demarrage(root, tmp_path):
    app = affichage.Application(root, str(tmp_path / "absent"))
    assert etat(app) == ("", (), ())
    assert "Dossier introuvable" in app.label_message.cget("text")
    assert app.label_etat_dossier.cget("text") == "✖ Dossier introuvable"
    assert not app.dossier_valide


# Un dossier qui existe mais n'est pas une installation de DCS
def test_dossier_sans_mods_terrains(root, tmp_path):
    app = affichage.Application(root, str(tmp_path))
    assert app.label_etat_dossier.cget("text") == "✖ Mods\\terrains introuvable : ce n'est pas un dossier DCS"
    assert "Pas de dossier Mods\\terrains" in app.label_message.cget("text")
    assert not app.dossier_valide


def test_dossier_dcs_valide(creer_app, dcs, terrains):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    assert app.base_dir == str(terrains)
    assert app.label_dossier.cget("text") == str(dcs)
    assert app.label_etat_dossier.cget("text") == "✔ 2 terrains trouvés, 2 avec des cartes"
    assert app.dossier_valide


# Un terrain a des cartes s'il a des cartes de DCS, présentes ou retirées : un terrain
# qui n'a que des cartes de mods, ou aucune carte, n'en a pas
@pytest.mark.parametrize("fichiers, texte", [
    (("A/Kneeboard/a.png", "B/Kneeboard_origin/b.png", "C/Kneeboard/04_AD_Day_c.png"),
     "✔ 4 terrains trouvés, 2 avec des cartes"),
    (("C/Kneeboard/04_AD_Day_c.png",), "✔ 4 terrains trouvés, aucun avec des cartes"),
])
def test_nombre_de_terrains_avec_des_cartes(creer_app, fichiers, texte):
    app = creer_app(*fichiers, terrains=["A", "B", "C", "D"])
    assert app.label_etat_dossier.cget("text") == texte


# L'utilisateur choisit le dossier de DCS, ou par erreur Mods ou Mods\terrains :
# c'est le dossier de DCS qui est retenu et mémorisé
@pytest.mark.parametrize("choisi", ["", "Mods", "Mods/terrains"])
def test_changer_de_dossier(root, tmp_path, monkeypatch, choisi):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    installation = tmp_path / "DCS World"
    (installation / "Mods" / "terrains" / "Syria" / "Kneeboard").mkdir(parents=True)
    (installation / "Mods" / "terrains" / "Syria" / "Kneeboard" / "s.png").write_text("s")
    app = affichage.Application(root, str(tmp_path / "absent"))

    monkeypatch.setattr(affichage.filedialog, "askdirectory", lambda **kwargs: str(installation / choisi))
    app.choisir_dossier()

    assert app.dossier_dcs == str(installation)
    assert app.base_dir == str(installation / "Mods" / "terrains")
    assert app.label_dossier.cget("text") == str(installation)
    assert app.label_etat_dossier.cget("text") == "✔ 1 terrain trouvé, 1 avec des cartes"
    assert couleur(app.label_etat_dossier, "foreground") == app.palette()["succes"].lower()
    assert etat(app) == ("Syria", ("s.png",), ())
    assert affichage.charger_dossier() == str(installation)


def test_choix_de_dossier_annule(root, tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    app = affichage.Application(root, str(tmp_path / "absent"))
    monkeypatch.setattr(affichage.filedialog, "askdirectory", lambda **kwargs: "")
    app.choisir_dossier()
    assert app.dossier_dcs == str(tmp_path / "absent")
    assert not (tmp_path / "appdata").exists()


def test_dossier_sans_terrain(root, terrains, dcs):
    app = affichage.Application(root, str(dcs))
    assert "Aucun terrain dans" in app.label_message.cget("text")
    assert app.label_etat_dossier.cget("text") == "✔ 0 terrain trouvé"


def test_titre(creer_app):
    app = creer_app()
    assert app.root.title() == "Gestion des kneeboards de terrain"
    assert app.label_titre.cget("text") == "Gestion des kneeboards de terrain"


@pytest.mark.parametrize("version, texte", [("1.3.0", "by Tag, version 1.3.0"),
                                             ("dev", "by Tag, version de développement")])
def test_numero_de_version(root, tmp_path, monkeypatch, version, texte):
    monkeypatch.setattr(affichage, "VERSION", version)
    app = affichage.Application(root, str(tmp_path))
    assert app.label_version.cget("text") == texte
    # En haut à droite, sur la ligne du titre
    assert app.label_version.master == app.label_titre.master == app.root.pack_slaves()[0]
    info = app.label_version.grid_info()
    assert info["row"] == 0 and info["sticky"] == "e"
    assert info["column"] == max(w.grid_info()["column"] for w in app.label_version.master.grid_slaves())


def test_couleur_de_l_etat_du_dossier_selon_le_theme(root, tmp_path, creer_app):
    app = creer_app()
    app.appliquer_theme("VFA-103 Dark")
    assert couleur(app.label_etat_dossier, "foreground") == palette("VFA-103 Dark")["succes"]
    app.changer_dossier(str(tmp_path / "absent"))
    assert couleur(app.label_etat_dossier, "foreground") == palette("VFA-103 Dark")["erreur"]
    app.appliquer_theme("VFA-103 Light")
    assert couleur(app.label_etat_dossier, "foreground") == palette("VFA-103 Light")["erreur"]


def creer_image(chemin, taille):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    affichage.Image.new("RGB", taille, "white").save(chemin)


def test_apercu_garde_les_proportions():
    image = affichage.Image.new("RGB", (100, 200))
    assert affichage.redimensionner_apercu(image).size == (335, 670)


def test_cadre_d_apercu_garde_sa_taille(creer_app, terrains, root):
    app = creer_app("A/Kneeboard/notes.txt", terrains=["A"])
    root.update_idletasks()
    taille = (app.frame_apercu.winfo_reqwidth(), app.frame_apercu.winfo_reqheight())
    app.afficher_apercu_fichier(str(terrains / "A/Kneeboard/notes.txt"))
    root.update_idletasks()
    assert (app.frame_apercu.winfo_reqwidth(), app.frame_apercu.winfo_reqheight()) == taille


@pytest.mark.parametrize("nom", ["carte.png", "carte.PNG", "carte.jpg", "carte.jpeg"])
def test_apercu_des_formats_acceptes(creer_app, terrains, nom):
    app = creer_app(terrains=["A"])
    creer_image(terrains / "A/Kneeboard" / nom, (10, 20))
    app.afficher_apercu_fichier(str(terrains / "A/Kneeboard" / nom))
    assert app.apercu_img is not None


# Comme un clic : Tk ne livre pas <<ListboxSelect>> à une fenêtre cachée,
# on appelle donc la méthode liée à la liste
def selectionner(app, listbox, index):
    listbox.selection_clear(0, tk.END)
    listbox.selection_set(index)
    if listbox is app.listbox_fichiers_a_supprimer:
        app.on_selection_fichier_supprimer(None)
    else:
        app.on_selection_fichier_restaurer(None)


# L'aperçu montre le fichier sélectionné : une seule liste a une sélection à la fois
def test_selectionner_dans_une_liste_vide_l_autre(creer_app, terrains):
    app = creer_app(terrains=["A"])
    creer_image(terrains / "A/Kneeboard/a.png", (10, 20))
    creer_image(terrains / "A/Kneeboard_origin/o.png", (20, 10))
    app.mettre_a_jour_listes()
    gauche, droite = app.listbox_fichiers_a_supprimer, app.listbox_fichiers_a_restaurer

    selectionner(app, gauche, 0)
    assert (gauche.curselection(), droite.curselection()) == ((0,), ())
    assert app.apercu_img.width() < app.apercu_img.height()

    selectionner(app, droite, 0)
    assert (gauche.curselection(), droite.curselection()) == ((), (0,))
    assert app.apercu_img.width() > app.apercu_img.height()

    selectionner(app, gauche, 0)
    assert (gauche.curselection(), droite.curselection()) == ((0,), ())
    # Chaque aperçu remplace le précédent, au lieu de s'ajouter en dessous
    assert len(app.frame_apercu.winfo_children()) == 1
    app.mettre_a_jour_listes()
    assert app.frame_apercu.winfo_children() == [app.label_apercu]


# La sélection ne disparaît pas quand on clique ailleurs, par exemple sur un bouton
def test_la_selection_ne_depend_pas_du_presse_papiers(creer_app, root):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    selectionner(app, app.listbox_fichiers_a_supprimer, 0)
    entree = tk.Entry(root)
    entree.insert(0, "texte")
    entree.selection_range(0, tk.END)
    root.update()
    assert app.listbox_fichiers_a_supprimer.curselection() == (0,)


def test_fichier_restaure_quitte_la_liste_de_droite(creer_app, terrains):
    app = creer_app("A/Kneeboard_origin/a.png", "A/Kneeboard_origin/b.png", terrains=["A"])
    selectionner(app, app.listbox_fichiers_a_restaurer, 0)
    app.restaurer_fichier_selectionne()
    assert etat(app) == ("A", ("a.png",), ("b.png",))
    assert app.label_message.cget("text") == "1 fichier(s) restauré(s)."


def test_supprimer_la_selection(creer_app, terrains):
    app = creer_app("A/Kneeboard/04_AD_Day_x.png", "A/Kneeboard/a.png", "A/Kneeboard/b.png", "A/Kneeboard/c.png",
                    terrains=["A"])
    app.listbox_fichiers_a_supprimer.selection_set(0)
    app.listbox_fichiers_a_supprimer.selection_set(2)
    app.supprimer_selection()
    assert sorted(p.name for p in (terrains / "A/Kneeboard").iterdir()) == ["04_AD_Day_x.png", "b.png"]
    assert sorted(p.name for p in (terrains / "A/Kneeboard_origin").iterdir()) == ["a.png", "c.png"]
    assert etat(app) == ("A", ("b.png",), ("a.png", "c.png"))


def test_supprimer_la_selection_sans_selection(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.supprimer_selection()
    assert (terrains / "A/Kneeboard/a.png").exists()
    assert "Sélectionnez" in app.label_message.cget("text") and app.message_erreur


def test_tout_restaurer(creer_app, terrains):
    app = creer_app("A/Kneeboard/04_AD_Day_x.png", "A/Kneeboard_origin/a.png", "A/Kneeboard_origin/b.png",
                    terrains=["A"])
    app.restaurer_tous_les_fichiers()
    assert sorted(p.name for p in (terrains / "A/Kneeboard").iterdir()) == ["04_AD_Day_x.png", "a.png", "b.png"]
    assert "2 fichier(s) restauré(s)" in app.label_message.cget("text")
    assert etat(app) == ("A", ("a.png", "b.png"), ())


def couleur(widget, option):
    return widget.cget(option).lower()


def palette(nom):
    return affichage.THEMES[nom].palette


@pytest.mark.parametrize("nom", [nom for nom, theme in affichage.THEMES.items() if theme.palette])
def test_theme_applique_aux_widgets(creer_app, nom):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.appliquer_theme(nom)
    p = palette(nom)
    liste = app.listbox_fichiers_a_supprimer
    assert couleur(app.root, "background") == p["fond"]
    assert (couleur(liste, "background"), couleur(liste, "foreground")) == (p["surface"], p["texte"])
    assert couleur(liste, "selectbackground") == p["selection"]
    assert couleur(app.label_titre, "foreground") == p["titre"]
    assert couleur(app.button_dossier, "background") == p["bouton"]
    assert couleur(app.check_terrains_vides, "selectcolor") == p["surface"]


@pytest.mark.parametrize("nom, logo", [
    ("Windows Light", "3rd-Wing.png"),
    ("Windows Dark", "3rd-Wing.png"),
    ("VFA-103 Dark", "VFA-103.png"),
    ("VFA-103 Light", "VFA-103.png"),
    ("GCM Light", "GCM.png"),
    ("VF-31 Dark", "VF-31.png"),
])
def test_logo_selon_le_theme(creer_app, nom, logo):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.appliquer_theme(nom)
    assert app.logo_affiche == logo
    assert app.label_logo.cget("image") == str(app.logo_img)


# Un logo plus haut que large, comme celui du GCM, ne doit pas agrandir la fenêtre
@pytest.mark.parametrize("nom", list(affichage.THEMES))
def test_logo_tient_dans_son_cadre(creer_app, nom):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.appliquer_theme(nom)
    assert app.logo_img.width() <= 112
    assert app.logo_img.height() <= 112


def test_theme_applique_aux_widgets_crees_ensuite(creer_app, terrains):
    app = creer_app("A/Kneeboard/notes.txt", terrains=["A"])
    app.appliquer_theme("VFA-103 Dark")
    app.afficher_apercu_fichier(str(terrains / "A/Kneeboard/notes.txt"))
    message = app.frame_apercu.winfo_children()[0]
    assert message.cget("text") == "Seuls les fichiers PNG et JPEG sont supportés."
    assert couleur(message, "background") == palette("VFA-103 Dark")["fond"]
    app.mettre_a_jour_listes()
    assert couleur(app.label_apercu, "foreground") == palette("VFA-103 Dark")["texte"]


def test_couleurs_des_messages_selon_le_theme(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.appliquer_theme("VFA-103 Light")
    app.afficher_message("erreur", erreur=True)
    assert couleur(app.label_message, "foreground") == palette("VFA-103 Light")["erreur"]
    # Le message affiché change de couleur avec le thème
    app.appliquer_theme("VFA-103 Dark")
    assert couleur(app.label_message, "foreground") == palette("VFA-103 Dark")["erreur"]
    app.afficher_message("ok")
    assert couleur(app.label_message, "foreground") == palette("VFA-103 Dark")["succes"]


def test_retour_au_theme_windows_light(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    liste = app.listbox_fichiers_a_supprimer
    avant = (couleur(app.root, "background"), couleur(liste, "background"), couleur(app.button_dossier, "background"))
    app.appliquer_theme("VFA-103 Dark")
    app.appliquer_theme("Windows Light")
    assert (couleur(app.root, "background"), couleur(liste, "background"),
            couleur(app.button_dossier, "background")) == avant


def test_choix_du_theme_memorise(creer_app, tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.combo_themes.set("VFA-103 Dark")
    app.theme_choisi()
    assert affichage.charger_theme() == "VFA-103 Dark"
    assert app.theme == "VFA-103 Dark"


def test_theme_au_demarrage(root, tmp_path):
    app = affichage.Application(root, str(tmp_path), theme="VFA-103 Dark")
    assert app.combo_themes.get() == "VFA-103 Dark"
    assert couleur(app.root, "background") == palette("VFA-103 Dark")["fond"]


# Un thème disparu, par exemple « Pavillon noir » d'une version d'essai, donne le thème par défaut
def test_theme_inconnu_au_demarrage(root, tmp_path):
    app = affichage.Application(root, str(tmp_path), theme="Pavillon noir")
    assert app.theme == "Windows Light"
    assert app.logo_affiche == "3rd-Wing.png"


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


# --- Liste des terrains, statuts et boutons grisés ---

# Statut et compteurs d'un terrain dans la liste ; son icône est celle du statut
def ligne(app, terrain):
    item = app.arbre_terrains.item(terrain)
    statut = app.arbre_terrains.item(terrain, "tags")[0]
    assert item["text"] == f" {terrain}"
    assert str(item["image"][0]) == str(app.icones[statut])
    return statut, tuple(int(v) for v in item["values"])


def test_liste_des_terrains_avec_statut_et_compteurs(creer_app):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard/04_AD_Day_a.png",
                    "B/Kneeboard_origin/b.png", "B/Kneeboard/04_AD_Day_b.png",
                    "C/Kneeboard/c.png", "C/Kneeboard_origin/c0.png",
                    "D/Kneeboard/04_AD_Day_d.png", terrains=["A", "B", "C", "D"])
    assert choix(app) == ("A", "B", "C")
    assert ligne(app, "A") == ("d'origine", (1, 0, 1))
    assert ligne(app, "B") == ("nettoyé", (0, 1, 1))
    assert ligne(app, "C") == ("partiel", (1, 1, 0))
    textes = [label.cget("text") for label in app.labels_totaux.values() if label.winfo_manager()]
    assert textes == ["Nettoyés : 1", "D'origine : 1", "Partiels : 1", "Rien à gérer : 1"]
    app.check_terrains_vides.invoke()
    assert choix(app) == ("A", "B", "C", "D")
    assert ligne(app, "D") == ("rien à gérer", (0, 0, 1))


def test_choisir_un_terrain_affiche_ses_cartes(creer_app):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", "B/Kneeboard_origin/b0.png", terrains=["A", "B"])
    app.choisir_terrain("B")
    assert etat(app) == ("B", ("b.png",), ("b0.png",))
    assert app.frame_fiches.cget("text") == "Cartes de B"
    assert app.label_presentes.cget("text") == "Cartes DCS (1)"
    assert app.label_retirees.cget("text") == "Retirées (1)"


# Quand la liste des terrains est reconstruite (ici par la case à cocher), elle refait
# la sélection du terrain : cela ne doit pas recharger les cartes une seconde fois
def test_pas_de_rechargement_en_double(creer_app, root, monkeypatch):
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    root.update()
    appels = []
    filtrer = app.filtrer_terrains
    monkeypatch.setattr(app, "filtrer_terrains", lambda: (appels.append(1), filtrer())[1])
    app.check_terrains_vides.invoke()
    root.update()
    assert choix(app) == ("A", "B")
    assert len(appels) == 1
    assert app.terrain_selectionne() == "B"


def etats_des_boutons(app):
    boutons = ("retirer_selection", "retirer_tout", "remettre_selection", "remettre_tout",
               "nettoyer_tout", "restaurer_tout")
    return {b: str(getattr(app, f"bouton_{b}").cget("state")) for b in boutons}


def test_boutons_grises_selon_les_listes_et_la_selection(creer_app):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard_origin/b.png", terrains=["A", "B"])
    assert etats_des_boutons(app) == {
        "retirer_selection": "disabled", "retirer_tout": "normal",
        "remettre_selection": "disabled", "remettre_tout": "disabled",
        "nettoyer_tout": "normal", "restaurer_tout": "normal",
    }
    selectionner(app, app.listbox_fichiers_a_supprimer, 0)
    assert etats_des_boutons(app)["retirer_selection"] == "normal"

    app.choisir_terrain("B")
    assert etats_des_boutons(app) == {
        "retirer_selection": "disabled", "retirer_tout": "disabled",
        "remettre_selection": "disabled", "remettre_tout": "normal",
        "nettoyer_tout": "normal", "restaurer_tout": "normal",
    }
    selectionner(app, app.listbox_fichiers_a_restaurer, 0)
    assert etats_des_boutons(app)["remettre_selection"] == "normal"


def test_boutons_grises_sans_terrain(creer_app):
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", terrains=["A"])
    assert set(etats_des_boutons(app).values()) == {"disabled"}


def test_selection_videe_par_l_autre_liste_grise_son_bouton(creer_app):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard_origin/o.png", terrains=["A"])
    selectionner(app, app.listbox_fichiers_a_supprimer, 0)
    selectionner(app, app.listbox_fichiers_a_restaurer, 0)
    etats = etats_des_boutons(app)
    assert (etats["retirer_selection"], etats["remettre_selection"]) == ("disabled", "normal")


def test_nettoyer_tout(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard/04_AD_Day_a.png", "B/Kneeboard/b1.png", "B/Kneeboard/b2.png",
                    "C/Kneeboard_origin/c.png", terrains=["A", "B", "C"])
    app.nettoyer_tout()
    assert sorted(p.name for p in (terrains / "A/Kneeboard").iterdir()) == ["04_AD_Day_a.png"]
    assert sorted(p.name for p in (terrains / "B/Kneeboard_origin").iterdir()) == ["b1.png", "b2.png"]
    assert app.label_message.cget("text") == "3 fichier(s) supprimé(s) sur 2 terrain(s)."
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
    assert app.label_message.cget("text") == "2 fichier(s) restauré(s) sur 2 terrain(s)."
    etats = etats_des_boutons(app)
    assert (etats["nettoyer_tout"], etats["restaurer_tout"]) == ("normal", "disabled")


def test_nettoyer_tout_signale_un_terrain_en_echec(creer_app, monkeypatch):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    erreurs = []
    monkeypatch.setattr(affichage.messagebox, "showerror", lambda titre, texte: erreurs.append(texte))
    monkeypatch.setattr(affichage, "nettoyer_tous_les_terrains", lambda base_dir, terrains: affichage_resultat())
    app.nettoyer_tout()
    assert app.message_erreur
    assert app.label_message.cget("text") == "1 fichier(s) supprimé(s) sur 1 terrain(s). 1 échec(s)."
    assert "B : disque plein" in erreurs[0]


def affichage_resultat():
    from metier import Resultat
    return Resultat(reussis=["A/a.png"], echecs={"B": "disque plein"})


def test_info_bulle(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.appliquer_theme("VFA-103 Dark")
    bulle = affichage.InfoBulle(app.bouton_retirer_tout, "Aide", app.palette)
    bulle.montrer()
    label = bulle.fenetre.winfo_children()[0]
    assert label.cget("text") == "Aide"
    assert couleur(label, "background") == palette("VFA-103 Dark")["surface"]
    bulle.cacher()
    assert bulle.fenetre is None


@pytest.mark.parametrize("nom", [nom for nom, theme in affichage.THEMES.items() if theme.palette])
def test_bouton_grise_lisible_dans_chaque_theme(creer_app, nom):
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", terrains=["A"])
    app.check_terrains_vides.invoke()
    app.appliquer_theme(nom)
    p = palette(nom)
    gris = couleur(app.bouton_retirer_tout, "disabledforeground")
    assert gris not in (p["bouton"], p["texte_bouton"])
    assert gris == themes.melanger(p["texte_bouton"], p["bouton"])


def test_liste_des_terrains_aux_couleurs_du_theme(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.appliquer_theme("VFA-103 Dark")
    style = affichage.ttk.Style(app.root)
    assert style.lookup("Treeview", "background").lower() == palette("VFA-103 Dark")["surface"]
    assert style.lookup("Treeview.Heading", "background").lower() == palette("VFA-103 Dark")["bouton"]


# Le logo est dans un cadre de taille fixe : la fenêtre garde sa hauteur quel que soit le logo
def test_cadre_du_logo_de_taille_fixe(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    cadre = app.label_logo.master
    assert (int(cadre.cget("width")), int(cadre.cget("height"))) == affichage.TAILLE_LOGO
    assert not cadre.pack_propagate()


# Les icônes des statuts sont dessinées, plus grandes que les symboles de la police,
# dans les couleurs du thème
@pytest.mark.parametrize("statut", list(affichage.LIBELLES))
def test_icone_dessinee(statut):
    icone = affichage.dessiner_icone(statut, (255, 0, 0))
    assert icone.size == (affichage.TAILLE_ICONE, affichage.TAILLE_ICONE)
    pixels = [p for p in icone.get_flattened_data() if p[3] > 200]
    assert pixels and all(p[:3] == (255, 0, 0) for p in pixels[:5])


def test_icones_et_hauteur_des_lignes_suivent_le_theme(creer_app):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard_origin/b.png", terrains=["A", "B"])
    avant = str(app.icones["nettoyé"])
    app.appliquer_theme("VFA-103 Dark")
    assert str(app.icones["nettoyé"]) != avant
    assert ligne(app, "B")[0] == "nettoyé"
    assert str(app.labels_totaux["nettoyé"].cget("image")) == str(app.icones["nettoyé"])
    assert int(affichage.ttk.Style(app.root).lookup("Treeview", "rowheight")) == affichage.HAUTEUR_LIGNE


def test_liste_des_cartes_des_mods(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard/04_AD_Day_b.png", "A/Kneeboard/04_AD_Day_a.png",
                    "A/Kneeboard_origin/04_AD_Day_c.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    assert app.listbox_mods.get(0, tk.END) == ("04_AD_Day_a.png", "04_AD_Day_b.png")
    assert app.label_mods.cget("text") == "Cartes des mods (2)"
    app.choisir_terrain("B")
    assert app.listbox_mods.get(0, tk.END) == ()
    assert app.label_mods.cget("text") == "Cartes des mods (0)"


# Une carte d'un mod s'affiche dans l'aperçu ; les autres listes sont désélectionnées
# et aucune action ne s'applique à elle
def test_selectionner_une_carte_d_un_mod(creer_app, terrains):
    app = creer_app(terrains=["A"])
    creer_image(terrains / "A/Kneeboard/a.png", (10, 20))
    creer_image(terrains / "A/Kneeboard/04_AD_Day_m.png", (30, 10))
    app.mettre_a_jour_listes()
    selectionner(app, app.listbox_fichiers_a_supprimer, 0)
    app.listbox_mods.selection_set(0)
    app.on_selection_mod(None)
    assert app.listbox_fichiers_a_supprimer.curselection() == ()
    assert app.apercu_img.width() > app.apercu_img.height()
    assert etats_des_boutons(app)["retirer_selection"] == "disabled"


# Le dossier de DCS est en bas à droite, sous l'aperçu, sur deux lignes.
# La fenêtre des tests est masquée : la disposition se vérifie par la structure.
def test_dossier_sous_l_apercu(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    frame_dossier = app.label_dossier.master.master
    assert app.label_etat_dossier.master.master == frame_dossier
    assert app.button_dossier.master == app.label_etat_dossier.master
    assert frame_dossier.pack_slaves() == [app.label_dossier.master, app.label_etat_dossier.master]
    assert app.frame_apercu.grid_info()["column"] == frame_dossier.grid_info()["column"] == 2
    assert app.frame_apercu.grid_info()["row"] == 0 and frame_dossier.grid_info()["row"] == 1
    assert "s" in frame_dossier.grid_info()["sticky"]


# Le choix du thème est en haut, entre le titre et le numéro de version
def test_choix_du_theme_sur_la_ligne_de_la_version(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    ligne = app.combo_themes.master
    haut = app.label_version.master
    assert ligne.master == haut
    titre, theme, version = (w.grid_info() for w in (app.label_titre, ligne, app.label_version))
    assert titre["row"] == theme["row"] == version["row"] == 0
    assert titre["column"] < theme["column"] < version["column"]
    assert theme["sticky"] == "w"


# Le choix du thème commence au-dessus de la gauche de la colonne des cartes : la colonne
# du titre a la largeur qui précède les cartes, et la ligne du haut la même marge à gauche
def test_choix_du_theme_aligne_sur_la_colonne_des_cartes(creer_app, monkeypatch):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    monkeypatch.setattr(app.frame_fiches, "winfo_x", lambda: 395)
    app.aligner_theme()
    colonne = app.combo_themes.master.grid_info()["column"]
    assert int(app.frame_top.grid_columnconfigure(colonne - 1, "minsize")) == 395
    assert app.frame_top.pack_info()["padx"] == app.frame_fiches.master.pack_info()["padx"]
    assert "aligner_theme" in app.frame_fiches.bind("<Configure>")


# Un chemin long passe à la ligne : la colonne garde la largeur de l'aperçu
def test_chemin_long_n_elargit_pas_la_colonne(root, tmp_path):
    long = tmp_path / ("Un dossier au nom très long " * 6).strip()
    app = affichage.Application(root, str(long))
    root.update_idletasks()
    assert app.label_dossier.master.master.winfo_reqwidth() <= app.frame_apercu.winfo_reqwidth()


# Le logo est en bas de la colonne des terrains, qui descend jusqu'au bas de la ligne
# du dossier de DCS et du choix du thème : son bas est à leur niveau
def test_logo_au_niveau_du_dossier(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    cadre = app.label_logo.master
    colonne = cadre.master
    assert cadre.pack_info()["side"] == "bottom"
    # Centré sous les terrains
    assert cadre.pack_info()["anchor"] == "center"
    assert app.arbre_terrains.master.master.master == colonne
    info = colonne.grid_info()
    assert (info["row"], info["column"], info["rowspan"]) == (0, 0, 2)
    assert "s" in info["sticky"]


# La liste des terrains montre au moins LIGNES_TERRAINS lignes, et s'étire jusqu'au logo
def test_liste_des_terrains_jusqu_au_logo(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    assert affichage.LIGNES_TERRAINS == 15
    assert int(app.arbre_terrains.cget("height")) == 15
    cadre_terrains = app.arbre_terrains.master.master
    for widget in (app.arbre_terrains, app.arbre_terrains.master, cadre_terrains):
        assert int(widget.pack_info()["expand"])
        assert widget.pack_info()["fill"] == "both"


# La liste des cartes des mods montre 5 lignes, sans s'étirer ; les deux autres s'étirent
def test_liste_des_mods_sur_cinq_lignes(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    assert int(app.listbox_mods.cget("height")) == affichage.LIGNES_MODS == 5
    assert not int(app.listbox_mods.master.pack_info()["expand"])
    for liste in (app.listbox_fichiers_a_supprimer, app.listbox_fichiers_a_restaurer):
        assert int(liste.master.pack_info()["expand"])


def test_boutons_tout_sur_deux_tiers_de_la_colonne(creer_app, root):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    root.update()
    cadre = app.bouton_nettoyer_tout.master
    for bouton in (app.bouton_nettoyer_tout, app.bouton_restaurer_tout):
        assert bouton.winfo_width() == pytest.approx(cadre.winfo_width() * 2 / 3, abs=2)


# Un message long passe à la ligne, à la largeur de sa colonne, au lieu d'être coupé
def test_message_long_passe_a_la_ligne(creer_app, root):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.afficher_message("Un message d'erreur très long " * 20, erreur=True)
    root.update_idletasks()
    assert 0 < int(app.label_message.cget("wraplength")) <= affichage.LARGEUR_MESSAGE
    assert app.label_message.winfo_reqwidth() <= affichage.LARGEUR_MESSAGE + 10
    app.ajuster_largeur_message(SimpleNamespace(width=300))
    assert int(app.label_message.cget("wraplength")) == 296


# Fenêtre ouverte, de taille fixée : elle s'agrandit en hauteur pour un message long
def test_la_fenetre_s_agrandit_pour_un_message_long(creer_app, root, monkeypatch):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    tailles = []
    monkeypatch.setattr(root, "winfo_ismapped", lambda: 1)
    monkeypatch.setattr(root, "winfo_width", lambda: 1300)
    monkeypatch.setattr(root, "winfo_height", lambda: 200)
    monkeypatch.setattr(root, "geometry", lambda taille=None: tailles.append(taille))
    app.afficher_message("Un message d'erreur très long " * 20, erreur=True)
    assert tailles == [f"1300x{root.winfo_reqheight()}"]
    # Assez haute : la fenêtre garde sa taille
    monkeypatch.setattr(root, "winfo_height", lambda: 5000)
    app.afficher_message("Court")
    assert len(tailles) == 1


# Un terrain illisible est signalé, et les autres restent utilisables (#34)
def test_terrain_illisible(creer_app, monkeypatch):
    listdir = os.listdir

    def lister(chemin):
        if os.path.basename(os.path.dirname(str(chemin))) == "B":
            raise PermissionError("accès refusé")
        return listdir(chemin)

    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", terrains=("A", "B"))
    assert not app.labels_totaux[affichage.ILLISIBLE].winfo_manager()
    monkeypatch.setattr(affichage.os, "listdir", lister)
    app.mettre_a_jour_listes()
    assert choix(app) == ("A", "B")
    assert app.labels_totaux[affichage.ILLISIBLE].winfo_manager() == "grid"
    assert app.arbre_terrains.item("B", "values") == ("?", "?", "?")
    app.choisir_terrain("B")
    assert etat(app) == ("B", (), ())
    assert "accès refusé" in app.label_message.cget("text") and app.message_erreur
    app.choisir_terrain("A")
    assert etat(app) == ("A", ("a.png",), ())
    assert app.label_message.cget("text") == ""


# Fenêtre dont les erreurs imprévues sont signalées, et liste des messages affichés
@pytest.fixture
def erreurs(root, tmp_path, monkeypatch):
    messages = []
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setattr(affichage.messagebox, "showerror", lambda titre, texte, **options: messages.append(texte))
    root.report_callback_exception = affichage.SignalerErreur(root)
    return messages


def lire_journal():
    with open(affichage.chemin_journal(), encoding="utf-8") as f:
        return f.read()


# L'exe n'a pas de console : une erreur imprévue doit être affichée et journalisée (#37)
def test_erreur_imprevue_affichee_et_journalisee(root, erreurs, monkeypatch):
    monkeypatch.setattr(affichage.sys, "stderr", None)
    tk.Button(root, command=lambda: 1 / 0).invoke()  # appel direct par Tcl, comme un clic
    assert len(erreurs) == 1
    assert "ZeroDivisionError" in erreurs[0] and affichage.chemin_journal() in erreurs[0]
    assert "Traceback" in lire_journal()


def test_erreur_affichee_meme_sans_journal(root, erreurs, monkeypatch):
    def journaliser(texte):
        raise OSError("disque plein")

    monkeypatch.setattr(affichage, "journaliser", journaliser)
    tk.Button(root, command=lambda: 1 / 0).invoke()
    assert "ZeroDivisionError" in erreurs[0] and "disque plein" in erreurs[0]


# Une erreur répétée pendant que le message est ouvert n'en ouvre pas d'autres
def test_un_seul_message_d_erreur_a_la_fois(root, erreurs, monkeypatch):
    bouton = tk.Button(root, command=lambda: 1 / 0)

    def afficher(titre, texte, **options):
        erreurs.append(texte)
        if len(erreurs) < 5:
            bouton.invoke()

    monkeypatch.setattr(affichage.messagebox, "showerror", afficher)
    bouton.invoke()
    assert len(erreurs) == 1
    assert len(re.findall(r"^\d{4}-\d\d-\d\d ", lire_journal(), re.MULTILINE)) == 2
    bouton.invoke()
    assert len(erreurs) == 2


# À la fermeture, la ligne du haut est détruite avant la colonne des cartes
def test_aligner_le_theme_pendant_la_fermeture(creer_app):
    app = creer_app("A/Kneeboard/a.png", terrains=("A",))
    app.frame_top.destroy()
    app.aligner_theme()


# Les sauvegardes périmées supprimées par une restauration sont annoncées (#36)
def test_message_des_sauvegardes_perimees(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard_origin/a.png", "A/Kneeboard_origin/b.png", terrains=("A",))
    app.restaurer_tous_les_fichiers()
    assert app.label_message.cget("text") == "1 fichier(s) restauré(s). 1 sauvegarde(s) périmée(s) supprimée(s)."
    assert (terrains / "A/Kneeboard/a.png").read_text() == "A/Kneeboard/a.png"
    assert not (terrains / "A/Kneeboard_origin").exists()


# DCS introuvable : l'application ne cherche pas dans son propre dossier, et le signale (#40)
def test_aucun_dossier_de_dcs(root, tmp_path, monkeypatch):
    (tmp_path / "Mods" / "terrains" / "A").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    app = affichage.Application(root, "")
    assert app.base_dir == "" and app.terrains == []
    assert app.label_etat_dossier.cget("text") == "✖ Aucun dossier choisi"
    assert "non trouvé" in app.label_message.cget("text") and app.message_erreur
    assert set(etats_des_boutons(app).values()) == {"disabled"}


# À l'ouverture, l'erreur n'est affichée que si aucun dossier n'est connu, puis le dossier est demandé
@pytest.mark.parametrize("connu, attendu", [(False, ["erreur", "choix"]), (True, ["choix"])])
def test_demander_le_dossier_a_l_ouverture(root, tmp_path, monkeypatch, connu, attendu):
    appels = []
    monkeypatch.setattr(affichage.messagebox, "showerror", lambda *args, **options: appels.append("erreur"))
    monkeypatch.setattr(affichage.filedialog, "askdirectory", lambda **options: appels.append("choix") or "")
    app = affichage.Application(root, str(tmp_path / "absent") if connu else "")
    app.demander_dossier()
    assert appels == attendu


# Sans mod défini, la zone des messages le signale, sans fenêtre ni blocage (#39)
def test_pas_de_mods_configures(root, dcs, terrains, monkeypatch):
    monkeypatch.setattr(affichage.messagebox, "showerror", lambda *args, **options: pytest.fail("fenêtre ouverte"))
    for terrain in ("A", "B"):
        (terrains / terrain / "Kneeboard").mkdir(parents=True)
        (terrains / terrain / "Kneeboard" / "a.png").write_text("a")
    app = affichage.Application(root, str(dcs), erreur_config="Pas de mods configurés")
    assert app.label_message.cget("text") == "Pas de mods configurés" and app.message_erreur
    # Le résultat d'une action le remplace, puis il revient
    app.supprimer_tous_les_fichiers()
    assert app.label_message.cget("text") == "1 fichier(s) supprimé(s)."
    app.choisir_terrain("B")
    assert app.label_message.cget("text") == "Pas de mods configurés"
    assert etats_des_boutons(app)["nettoyer_tout"] == "normal"


# L'application s'ouvre même si son icône est illisible : seul ce test le signalerait
@pytest.mark.skipif(sys.platform != "win32", reason="icônes .ico de Windows")
def test_windows_lit_l_icone(root):
    root.iconbitmap(os.path.join(os.path.dirname(affichage.__file__), "icone.ico"))


# Chaque bouton lance son action, et pas celle d'un autre
@pytest.mark.parametrize("bouton, texte, action", [
    ("bouton_retirer_selection", "▼", "supprimer_selection"),
    ("bouton_retirer_tout", "▼▼", "supprimer_tous_les_fichiers"),
    ("bouton_remettre_selection", "▲", "restaurer_fichier_selectionne"),
    ("bouton_remettre_tout", "▲▲", "restaurer_tous_les_fichiers"),
    ("bouton_nettoyer_tout", "Nettoyer tout", "nettoyer_tout"),
    ("bouton_restaurer_tout", "Restaurer tout", "restaurer_tout"),
    ("button_dossier", "Changer de dossier…", "choisir_dossier"),
])
def test_chaque_bouton_lance_son_action(creer_app, monkeypatch, bouton, texte, action):
    appels = []
    monkeypatch.setattr(affichage.Application, action, lambda app: appels.append(action))
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    widget = getattr(app, bouton)
    widget.config(state="normal")
    widget.invoke()
    assert widget.cget("text") == texte
    assert appels == [action]


# Tk ne livre pas ces événements à une fenêtre cachée : seul le lien est vérifié
@pytest.mark.parametrize("widget, evenement, methode", [
    ("arbre_terrains", "<<TreeviewSelect>>", "terrain_choisi"),
    ("listbox_fichiers_a_supprimer", "<<ListboxSelect>>", "on_selection_fichier_supprimer"),
    ("listbox_fichiers_a_restaurer", "<<ListboxSelect>>", "on_selection_fichier_restaurer"),
    ("listbox_mods", "<<ListboxSelect>>", "on_selection_mod"),
    ("combo_themes", "<<ComboboxSelected>>", "theme_choisi"),
    ("bouton_nettoyer_tout", "<Enter>", "programmer"),
    ("bouton_nettoyer_tout", "<Leave>", "cacher"),
    ("bouton_nettoyer_tout", "<ButtonPress>", "cacher"),
])
def test_evenements_relies(creer_app, widget, evenement, methode):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    assert methode in getattr(app, widget).bind(evenement)


# La bulle ne s'ouvre pas si le pointeur est reparti avant la fin du délai
def test_info_bulle_programmee_puis_annulee(creer_app, root, monkeypatch):
    monkeypatch.setattr(affichage.InfoBulle, "DELAI", 1)
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    bulle = affichage.InfoBulle(app.bouton_retirer_tout, "Aide", app.palette)

    def attendre():
        time.sleep(0.05)
        root.update()

    bulle.programmer()
    bulle.cacher()
    attendre()
    assert bulle.fenetre is None
    bulle.programmer()
    attendre()
    fenetre = bulle.fenetre
    assert fenetre.winfo_exists()
    bulle.cacher()
    assert not fenetre.winfo_exists()


# Une sauvegarde impossible annule tout : l'utilisateur en est prévenu, les cartes restent
def test_suppression_annulee_signalee(creer_app, terrains, erreurs, monkeypatch):
    def copie(src, dest):
        raise OSError("disque plein")

    monkeypatch.setattr(affichage.messagebox, "showerror", lambda titre, texte: erreurs.append(texte))
    monkeypatch.setattr(metier.shutil, "copy2", copie)
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.supprimer_tous_les_fichiers()
    assert (terrains / "A/Kneeboard/a.png").exists()
    assert etat(app) == ("A", ("a.png",), ())
    assert app.label_message.cget("text") == "Suppression annulée, aucun fichier supprimé." and app.message_erreur
    assert len(erreurs) == 1 and "disque plein" in erreurs[0]


# Cartes retirées ou remises par un autre programme depuis l'affichage des listes
@pytest.mark.parametrize("dossier, action, message", [
    ("Kneeboard", "supprimer_tous_les_fichiers", "Aucun fichier à supprimer pour A."),
    ("Kneeboard_origin", "restaurer_tous_les_fichiers", "Aucun fichier à restaurer pour A."),
])
def test_plus_rien_a_faire_pour_le_terrain(creer_app, terrains, dossier, action, message):
    app = creer_app(f"A/{dossier}/a.png", terrains=["A"])
    (terrains / "A" / dossier / "a.png").unlink()
    getattr(app, action)()
    assert app.label_message.cget("text") == message


def test_carte_selectionnee_disparue(creer_app, terrains):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard/b.png", terrains=["A"])
    selectionner(app, app.listbox_fichiers_a_supprimer, 0)
    (terrains / "A/Kneeboard/a.png").unlink()
    app.supprimer_selection()
    assert etat(app) == ("A", ("b.png",), ())
    assert (terrains / "A/Kneeboard/b.png").exists()


# Au plus dix échecs détaillés, puis leur nombre
@pytest.mark.parametrize("nombre, suite", [(10, ""), (12, "... et 2 autre(s)")])
def test_detail_des_echecs_limite(creer_app, monkeypatch, nombre, suite):
    textes = []
    monkeypatch.setattr(affichage.messagebox, "showerror", lambda titre, texte: textes.append(texte))
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.afficher_resultat(metier.Resultat(echecs={f"{i}.png": "accès refusé" for i in range(nombre)}), "supprimé(s)")
    assert textes[0].count("accès refusé") == 10
    assert textes[0].endswith(suite or "9.png : accès refusé")
    assert app.label_message.cget("text") == f"0 fichier(s) supprimé(s). {nombre} échec(s)."


def test_terrains_tous_masques(creer_app):
    app = creer_app("A/Kneeboard/04_AD_Day_a.png", terrains=["A"])
    assert "décochez « Masquer les terrains sans rien à gérer »" in app.label_message.cget("text")


# La fenêtre de choix s'ouvre sur le dossier actuel, s'il existe encore
@pytest.mark.parametrize("existe", [True, False])
def test_dossier_propose_pour_le_choix(root, tmp_path, monkeypatch, existe):
    dossier = tmp_path if existe else tmp_path / "absent"
    options = {}
    monkeypatch.setattr(affichage.filedialog, "askdirectory", lambda **recues: options.update(recues) or "")
    affichage.Application(root, str(dossier)).choisir_dossier()
    assert options["initialdir"] == (str(tmp_path) if existe else None)
    assert options["mustexist"]


def refuser(*args):
    raise OSError("disque plein")


# Le dossier choisi sert quand même, et l'utilisateur est prévenu
def test_dossier_non_memorise(root, tmp_path, monkeypatch):
    avertissements = []
    monkeypatch.setattr(affichage, "enregistrer_dossier", refuser)
    monkeypatch.setattr(affichage.messagebox, "showwarning", lambda titre, texte: avertissements.append(texte))
    monkeypatch.setattr(affichage.filedialog, "askdirectory", lambda **options: str(tmp_path))
    app = affichage.Application(root, "")
    app.choisir_dossier()
    assert app.dossier_dcs == str(tmp_path)
    assert len(avertissements) == 1 and "disque plein" in avertissements[0]


def test_theme_non_memorise(creer_app, monkeypatch):
    monkeypatch.setattr(affichage, "enregistrer_theme", refuser)
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    app.combo_themes.set("VFA-103 Dark")
    app.theme_choisi()
    assert app.theme == "VFA-103 Dark"
    assert "disque plein" in app.label_message.cget("text") and app.message_erreur


# Une image abîmée n'empêche ni d'ouvrir l'application ni de voir les autres cartes
def test_images_illisibles(creer_app, terrains, root, monkeypatch, capsys):
    def icone(*args):
        raise tk.TclError("icône illisible")

    monkeypatch.setattr(tk.Tk, "iconbitmap", icone)
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])  # du texte, pas une image
    app.afficher_logo("absent.png")
    assert app.label_logo.cget("image") == ""
    app.afficher_apercu_fichier(str(terrains / "A/Kneeboard/a.png"))
    assert app.frame_apercu.winfo_children()[0].cget("text").startswith("Erreur : ")
    sortie = capsys.readouterr().out
    assert "icône illisible" in sortie and "absent.png" in sortie


# --- Lancement de l'application ---

# Lance l'application et laisse passer un instant ; renvoie ce qui a été observé
@pytest.fixture
def lancer(root, tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setattr(config, "detecter_dossier_dcs", lambda: "")
    vu = SimpleNamespace(demandes=0, fichier=tmp_path / "appdata" / "CleanKneeboard" / "config.json")
    creer = affichage.Application.__init__

    def __init__(app, *args, **options):
        creer(app, *args, **options)
        vu.app = app

    def demander(app):
        vu.demandes += 1

    def mainloop():
        fin = time.monotonic() + 0.4
        while time.monotonic() < fin:
            root.update()
            time.sleep(0.02)
        vu.signaler = root.report_callback_exception
        vu.theme, vu.dossier = vu.app.theme, vu.app.dossier_dcs
        vu.message = vu.app.label_message.cget("text")

    monkeypatch.setattr(affichage.Application, "__init__", __init__)
    monkeypatch.setattr(affichage.Application, "demander_dossier", demander)
    # Tk n'accepte pas les images dans une seconde fenêtre principale : celle des tests est utilisée
    monkeypatch.setattr(tk, "Tk", lambda: root)
    monkeypatch.setattr(root, "mainloop", mainloop)

    def executer(**contenu):
        if contenu:
            config.ecrire_config(contenu)
        affichage.lancer()
        return vu

    return executer


# Premier lancement : config.json est créé et le dossier est demandé
def test_premier_lancement(lancer):
    vu = lancer()
    assert '"prefixes_conserves": []' in vu.fichier.read_text(encoding="utf-8")
    assert (vu.theme, vu.dossier, vu.demandes) == ("Windows Light", "", 1)
    assert isinstance(vu.signaler, affichage.SignalerErreur)


# Les réglages sont appliqués avant l'ouverture : sans cela, les cartes des mods seraient retirées
def test_lancement_avec_une_configuration(lancer, dcs, terrains):
    (terrains / "A" / "Kneeboard").mkdir(parents=True)
    for nom in ("MOD_a.png", "04_AD_Day_a.png"):
        (terrains / "A" / "Kneeboard" / nom).write_text(nom)
    vu = lancer(dossier_dcs=str(dcs), theme="VFA-103 Dark", prefixes_conserves=["MOD_"])
    assert (vu.theme, vu.dossier, vu.demandes, vu.message) == ("VFA-103 Dark", str(dcs), 0, "")
    assert metier.lister_fichiers_a_supprimer(str(terrains), "A") == ["04_AD_Day_a.png"]


def test_lancement_sans_mod_defini(lancer, dcs, terrains):
    (terrains / "A" / "Kneeboard").mkdir(parents=True)
    (terrains / "A" / "Kneeboard" / "a.png").write_text("a")
    assert lancer(dossier_dcs=str(dcs)).message == "Pas de mods configurés"


# config.json ne peut pas être écrit : l'application s'ouvre quand même
def test_lancement_sans_pouvoir_ecrire_la_configuration(lancer, monkeypatch, capsys):
    monkeypatch.setattr(affichage, "completer_config", refuser)
    assert lancer().demandes == 1
    assert "disque plein" in capsys.readouterr().out


# Le dossier Mods\terrains existe, mais ne peut pas être lu
@pytest.fixture
def terrains_illisibles(terrains, monkeypatch):
    listdir = os.listdir

    def lister(chemin):
        if str(chemin) == str(terrains):
            raise PermissionError("accès refusé")
        return listdir(chemin)

    monkeypatch.setattr(metier.os, "listdir", lister)


def verifier_dossier_illisible(app):
    assert app.terrains == [] and etat(app) == ("", (), ())
    assert app.label_etat_dossier.cget("text") == "✖ Mods\\terrains ne peut pas être lu"
    assert not app.dossier_valide
    message = app.label_message.cget("text")
    assert "accès refusé" in message and "Changer de dossier…" in message and app.message_erreur
    assert set(etats_des_boutons(app).values()) == {"disabled"}


# L'application s'ouvre quand même, pour pouvoir choisir un autre dossier (#63)
def test_dossier_des_terrains_illisible_au_demarrage(root, dcs, terrains_illisibles, tmp_path, monkeypatch):
    app = affichage.Application(root, str(dcs))
    verifier_dossier_illisible(app)
    autre = tmp_path / "autre"
    (autre / "Mods" / "terrains" / "Syria" / "Kneeboard").mkdir(parents=True)
    (autre / "Mods" / "terrains" / "Syria" / "Kneeboard" / "s.png").write_text("s")
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setattr(affichage.filedialog, "askdirectory", lambda **options: str(autre))
    app.button_dossier.invoke()
    assert etat(app) == ("Syria", ("s.png",), ()) and app.dossier_valide


# Un dossier illisible choisi ensuite ne laisse pas les terrains du précédent à l'écran (#63)
def test_choisir_un_dossier_des_terrains_illisible(root, dcs, terrains_illisibles, tmp_path):
    autre = tmp_path / "autre"
    (autre / "Mods" / "terrains" / "Syria" / "Kneeboard").mkdir(parents=True)
    (autre / "Mods" / "terrains" / "Syria" / "Kneeboard" / "s.png").write_text("s")
    app = affichage.Application(root, str(autre))
    assert etat(app)[0] == "Syria"
    app.changer_dossier(str(dcs))
    verifier_dossier_illisible(app)
