"""Textes du résultat d'une action."""
import pytest

from clean_kneeboard.interface.resultats import detailler_echecs, resumer
from clean_kneeboard.metier import Resultat


@pytest.mark.parametrize("resultat, tous, texte", [
    (Resultat(reussis=["a.png"]), False, "1 fichier(s) supprimé(s)."),
    (Resultat(reussis=["A/a.png", "A/b.png", "B/a.png"]), True, "3 fichier(s) supprimé(s) sur 2 terrain(s)."),
    (Resultat(reussis=["a.png"], perimees=["b.png"]), False,
     "1 fichier(s) supprimé(s). 1 sauvegarde(s) périmée(s) supprimée(s)."),
    (Resultat(echecs={"a.png": "accès refusé"}), False, "0 fichier(s) supprimé(s). 1 échec(s)."),
])
def test_resumer(resultat, tous, texte):
    assert resumer(resultat, "supprimé(s)", tous) == texte


# Au plus dix échecs détaillés, puis leur nombre
@pytest.mark.parametrize("nombre, fin", [(1, "0.png : accès refusé"), (10, "9.png : accès refusé"),
                                         (12, "... et 2 autre(s)")])
def test_detail_des_echecs_limite(nombre, fin):
    lignes = detailler_echecs({f"{i}.png": "accès refusé" for i in range(nombre)}).split("\n")
    assert lignes[0] == "0.png : accès refusé"
    assert lignes[-1] == fin
    assert len([ligne for ligne in lignes if "accès refusé" in ligne]) == min(nombre, 10)
