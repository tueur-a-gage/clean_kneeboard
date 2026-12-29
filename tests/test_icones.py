"""Icônes dessinées des statuts."""
import pytest

from clean_kneeboard.interface.icones import TAILLE_ICONE, dessiner_icone
from clean_kneeboard.interface.panneau_terrains import LIBELLES


# Les icônes des statuts sont dessinées, plus grandes que les symboles de la police,
# dans les couleurs du thème
@pytest.mark.parametrize("statut", list(LIBELLES))
def test_icone_dessinee(statut):
    icone = dessiner_icone(statut, (255, 0, 0))
    assert icone.size == (TAILLE_ICONE, TAILLE_ICONE)
    pixels = [p for p in icone.get_flattened_data() if p[3] > 200]
    assert pixels and all(p[:3] == (255, 0, 0) for p in pixels[:5])
