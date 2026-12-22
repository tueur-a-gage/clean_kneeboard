import json
import os

# Dossier proposé tant que l'utilisateur n'en a pas choisi un autre
DOSSIER_PAR_DEFAUT = r"S:\DCS World\Mods\terrains"

# Thème tant que l'utilisateur n'en a pas choisi un autre : couleurs du système
THEME_PAR_DEFAUT = "Windows Light"


# Sous Windows : %APPDATA%\CleanKneeboard\config.json
def chemin_config():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "CleanKneeboard", "config.json")


# Contenu de config.json, ou dictionnaire vide s'il est absent ou invalide
def charger_config():
    try:
        with open(chemin_config(), encoding="utf-8") as f:
            contenu = json.load(f)
    except (OSError, ValueError):
        return {}
    return contenu if isinstance(contenu, dict) else {}


# Mémorise une valeur en gardant les autres ; lève OSError en cas d'échec
def enregistrer_config(cle, valeur):
    contenu = charger_config()
    contenu[cle] = valeur
    chemin = chemin_config()
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    temporaire = chemin + ".tmp"
    with open(temporaire, "w", encoding="utf-8") as f:
        json.dump(contenu, f, ensure_ascii=False, indent=2)
    os.replace(temporaire, chemin)


# Renvoie la chaîne mémorisée sous cette clé, ou la valeur par défaut
def charger_texte(cle, defaut):
    valeur = charger_config().get(cle)
    return valeur if isinstance(valeur, str) and valeur else defaut


# Renvoie le dossier des terrains mémorisé, ou le dossier par défaut
def charger_dossier():
    return charger_texte("dossier_terrains", DOSSIER_PAR_DEFAUT)


# Mémorise le dossier des terrains ; lève OSError en cas d'échec
def enregistrer_dossier(dossier):
    enregistrer_config("dossier_terrains", dossier)


# Renvoie le nom du thème mémorisé, ou le thème par défaut
def charger_theme():
    return charger_texte("theme", THEME_PAR_DEFAUT)


# Mémorise le nom du thème ; lève OSError en cas d'échec
def enregistrer_theme(theme):
    enregistrer_config("theme", theme)
