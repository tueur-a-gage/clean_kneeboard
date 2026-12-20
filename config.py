import json
import os

# Dossier proposé tant que l'utilisateur n'en a pas choisi un autre
DOSSIER_PAR_DEFAUT = r"S:\DCS World\Mods\terrains"


# Sous Windows : %APPDATA%\CleanKneeboard\config.json
def chemin_config():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "CleanKneeboard", "config.json")


# Renvoie le dossier des terrains mémorisé, ou le dossier par défaut
def charger_dossier():
    try:
        with open(chemin_config(), encoding="utf-8") as f:
            dossier = json.load(f)["dossier_terrains"]
    except (OSError, ValueError, KeyError, TypeError):
        return DOSSIER_PAR_DEFAUT
    return dossier if isinstance(dossier, str) and dossier else DOSSIER_PAR_DEFAUT


# Mémorise le dossier des terrains ; lève OSError en cas d'échec
def enregistrer_dossier(dossier):
    chemin = chemin_config()
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    temporaire = chemin + ".tmp"
    with open(temporaire, "w", encoding="utf-8") as f:
        json.dump({"dossier_terrains": dossier}, f, ensure_ascii=False, indent=2)
    os.replace(temporaire, chemin)
