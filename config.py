import json
import os
from datetime import datetime

from detection import detecter_dossier_dcs
from metier import dossier_dcs_depuis

# Dossier d'installation de DCS proposé si l'utilisateur n'en a pas choisi et qu'aucun n'est détecté
DOSSIER_PAR_DEFAUT = r"S:\DCS World"

# Thème tant que l'utilisateur n'en a pas choisi un autre : couleurs du système
THEME_PAR_DEFAUT = "Windows Light"

# Au-delà de cette taille, en octets, le journal des erreurs recommence à zéro
TAILLE_MAX_JOURNAL = 1_000_000


# Sous Windows : %APPDATA%\CleanKneeboard\config.json
def chemin_config():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "CleanKneeboard", "config.json")


# Journal des erreurs imprévues, à côté de config.json
def chemin_journal():
    return os.path.join(os.path.dirname(chemin_config()), "erreurs.log")


# Ajoute une erreur datée au journal ; lève OSError en cas d'échec
def journaliser(texte):
    chemin = chemin_journal()
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    plein = os.path.exists(chemin) and os.path.getsize(chemin) > TAILLE_MAX_JOURNAL
    with open(chemin, "w" if plein else "a", encoding="utf-8", errors="backslashreplace") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\n{texte.rstrip()}\n\n")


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


# Renvoie le dossier de DCS mémorisé, sinon celui trouvé dans le registre de Windows,
# sinon le dossier par défaut. Un dossier choisi par l'utilisateur n'est jamais remplacé. Les versions 1.x
# mémorisaient le dossier Mods\terrains, sous la clé « dossier_terrains » :
# il est converti en dossier de DCS.
def charger_dossier():
    dossier = charger_texte("dossier_dcs", "")
    if dossier:
        return dossier
    ancien = charger_texte("dossier_terrains", "")
    return dossier_dcs_depuis(ancien) if ancien else detecter_dossier_dcs() or DOSSIER_PAR_DEFAUT


# Mémorise le dossier de DCS ; lève OSError en cas d'échec
def enregistrer_dossier(dossier):
    enregistrer_config("dossier_dcs", dossier)


# Renvoie le nom du thème mémorisé, ou le thème par défaut
def charger_theme():
    return charger_texte("theme", THEME_PAR_DEFAUT)


# Mémorise le nom du thème ; lève OSError en cas d'échec
def enregistrer_theme(theme):
    enregistrer_config("theme", theme)
