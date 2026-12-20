import tkinter as tk

import pytest

import affichage


@pytest.fixture
def root():
    try:
        fenetre = tk.Tk()
    except tk.TclError as e:
        pytest.skip(f"Pas d'affichage disponible : {e}")
    fenetre.withdraw()
    yield fenetre
    fenetre.destroy()


@pytest.fixture
def creer_app(root, tmp_path, monkeypatch):
    def creer(*fichiers, terrains):
        for fichier in fichiers:
            chemin = tmp_path / fichier
            chemin.parent.mkdir(parents=True, exist_ok=True)
            chemin.write_text(fichier)
        for terrain in terrains:
            (tmp_path / terrain).mkdir(exist_ok=True)
        monkeypatch.setattr(affichage, "lister_terrains", lambda base_dir: list(terrains))
        return affichage.Application(root, str(tmp_path))

    return creer


def etat(app):
    return (
        app.combo_terrains.get(),
        app.listbox_fichiers_a_supprimer.get(0, tk.END),
        app.listbox_fichiers_a_restaurer.get(0, tk.END),
    )


def choix(app):
    return app.combo_terrains.tk.splitlist(app.combo_terrains["values"])


def test_terrain_sans_sauvegarde_reste_visible(creer_app):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", "B/Kneeboard_origin/b0.png", terrains=["A", "B"])
    assert choix(app) == ("A", "B")
    assert etat(app) == ("A", ("a.png",), ())


def test_listes_du_terrain_selectionne_quand_le_filtre_en_change(creer_app):
    app = creer_app("A/Kneeboard/04_AD_a.png", "B/Kneeboard/b.png", terrains=["A", "B"])
    assert choix(app) == ("B",)
    assert etat(app) == ("B", ("b.png",), ())

    app.check_terrains_vides.invoke()  # afficher les terrains vides
    app.combo_terrains.set("A")
    app.mettre_a_jour_listes()
    assert choix(app) == ("A", "B")
    assert etat(app) == ("A", (), ())

    app.check_terrains_vides.invoke()  # les masquer à nouveau
    assert etat(app) == ("B", ("b.png",), ())


def test_la_suppression_porte_sur_les_fichiers_affiches(creer_app, tmp_path, monkeypatch):
    app = creer_app("A/Kneeboard/a.png", "B/Kneeboard/b.png", "B/Kneeboard_origin/b0.png", terrains=["A", "B"])
    monkeypatch.setattr(affichage.messagebox, "askyesno", lambda *args, **kwargs: True)
    app.supprimer_tous_les_fichiers()
    assert not (tmp_path / "A/Kneeboard/a.png").exists()
    assert (tmp_path / "B/Kneeboard/b.png").exists()


def test_aucun_terrain_a_afficher(creer_app, tmp_path):
    app = creer_app("A/Kneeboard/a.png", terrains=["A"])
    (tmp_path / "A/Kneeboard/a.png").unlink()
    app.mettre_a_jour_listes()
    assert etat(app) == ("", (), ())
    assert choix(app) == ()


def test_dossier_introuvable_au_demarrage(root, tmp_path):
    app = affichage.Application(root, str(tmp_path / "absent"))
    assert etat(app) == ("", (), ())
    assert "Dossier introuvable" in app.label_message.cget("text")


def test_changer_de_dossier(root, tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    installation = tmp_path / "DCS World"
    (installation / "Mods" / "terrains" / "Syria" / "Kneeboard").mkdir(parents=True)
    (installation / "Mods" / "terrains" / "Syria" / "Kneeboard" / "s.png").write_text("s")
    app = affichage.Application(root, str(tmp_path / "absent"))

    monkeypatch.setattr(affichage.filedialog, "askdirectory", lambda **kwargs: str(installation))
    app.choisir_dossier()

    terrains = str(installation / "Mods" / "terrains")
    assert app.base_dir == terrains
    assert app.label_dossier.cget("text") == terrains
    assert etat(app) == ("Syria", ("s.png",), ())
    assert affichage.charger_dossier() == terrains


def test_choix_de_dossier_annule(root, tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    app = affichage.Application(root, str(tmp_path / "absent"))
    monkeypatch.setattr(affichage.filedialog, "askdirectory", lambda **kwargs: "")
    app.choisir_dossier()
    assert app.base_dir == str(tmp_path / "absent")
    assert not (tmp_path / "appdata").exists()


def test_dossier_sans_terrain(root, tmp_path):
    app = affichage.Application(root, str(tmp_path))
    assert "Aucun terrain dans" in app.label_message.cget("text")
