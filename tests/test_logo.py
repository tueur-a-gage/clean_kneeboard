"""Logo de l'escadron."""
import pytest

from clean_kneeboard.interface.logo import TAILLE_LOGO, Logo
from clean_kneeboard.interface.themes import THEMES


# Un logo plus haut que large, comme celui du GCM, ne doit pas agrandir la fenêtre
@pytest.mark.parametrize("nom", list(THEMES))
def test_logo_tient_dans_son_cadre(root, nom):
    logo = Logo(root)
    logo.afficher(THEMES[nom].logo)
    assert logo.label.cget("image") == str(logo.image)
    assert logo.image.width() <= 112 and logo.image.height() <= 112
    assert (int(logo.cadre.cget("width")), int(logo.cadre.cget("height"))) == TAILLE_LOGO == (112, 112)
    assert not logo.cadre.pack_propagate()


def test_logo_illisible(root, capsys):
    logo = Logo(root)
    logo.afficher("3rd-Wing.png")
    logo.afficher("absent.png")
    assert logo.label.cget("image") == ""
    assert "absent.png" in capsys.readouterr().out
