import importlib.util
import shutil
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent


@pytest.fixture
def script(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("script_version", RACINE / "scripts" / "version.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for fichier in (module.FICHIER, module.FICHIER_PY):
        shutil.copy(fichier, tmp_path / fichier.name)
    monkeypatch.setattr(module, "FICHIER", tmp_path / "version.txt")
    monkeypatch.setattr(module, "FICHIER_PY", tmp_path / "version.py")
    return module


def test_version_des_sources():
    from clean_kneeboard import version
    assert version.VERSION == "dev"


# Le tag v1.3.0 donne la version affichée par l'application et celle de l'exe
def test_ecrire_version(script, tmp_path, monkeypatch):
    monkeypatch.setattr("sys.argv", ["version.py", "v1.3.0"])
    script.main()
    assert 'VERSION = "1.3.0"' in (tmp_path / "version.py").read_text(encoding="utf-8")
    texte = (tmp_path / "version.txt").read_text(encoding="utf-8")
    assert "filevers=(1, 3, 0, 0)" in texte
    assert "u'ProductVersion', u'1.3.0'" in texte


def test_version_invalide(script, tmp_path, monkeypatch):
    monkeypatch.setattr("sys.argv", ["version.py", "1.3"])
    with pytest.raises(SystemExit):
        script.main()
    assert 'VERSION = "dev"' in (tmp_path / "version.py").read_text(encoding="utf-8")
