import os
import sys
import time
import tkinter as tk

import pytest

import affichage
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


@pytest.fixture
def root():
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
    assert app.label_etat_dossier.cget("text") == "✔ 2 terrains trouvés"
    assert app.dossier_valide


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
    assert app.label_etat_dossier.cget("text") == "✔ 1 terrain trouvé"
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


@pytest.mark.parametrize("version, texte", [("1.3.0", "v1.3.0"), ("dev", "version de développement")])
def test_numero_de_version(root, tmp_path, monkeypatch, version, texte):
    monkeypatch.setattr(affichage, "VERSION", version)
    app = affichage.Application(root, str(tmp_path))
    assert app.label_version.cget("text") == texte
    # En bas à droite : dans le dernier cadre de la fenêtre, à droite du message
    bas = app.label_version.master
    assert app.root.pack_slaves()[-1] == bas
    assert app.label_version.pack_info()["side"] == "right"
    assert app.label_message.master == bas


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
    assert affichage.redimensionner_apercu(image).size == (385, 770)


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


def test_tout_restaurer(creer_app, terrains):
    app = creer_app("A/Kneeboard/04_AD_Day_x.png", "A/Kneeboard_origin/a.png", "A/Kneeboard_origin/b.png",
                    terrains=["A"])
    app.restaurer_tous_les_fichiers()
    assert sorted(p.name for p in (terrains / "A/Kneeboard").iterdir()) == ["04_AD_Day_x.png", "a.png", "b.png"]
    assert "2 fichier(s) restauré(s)" in app.label_message.cget("text")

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

def ligne(app, terrain):
    item = app.arbre_terrains.item(terrain)
    return item["text"], tuple(int(v) for v in item["values"])


def test_liste_des_terrains_avec_statut_et_compteurs(creer_app):
    app = creer_app("A/Kneeboard/a.png", "A/Kneeboard/04_AD_Day_a.png",
                    "B/Kneeboard_origin/b.png", "B/Kneeboard/04_AD_Day_b.png",
                    "C/Kneeboard/c.png", "C/Kneeboard_origin/c0.png",
                    "D/Kneeboard/04_AD_Day_d.png", terrains=["A", "B", "C", "D"])
    assert choix(app) == ("A", "B", "C")
    assert ligne(app, "A") == ("●  A", (1, 0, 1))
    assert ligne(app, "B") == ("✔  B", (0, 1, 1))
    assert ligne(app, "C") == ("◐  C", (1, 1, 0))
    assert app.label_totaux.cget("text") == ("✔ Nettoyés : 1    ● D'origine : 1\n"
                                             "◐ Partiels : 1    – Rien à gérer : 1")
    app.check_terrains_vides.invoke()
    assert choix(app) == ("A", "B", "C", "D")
    assert ligne(app, "D") == ("–  D", (0, 0, 1))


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
    assert [ligne(app, t)[0][0] for t in choix(app)] == ["✔", "✔", "✔"]
    etats = etats_des_boutons(app)
    assert (etats["nettoyer_tout"], etats["restaurer_tout"]) == ("disabled", "normal")


def test_restaurer_tout(creer_app, terrains):
    app = creer_app("A/Kneeboard_origin/a.png", "B/Kneeboard_origin/b.png", "B/Kneeboard/c.png", terrains=["A", "B"])
    app.restaurer_tout()
    assert (terrains / "A/Kneeboard/a.png").exists()
    assert (terrains / "B/Kneeboard/b.png").exists()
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
