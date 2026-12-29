"""Aperçu de la fiche sélectionnée."""
import pytest
from outils import couleur, creer_image, palette
from PIL import Image

from clean_kneeboard.interface.apercu import Apercu, redimensionner_apercu


@pytest.fixture
def apercu(root):
    panneau = Apercu(root, lambda: palette("VFA-103 Dark"))
    panneau.cadre.pack()
    return panneau


# Seul widget de l'aperçu : chaque contenu remplace le précédent, au lieu de s'ajouter en dessous
def contenu(apercu):
    widget, = apercu.cadre.winfo_children()
    return widget


def test_apercu_garde_les_proportions():
    image = Image.new("RGB", (100, 200))
    assert redimensionner_apercu(image).size == (335, 670)


@pytest.mark.parametrize("nom", ["carte.png", "carte.PNG", "carte.jpg", "carte.jpeg"])
def test_formats_acceptes(apercu, tmp_path, nom):
    creer_image(tmp_path / nom, (10, 20))
    apercu.afficher(str(tmp_path / nom))
    assert contenu(apercu).cget("image") == str(apercu.image)
    assert (apercu.image.width(), apercu.image.height()) == (335, 670)


def test_format_refuse(apercu, tmp_path):
    apercu.afficher(str(tmp_path / "notes.txt"))
    assert contenu(apercu).cget("text") == "Seuls les fichiers PNG et JPEG sont supportés."


def test_image_illisible(apercu, tmp_path):
    (tmp_path / "a.png").write_text("du texte, pas une image")
    apercu.afficher(str(tmp_path / "a.png"))
    assert contenu(apercu).cget("text").startswith("Erreur : ")


# Les widgets créés après le choix du thème ont aussi ses couleurs
def test_contenu_aux_couleurs_du_theme(apercu, tmp_path):
    assert couleur(contenu(apercu), "foreground") == palette("VFA-103 Dark")["texte"]
    apercu.afficher(str(tmp_path / "notes.txt"))
    assert couleur(contenu(apercu), "background") == palette("VFA-103 Dark")["fond"]
    apercu.vider()
    assert contenu(apercu).cget("text") == "Aucun fichier sélectionné"
    assert couleur(contenu(apercu), "foreground") == palette("VFA-103 Dark")["texte"]


def test_cadre_garde_sa_taille(apercu, tmp_path, root):
    root.update_idletasks()
    taille = (apercu.cadre.winfo_reqwidth(), apercu.cadre.winfo_reqheight())
    apercu.afficher(str(tmp_path / "notes.txt"))
    root.update_idletasks()
    assert (apercu.cadre.winfo_reqwidth(), apercu.cadre.winfo_reqheight()) == taille
