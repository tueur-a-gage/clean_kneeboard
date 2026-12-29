import pytest

from clean_kneeboard import metier


# Mod de Minsk, défini dans config.json par l'utilisateur : la plupart des tests en ont besoin
@pytest.fixture(autouse=True)
def prefixes_conserves(monkeypatch):
    monkeypatch.setattr(metier, "prefixes_conserves", ("04_AD_Day",))
