"""Génère icone.ico, l'icône de l'exe et de la fenêtre, à partir du logo de la 3rd Wing.

Usage : python scripts/icone.py
"""
from pathlib import Path

from PIL import Image, ImageOps

RACINE = Path(__file__).resolve().parent.parent
RESSOURCES = RACINE / "src" / "clean_kneeboard" / "ressources"
LOGO = RESSOURCES / "logos" / "3rd-Wing.png"
ICONE = RESSOURCES / "icone.ico"

# Tailles utilisées par Windows. Le logo mesure 112 x 102 : l'agrandir le rendrait flou.
TAILLES = (16, 24, 32, 48, 64, 128)


# Logo centré dans un carré transparent, réduit si besoin mais jamais agrandi ni déformé
def dessiner(logo, taille):
    if max(logo.size) > taille:
        logo = ImageOps.contain(logo, (taille, taille), Image.LANCZOS)
    image = Image.new("RGBA", (taille, taille), (0, 0, 0, 0))
    image.paste(logo, ((taille - logo.width) // 2, (taille - logo.height) // 2))
    return image


def main():
    with Image.open(LOGO) as fichier:
        logo = fichier.convert("RGBA")
    images = [dessiner(logo, taille) for taille in TAILLES]
    # Format bmp : Tk ne lit pas toujours les icônes compressées en PNG
    images[-1].save(ICONE, format="ICO", bitmap_format="bmp", append_images=images[:-1],
                    sizes=[image.size for image in images])
    print(f"{ICONE.name} : {', '.join(str(t) for t in TAILLES)} pixels")


if __name__ == "__main__":
    main()
