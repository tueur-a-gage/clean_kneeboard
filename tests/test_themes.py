import pytest

import themes

ROLES_TEXTE = [
    ("texte", "fond"),
    ("texte", "surface"),
    ("titre", "fond"),
    ("texte_bouton", "bouton"),
    ("texte_bouton", "bouton_actif"),
    ("texte_selection", "selection"),
    ("succes", "fond"),
    ("erreur", "fond"),
]


def test_trois_themes_et_le_classique():
    assert list(themes.THEMES) == ["Classique", "Pavillon noir", "Or et ivoire", "Bronze"]
    assert themes.THEMES["Classique"] is None


@pytest.mark.parametrize("nom", ["Pavillon noir", "Or et ivoire", "Bronze"])
def test_palette_complete(nom):
    assert set(themes.THEMES[nom]) == set(themes.ROLES)


# Recommandation WCAG : au moins 4.5:1 entre un texte et son fond
@pytest.mark.parametrize("nom", ["Pavillon noir", "Or et ivoire", "Bronze"])
@pytest.mark.parametrize("texte, fond", ROLES_TEXTE)
def test_contraste_suffisant(nom, texte, fond):
    palette = themes.THEMES[nom]
    assert themes.contraste(palette[texte], palette[fond]) >= 4.5


def test_contraste():
    assert themes.contraste("#000000", "#ffffff") == pytest.approx(21)
    assert themes.contraste("#777777", "#777777") == pytest.approx(1)
