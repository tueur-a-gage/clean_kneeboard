import filecmp
import os
import re
import shutil
from dataclasses import dataclass, field
from datetime import date


# Préfixes des fiches ajoutées par les mods de kneeboards : elles sont conservées
# lors de la suppression. Un préfixe par mod :
# - 04_AD_Day : mod de Minsk, fiches de jour (www.digitalcombatsimulator.com/en/files/3312200/)
PREFIXES_CONSERVES = ("04_AD_Day",)


# Une fiche est conservée si son nom commence par un des préfixes, sans tenir
# compte de la casse comme Windows
def est_conservee(nom):
    return nom.lower().startswith(tuple(p.lower() for p in PREFIXES_CONSERVES))


# Dossiers d'un terrain : les fiches lues par DCS, et leur sauvegarde
DOSSIER_KNEEBOARD = "Kneeboard"
DOSSIER_SAUVEGARDE = "Kneeboard_origin"
# Dans Kneeboard_origin : les sauvegardes remplacées par une version plus récente,
# dans un sous-dossier par date. Elles ne sont ni restaurées, ni supprimées.
DOSSIER_ANCIENNES = "anciennes"


def chemin_kneeboard(base_dir, terrain):
    return os.path.join(base_dir, terrain, DOSSIER_KNEEBOARD)


def chemin_sauvegarde(base_dir, terrain):
    return os.path.join(base_dir, terrain, DOSSIER_SAUVEGARDE)


class SauvegardeErreur(Exception):
    """La sauvegarde a échoué : aucun fichier n'a été supprimé."""


@dataclass
class Resultat:
    reussis: list = field(default_factory=list)
    echecs: dict = field(default_factory=dict)  # nom du fichier -> message d'erreur


# Suffixe des copies en cours. Un arrêt brutal peut en laisser une : elle n'est pas une fiche.
SUFFIXE_TEMPORAIRE = ".clean_kneeboard.tmp"


def est_temporaire(nom):
    return nom.lower().endswith(SUFFIXE_TEMPORAIRE)


# Compare le contenu de deux fichiers. filecmp garde ses résultats en mémoire selon la taille
# et la date, que copy2 recopie : le cache est vidé pour toujours relire les fichiers.
def sont_identiques(fichier1, fichier2):
    filecmp.clear_cache()
    return filecmp.cmp(fichier1, fichier2, shallow=False)


# Copie via un fichier temporaire, comparé à l'original avant de prendre son nom définitif,
# pour ne jamais laisser de fichier tronqué à destination. avant_remplacement est appelée
# une fois la copie vérifiée, juste avant qu'elle prenne son nom.
def copier_fichier(src, dest, avant_remplacement=None):
    temporaire = dest + SUFFIXE_TEMPORAIRE
    try:
        shutil.copy2(src, temporaire)
        if not sont_identiques(src, temporaire):
            raise OSError("la copie diffère de l'original")
        if avant_remplacement:
            avant_remplacement()
        os.replace(temporaire, dest)
    except OSError:
        if os.path.exists(temporaire):
            os.remove(temporaire)
        raise

# Fonction pour récupérer les fichiers à supprimer pour un terrain donné
def lister_fichiers_a_supprimer(base_dir, terrain):
    kneeboard_path = chemin_kneeboard(base_dir, terrain)
    fichiers_cibles = []
    if os.path.isdir(kneeboard_path):
        fichiers_cibles = [
            f for f in os.listdir(kneeboard_path)
            if not est_conservee(f) and not est_temporaire(f) and os.path.isfile(os.path.join(kneeboard_path, f))
        ]
    return sorted(fichiers_cibles, key=str.lower)

# Fonction pour lister les fichiers dans le répertoire origin pour la restauration
def lister_fichiers_origin(base_dir, terrain):
    kneeboard_origin_path = chemin_sauvegarde(base_dir, terrain)
    fichiers_origin = []
    if os.path.isdir(kneeboard_origin_path):
        fichiers_origin = [
            f for f in os.listdir(kneeboard_origin_path)
            if not est_temporaire(f) and os.path.isfile(os.path.join(kneeboard_origin_path, f))
        ]
    return sorted(fichiers_origin, key=str.lower)

# Fichiers sauvegardés qui ne sont pas dans Kneeboard : un fichier est soit
# à supprimer, soit à restaurer, jamais les deux. Windows ignore la casse des noms.
def lister_fichiers_a_restaurer(base_dir, terrain):
    kneeboard_path = chemin_kneeboard(base_dir, terrain)
    presents = set()
    if os.path.isdir(kneeboard_path):
        presents = {f.lower() for f in os.listdir(kneeboard_path)}
    return [f for f in lister_fichiers_origin(base_dir, terrain) if f.lower() not in presents]

# Restaure des fichiers de Kneeboard_origin : chacun est déplacé dans Kneeboard.
# La sauvegarde n'est supprimée qu'une fois la copie vérifiée identique ; si elle ne
# peut pas l'être, le fichier reste restauré et l'échec est signalé. Un fichier différent
# déjà présent dans Kneeboard n'est jamais remplacé : il n'a pas de sauvegarde.
# Kneeboard_origin est supprimé quand il est vide.
def restaurer_fichiers(fichiers, base_dir, terrain):
    kneeboard_origin_path = chemin_sauvegarde(base_dir, terrain)
    kneeboard_path = chemin_kneeboard(base_dir, terrain)
    resultat = Resultat()
    for fichier in fichiers:
        sauvegarde = os.path.join(kneeboard_origin_path, fichier)
        copie = os.path.join(kneeboard_path, fichier)
        try:
            os.makedirs(kneeboard_path, exist_ok=True)
            if not os.path.lexists(copie):
                copier_fichier(sauvegarde, copie)
            elif not sont_identiques(sauvegarde, copie):
                raise OSError("une carte différente du même nom est déjà dans Kneeboard, "
                              "elle n'a pas été remplacée")
            resultat.reussis.append(fichier)
        except OSError as e:
            resultat.echecs[fichier] = str(e)
            continue
        try:
            if not sont_identiques(sauvegarde, copie):
                raise OSError("la copie restaurée diffère de la sauvegarde")
            os.remove(sauvegarde)
        except OSError as e:
            resultat.echecs[fichier] = f"Restauré, mais la sauvegarde est conservée : {e}"
    supprimer_sauvegarde_vide(base_dir, terrain)
    return resultat


# Supprime le dossier Kneeboard_origin d'un terrain s'il est vide
def supprimer_sauvegarde_vide(base_dir, terrain):
    dossier = chemin_sauvegarde(base_dir, terrain)
    try:
        if os.path.isdir(dossier) and not os.listdir(dossier):
            os.rmdir(dossier)
    except OSError:
        pass

def date_du_jour():
    return date.today().isoformat()


# Déplace une sauvegarde dans anciennes/<date>, sous le même nom. Si une version du même
# jour y est déjà, le dossier suivant est utilisé : « <date> (2) », etc.
def archiver_sauvegarde(fichier, base_dir, terrain):
    kneeboard_origin_path = chemin_sauvegarde(base_dir, terrain)
    jour = os.path.join(kneeboard_origin_path, DOSSIER_ANCIENNES, date_du_jour())
    dossier = jour
    numero = 2
    while os.path.lexists(os.path.join(dossier, fichier)):
        dossier = f"{jour} ({numero})"
        numero += 1
    os.makedirs(dossier, exist_ok=True)
    os.rename(os.path.join(kneeboard_origin_path, fichier), os.path.join(dossier, fichier))


# Fonction pour sauvegarder un fichier dans le répertoire origin, sous son nom.
# Une sauvegarde existante n'est jamais écrasée : si son contenu diffère, DCS a installé
# une autre version de la carte depuis. L'ancienne sauvegarde est alors archivée, une fois
# la nouvelle copie vérifiée, et seule la version la plus récente sera restaurée.
def sauvegarder_fichier(fichier, base_dir, terrain):
    src = os.path.join(chemin_kneeboard(base_dir, terrain), fichier)
    dest = os.path.join(chemin_sauvegarde(base_dir, terrain), fichier)
    os.makedirs(chemin_sauvegarde(base_dir, terrain), exist_ok=True)
    if not os.path.lexists(dest):
        copier_fichier(src, dest)
    elif not os.path.isfile(dest):
        raise OSError(f"{dest} existe et n'est pas un fichier")
    elif not sont_identiques(src, dest):
        copier_fichier(src, dest, lambda: archiver_sauvegarde(fichier, base_dir, terrain))

# Fonction pour supprimer des fichiers d'un terrain, après les avoir tous sauvegardés
def supprimer_fichiers(fichiers, base_dir, terrain):
    for fichier in fichiers:
        try:
            sauvegarder_fichier(fichier, base_dir, terrain)
        except OSError as e:
            raise SauvegardeErreur(f"Sauvegarde de {fichier} impossible : {e}") from e

    resultat = Resultat()
    for fichier in fichiers:
        try:
            os.remove(os.path.join(chemin_kneeboard(base_dir, terrain), fichier))
            resultat.reussis.append(fichier)
        except OSError as e:
            resultat.echecs[fichier] = str(e)
    return resultat

# Fonction pour lister tous les terrains, triés ; liste vide si le dossier n'existe pas
def lister_terrains(base_dir):
    if not base_dir or not os.path.isdir(base_dir):
        return []
    return sorted((d for d in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, d))), key=str.lower)

# Les terrains sont dans le sous-dossier Mods\terrains du dossier d'installation de DCS
SOUS_DOSSIER_TERRAINS = ("Mods", "terrains")


def dossier_terrains(dossier_dcs):
    return os.path.join(dossier_dcs, *SOUS_DOSSIER_TERRAINS)


# Dossier d'installation de DCS à partir d'un dossier choisi ou mémorisé : remonte de
# Mods\terrains ou de Mods au dossier de DCS. Accepte les séparateurs de Windows et de Linux.
def dossier_dcs_depuis(dossier):
    return re.sub(r"[\\/]+Mods([\\/]+terrains)?[\\/]*$", "", dossier, flags=re.IGNORECASE) or dossier

# Un terrain est vide s'il n'a ni fichier à supprimer, ni fichier à restaurer
def terrain_vide(base_dir, terrain):
    return not lister_fichiers_a_supprimer(base_dir, terrain) and not lister_fichiers_a_restaurer(base_dir, terrain)


# Fiches des mods dans Kneeboard : conservées lors de la suppression
def lister_fichiers_conserves(base_dir, terrain):
    kneeboard_path = chemin_kneeboard(base_dir, terrain)
    if not os.path.isdir(kneeboard_path):
        return []
    return sorted((f for f in os.listdir(kneeboard_path)
                   if est_conservee(f) and not est_temporaire(f) and os.path.isfile(os.path.join(kneeboard_path, f))), key=str.lower)


# Statut d'un terrain, selon ses fiches de DCS
NETTOYE = "nettoyé"           # aucune fiche de DCS présente, au moins une retirée
D_ORIGINE = "d'origine"       # des fiches de DCS présentes, aucune retirée
PARTIEL = "partiel"           # des fiches de DCS présentes, d'autres retirées
RIEN_A_GERER = "rien à gérer" # aucune fiche de DCS, ni présente ni retirée
ILLISIBLE = "illisible"       # un dossier du terrain ne peut pas être lu
STATUTS = (NETTOYE, D_ORIGINE, PARTIEL, RIEN_A_GERER, ILLISIBLE)


@dataclass
class Compteurs:
    presentes: int = 0  # fiches de DCS dans Kneeboard, à retirer
    retirees: int = 0   # fiches sauvegardées dans Kneeboard_origin et absentes de Kneeboard
    mods: int = 0       # fiches des mods, conservées dans Kneeboard
    erreur: str = ""    # raison pour laquelle le terrain ne peut pas être lu

    @property
    def statut(self):
        if self.erreur:
            return ILLISIBLE
        if self.presentes and self.retirees:
            return PARTIEL
        if self.presentes:
            return D_ORIGINE
        if self.retirees:
            return NETTOYE
        return RIEN_A_GERER


# Un terrain illisible n'empêche pas de compter les fiches des autres
def compter(base_dir, terrain):
    try:
        return Compteurs(
            presentes=len(lister_fichiers_a_supprimer(base_dir, terrain)),
            retirees=len(lister_fichiers_a_restaurer(base_dir, terrain)),
            mods=len(lister_fichiers_conserves(base_dir, terrain)),
        )
    except OSError as e:
        return Compteurs(erreur=str(e))


# Ajoute le résultat d'un terrain à celui de tous les terrains, les noms
# devenant « terrain/fichier »
def ajouter_resultat(total, resultat, terrain):
    total.reussis.extend(f"{terrain}/{f}" for f in resultat.reussis)
    total.echecs.update({f"{terrain}/{f}": e for f, e in resultat.echecs.items()})


# Retire les fiches de DCS de tous les terrains, en conservant celles des mods.
# Chaque terrain est traité comme par supprimer_fichiers : tout est sauvegardé avant
# la moindre suppression. Si une sauvegarde échoue, ce terrain n'est pas touché et
# l'erreur est notée sous son nom ; les autres terrains sont traités. De même si
# un terrain ne peut pas être lu.
def nettoyer_tous_les_terrains(base_dir, terrains):
    total = Resultat()
    for terrain in terrains:
        try:
            fichiers = lister_fichiers_a_supprimer(base_dir, terrain)
        except OSError as e:
            total.echecs[terrain] = f"Lecture impossible : {e}"
            continue
        if not fichiers:
            continue
        try:
            resultat = supprimer_fichiers(fichiers, base_dir, terrain)
        except SauvegardeErreur as e:
            total.echecs[terrain] = f"{e} Aucun fichier de ce terrain n'a été supprimé."
            continue
        ajouter_resultat(total, resultat, terrain)
    return total


# Remet les fiches d'origine de tous les terrains. Un terrain illisible est signalé,
# les autres sont traités.
def restaurer_tous_les_terrains(base_dir, terrains):
    total = Resultat()
    for terrain in terrains:
        try:
            fichiers = lister_fichiers_a_restaurer(base_dir, terrain)
        except OSError as e:
            total.echecs[terrain] = f"Lecture impossible : {e}"
            continue
        if fichiers:
            ajouter_resultat(total, restaurer_fichiers(fichiers, base_dir, terrain), terrain)
    return total
