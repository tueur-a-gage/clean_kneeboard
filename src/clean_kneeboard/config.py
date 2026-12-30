import json
import os
import shutil
from datetime import datetime

from clean_kneeboard.detection import detecter_dossier_dcs
from clean_kneeboard.metier import dossier_dcs_depuis
from clean_kneeboard.mods import CLE_MODS, MODS_LIVRES, convertir, lire_mods, modifier_mod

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


# Contenu de config.json, et raison pour laquelle il est illisible (vide si tout va bien).
# Le contenu est un dictionnaire vide si le fichier est absent ou illisible.
# utf-8-sig : le Bloc-notes de Windows peut ajouter une marque au début du fichier.
def lire_config():
    try:
        with open(chemin_config(), encoding="utf-8-sig") as f:
            contenu = json.load(f)
    except FileNotFoundError:
        return {}, ""
    except (OSError, ValueError) as e:
        return {}, str(e)
    if not isinstance(contenu, dict):
        return {}, "le contenu doit être entre accolades { }"
    return contenu, ""


# Contenu de config.json, ou dictionnaire vide s'il est absent ou invalide
def charger_config():
    return lire_config()[0]


# Copie d'un config.json invalide, gardée quand l'application en écrit un nouveau
def chemin_config_invalide():
    return os.path.join(os.path.dirname(chemin_config()), "config.invalide.json")


# Écrit tout le contenu de config.json ; lève OSError en cas d'échec
def ecrire_config(contenu):
    chemin = chemin_config()
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    temporaire = chemin + ".tmp"
    with open(temporaire, "w", encoding="utf-8") as f:
        json.dump(contenu, f, ensure_ascii=False, indent=2)
    os.replace(temporaire, chemin)


# Mémorise une valeur en gardant les autres ; lève OSError en cas d'échec. Un fichier
# invalide est mis de côté : il contient peut-être des mods saisis par l'utilisateur.
def enregistrer_config(cle, valeur):
    contenu, erreur = lire_config()
    if erreur:
        os.replace(chemin_config(), chemin_config_invalide())
    ecrire_config({**contenu, cle: valeur})


# Au lancement, ajoute à config.json le thème et la liste des mods s'ils sont absents, et
# convertit les préfixes des versions précédentes. Un fichier invalide n'est pas modifié ;
# lève OSError si l'écriture échoue.
def completer_config():
    contenu, erreur = lire_config()
    converti, erreur_conversion = convertir(contenu)
    complet = {"theme": THEME_PAR_DEFAUT, **converti}
    if not erreur and not erreur_conversion and complet != contenu:
        ecrire_config(complet)


# Renvoie la chaîne mémorisée sous cette clé, ou la valeur par défaut
def charger_texte(cle, defaut):
    valeur = charger_config().get(cle)
    return valeur if isinstance(valeur, str) and valeur else defaut


# Renvoie le dossier de DCS mémorisé, sinon celui trouvé dans le registre de Windows,
# sinon une chaîne vide : c'est alors à l'utilisateur de le choisir. Un dossier choisi
# par l'utilisateur n'est jamais remplacé. Les versions 1.x
# mémorisaient le dossier Mods\terrains, sous la clé « dossier_terrains » :
# il est converti en dossier de DCS.
def charger_dossier():
    dossier = charger_texte("dossier_dcs", "")
    if dossier:
        return dossier
    ancien = charger_texte("dossier_terrains", "")
    return dossier_dcs_depuis(ancien) if ancien else detecter_dossier_dcs()


# Mémorise le dossier de DCS ; lève OSError en cas d'échec
def enregistrer_dossier(dossier):
    enregistrer_config("dossier_dcs", dossier)


# Renvoie les mods connus, et le problème à signaler à l'utilisateur (vide si tout va bien).
# Le fichier est modifié à la main : un mod ignoré sans rien dire verrait ses cartes retirées.
# Aucun mod actif n'est pas une erreur : la ligne du haut de la fenêtre le signale.
def charger_mods():
    contenu, erreur = lire_config()
    if erreur:
        return list(MODS_LIVRES), f"config.json est illisible, les mods sont ignorés : {erreur}"
    converti, erreur_conversion = convertir(contenu)
    mods, erreur_mods = lire_mods(converti[CLE_MODS])
    return mods, " ".join(e for e in (erreur_conversion, erreur_mods) if e)


# Mémorise si ce mod est actif, sans toucher aux autres ; lève OSError en cas d'échec.
# Si la liste des mods est à refaire, le fichier d'origine est gardé.
def enregistrer_mod(mod):
    contenu, erreur = lire_config()
    converti, erreur_conversion = convertir(contenu)
    if erreur or erreur_conversion:
        shutil.copy2(chemin_config(), chemin_config_invalide())
    ecrire_config({**converti, CLE_MODS: modifier_mod(converti[CLE_MODS], mod)})


# Renvoie le nom du thème mémorisé, ou le thème par défaut
def charger_theme():
    return charger_texte("theme", THEME_PAR_DEFAUT)


# Mémorise le nom du thème ; lève OSError en cas d'échec
def enregistrer_theme(theme):
    enregistrer_config("theme", theme)
