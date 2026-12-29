"""Bulles d'aide."""
import time
import tkinter as tk

import pytest
from outils import couleur, declencher, palette

from clean_kneeboard.interface.infobulle import InfoBulle


@pytest.fixture
def bouton(root):
    return tk.Button(root, text="Retirer")


# Couleurs du thème au moment où la bulle s'ouvre
def test_info_bulle(bouton):
    bulle = InfoBulle(bouton, "Aide", lambda: palette("VFA-103 Dark"))
    bulle.montrer()
    label = bulle.fenetre.winfo_children()[0]
    assert label.cget("text") == "Aide"
    assert couleur(label, "background") == palette("VFA-103 Dark")["surface"]
    bulle.cacher()
    assert bulle.fenetre is None


# La bulle s'ouvre au survol, après un délai. Elle ne s'ouvre pas si le pointeur est reparti avant,
# et se ferme quand il repart ou que le bouton est cliqué.
@pytest.mark.parametrize("fermeture", ["<Leave>", "<ButtonPress>"])
def test_info_bulle_au_survol(bouton, root, monkeypatch, fermeture):
    monkeypatch.setattr(InfoBulle, "DELAI", 1)
    bulle = InfoBulle(bouton, "Aide", lambda: palette("VFA-103 Dark"))

    def attendre():
        time.sleep(0.05)
        root.update()

    declencher(bouton, "<Enter>")
    declencher(bouton, fermeture)
    attendre()
    assert bulle.fenetre is None
    declencher(bouton, "<Enter>")
    attendre()
    fenetre = bulle.fenetre
    assert fenetre.winfo_exists()
    declencher(bouton, fermeture)
    assert not fenetre.winfo_exists()
