"""Recherche du dossier d'installation de DCS World dans le registre de Windows.

Le registre est seulement lu, jamais modifié."""
import os

from clean_kneeboard.metier import dossier_terrains

try:
    import winreg
except ImportError:  # Linux : pas de registre
    winreg = None

DESINSTALLATION = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"

# Où chercher, dans l'ordre : racine, clé, valeur
EMPLACEMENTS = (
    # Écrit par DCS World, pour l'utilisateur courant
    ("HKEY_CURRENT_USER", r"Software\Eagle Dynamics\DCS World", "Path"),
    ("HKEY_CURRENT_USER", r"Software\Eagle Dynamics\DCS World OpenBeta", "Path"),
    # Écrit par l'installateur de DCS World
    ("HKEY_LOCAL_MACHINE", DESINSTALLATION + r"\DCS World_is1", "InstallLocation"),
    # Écrit par Steam, où DCS World porte le numéro 223750
    ("HKEY_LOCAL_MACHINE", DESINSTALLATION + r"\Steam App 223750", "InstallLocation"),
)


# Renvoie un texte du registre, ou une chaîne vide s'il est absent ou illisible
def lire_registre(racine, cle, valeur):
    if winreg is None:
        return ""
    try:
        with winreg.OpenKey(getattr(winreg, racine), cle, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as ouverte:
            contenu, _ = winreg.QueryValueEx(ouverte, valeur)
    except OSError:
        return ""
    return contenu.strip() if isinstance(contenu, str) else ""


# Renvoie le premier dossier du registre qui contient Mods\terrains, ou une chaîne vide :
# le registre peut garder la trace d'une installation déplacée ou supprimée
def detecter_dossier_dcs():
    for emplacement in EMPLACEMENTS:
        dossier = lire_registre(*emplacement)
        if dossier and os.path.isdir(dossier_terrains(dossier)):
            return os.path.normpath(dossier)
    return ""
