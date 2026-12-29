"""Icônes des statuts des terrains."""
from PIL import Image, ImageDraw

from clean_kneeboard.metier import D_ORIGINE, ILLISIBLE, NETTOYE, PARTIEL

TAILLE_ICONE = 18


# Icône d'un statut, dans la couleur donnée (r, v, b) : coche, disque plein,
# disque à moitié plein, tiret, croix. Dessinée 4 fois plus grande puis réduite, pour des bords lisses.
def dessiner_icone(statut, couleur):
    grand = TAILLE_ICONE * 4
    image = Image.new("RGBA", (grand, grand), (0, 0, 0, 0))
    dessin = ImageDraw.Draw(image)
    disque = (grand * 0.15, grand * 0.15, grand * 0.85, grand * 0.85)
    if statut == NETTOYE:
        dessin.line([(grand * 0.15, grand * 0.52), (grand * 0.4, grand * 0.78), (grand * 0.88, grand * 0.2)],
                    fill=couleur, width=int(grand * 0.15), joint="curve")
    elif statut == D_ORIGINE:
        dessin.ellipse(disque, fill=couleur)
    elif statut == PARTIEL:
        dessin.ellipse(disque, outline=couleur, width=int(grand * 0.08))
        dessin.pieslice(disque, 90, 270, fill=couleur)
    elif statut == ILLISIBLE:
        for y1, y2 in ((0.2, 0.8), (0.8, 0.2)):
            dessin.line([(grand * 0.2, grand * y1), (grand * 0.8, grand * y2)], fill=couleur, width=int(grand * 0.15))
    else:
        dessin.line([(grand * 0.2, grand * 0.5), (grand * 0.8, grand * 0.5)], fill=couleur, width=int(grand * 0.1))
    return image.resize((TAILLE_ICONE, TAILLE_ICONE), Image.LANCZOS)
