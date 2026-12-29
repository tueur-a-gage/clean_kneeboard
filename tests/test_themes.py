import os

import pytest

from clean_kneeboard import themes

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

THEMES_COLORES = [nom for nom, theme in themes.THEMES.items() if theme.palette]
DOSSIER_LOGOS = os.path.join(os.path.dirname(themes.__file__), "ressources", "logos")


def test_themes_proposes():
    assert list(themes.THEMES) == [
        "Windows Light", "Windows Dark",
        "VFA-103 Dark", "VFA-103 Light",
        "GCM Dark", "GCM Light",
        "1vSQN Dark", "1vSQN Light",
        "4th MEG Dark", "4th MEG Light",
        "75th vFS Dark", "75th vFS Light",
        "389th Dark", "389th Light",
        "VF-31 Dark", "VF-31 Light",
    ]
    assert themes.THEMES["Windows Light"].palette is None


def test_logos():
    assert themes.THEMES["Windows Light"].logo == "3rd-Wing.png"
    assert themes.THEMES["Windows Dark"].logo == "3rd-Wing.png"
    assert themes.THEMES["VFA-103 Dark"].logo == "VFA-103.png"
    assert themes.THEMES["VFA-103 Light"].logo == "VFA-103.png"
    assert themes.THEMES["GCM Light"].logo == "GCM.png"
    assert themes.THEMES["4th MEG Dark"].logo == "4thMEG.png"
    assert themes.THEMES["75th vFS Light"].logo == "75THvFS.png"


@pytest.mark.parametrize("nom", list(themes.THEMES))
def test_logo_present(nom):
    assert os.path.isfile(os.path.join(DOSSIER_LOGOS, themes.THEMES[nom].logo))


@pytest.mark.parametrize("nom", THEMES_COLORES)
def test_palette_complete(nom):
    assert set(themes.THEMES[nom].palette) == set(themes.ROLES)


# Recommandation WCAG : au moins 4.5:1 entre un texte et son fond
@pytest.mark.parametrize("nom", THEMES_COLORES)
@pytest.mark.parametrize("texte, fond", ROLES_TEXTE)
def test_contraste_suffisant(nom, texte, fond):
    palette = themes.THEMES[nom].palette
    assert themes.contraste(palette[texte], palette[fond]) >= 4.5


def test_contraste():
    assert themes.contraste("#000000", "#ffffff") == pytest.approx(21)
    assert themes.contraste("#777777", "#777777") == pytest.approx(1)


# Un escadron donne un thème Dark et/ou Light, avec son logo
def test_themes_d_un_nouvel_escadron(monkeypatch):
    palette = themes.VFA_103_DARK
    monkeypatch.setattr(themes, "ESCADRONS", themes.ESCADRONS + (
        themes.Escadron("VMA-231", "AV-8B", "VMA-231.png", dark=palette),
    ))
    construits = themes.construire_themes()
    assert list(construits)[-1] == "VMA-231 Dark"
    assert "VMA-231 Light" not in construits
    assert construits["VMA-231 Dark"] == themes.Theme("VMA-231 Dark", "VMA-231.png", palette)


def test_melanger():
    assert themes.melanger("#000000", "#ffffff") == "#7f7f7f"
    assert themes.melanger("#f8c919", "#000000") == "#7c640c"
    # Noms de couleurs du système sous Windows : pas de mélange possible
    assert themes.melanger("SystemButtonText", "#ffffff") is None


def test_texte_des_boutons_grises():
    assert themes.texte_bouton_inactif({"texte_bouton": "#000000", "bouton": "#ffffff"}) == "#7f7f7f"
    # Windows Light : la couleur du système, relevée par palette_systeme
    assert themes.texte_bouton_inactif({"texte_bouton": "SystemButtonText", "bouton": "SystemButtonFace",
                                        "texte_bouton_inactif": "SystemDisabledText"}) == "SystemDisabledText"
