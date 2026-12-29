from pathlib import Path

from PIL import Image

RACINE = Path(__file__).resolve().parent.parent
ICONE = RACINE / "src" / "clean_kneeboard" / "ressources" / "icone.ico"


# Une taille par usage de Windows, avec le logo visible sur un fond transparent
def test_tailles_de_l_icone():
    with Image.open(ICONE) as icone:
        assert icone.info["sizes"] == {(t, t) for t in (16, 24, 32, 48, 64, 128)}
        for taille in icone.info["sizes"]:
            alpha = icone.ico.getimage(taille).convert("RGBA").getchannel("A")
            assert alpha.getextrema() == (0, 255)
