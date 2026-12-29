"""Zone des messages."""
import pytest
from outils import couleur, declencher, palette

from clean_kneeboard.interface.messages import LARGEUR_MESSAGE, ZoneMessages


@pytest.fixture
def messages(root):
    zone = ZoneMessages(root, lambda: palette("VFA-103 Dark"))
    zone.label.pack()
    return zone


def test_couleur_du_message(messages):
    messages.afficher("erreur", erreur=True)
    assert messages.erreur and couleur(messages.label, "foreground") == palette("VFA-103 Dark")["erreur"]
    messages.afficher("ok")
    assert not messages.erreur and couleur(messages.label, "foreground") == palette("VFA-103 Dark")["succes"]


# Un message long passe à la ligne, à la largeur de sa colonne, au lieu d'être coupé
def test_message_long_passe_a_la_ligne(messages, root):
    messages.afficher("Un message d'erreur très long " * 20, erreur=True)
    root.update_idletasks()
    assert 0 < int(messages.label.cget("wraplength")) <= LARGEUR_MESSAGE
    assert messages.label.winfo_reqwidth() <= LARGEUR_MESSAGE + 10
    messages.ajuster_largeur(300)
    assert int(messages.label.cget("wraplength")) == 296
    messages.ajuster_largeur(20)
    assert int(messages.label.cget("wraplength")) == 100


def test_largeur_ajustee_a_celle_de_la_colonne(messages):
    messages.ajuster_largeur(300)
    declencher(messages.label, "<Configure>")  # largeur 0 dans l'événement
    assert int(messages.label.cget("wraplength")) == 100


# Fenêtre ouverte, de taille fixée : elle s'agrandit en hauteur pour un message long
def test_la_fenetre_s_agrandit_pour_un_message_long(messages, root, monkeypatch):
    tailles = []
    monkeypatch.setattr(root, "winfo_ismapped", lambda: 1)
    monkeypatch.setattr(root, "winfo_width", lambda: 1300)
    monkeypatch.setattr(root, "winfo_height", lambda: 50)
    monkeypatch.setattr(root, "geometry", lambda taille=None: tailles.append(taille))
    messages.afficher("Un message d'erreur très long " * 20, erreur=True)
    assert tailles == [f"1300x{root.winfo_reqheight()}"]
    # Assez haute : la fenêtre garde sa taille
    monkeypatch.setattr(root, "winfo_height", lambda: 5000)
    messages.afficher("Court")
    assert len(tailles) == 1
