import filecmp
import os
import re
import shutil
from dataclasses import dataclass, field

# Préfixes des fiches ajoutées par les mods de kneeboards : elles sont conservées
# lors de la suppression. Un préfixe par mod :
# - 04_AD_Day : mod de Minsk, fiches de jour (www.digitalcombatsimulator.com/en/files/3312200/)
PREFIXES_CONSERVES = ("04_AD_Day",)

# Préfixes ajoutés par l'utilisateur dans config.json, en plus de ceux ci-dessus
prefixes_ajoutes = ()


# Un préfixe vide est ignoré : il conserverait toutes les fiches
def definir_prefixes_ajoutes(prefixes):
    global prefixes_ajoutes
    prefixes_ajoutes = tuple(p for p in prefixes if p)


# Une fiche est conservée si son nom commence par un des préfixes, sans tenir
# compte de la casse comme Windows
def est_conservee(nom):
    return nom.lower().startswith(tuple(p.lower() for p in (*PREFIXES_CONSERVES, *prefixes_ajoutes)))


# Dossiers d'un terrain : les fiches lues par DCS, et leur sauvegarde
DOSSIER_KNEEBOARD = "Kneeboard"
DOSSIER_SAUVEGARDE = "Kneeboard_origin"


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
    # sauvegardes supprimées sans être restaurées : la carte est déjà dans Kneeboard
    perimees: list = field(default_factory=list)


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
# pour ne jamais laisser de fichier tronqué à destination.
def copier_fichier(src, dest):
    temporaire = dest + SUFFIXE_TEMPORAIRE
    try:
        shutil.copy2(src, temporaire)
        if not sont_identiques(src, temporaire):
            raise OSError("la copie diffère de l'original")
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

# Supprime les sauvegardes des cartes présentes dans Kneeboard. DCS gère ses cartes : s'il en
# a réinstallé une déjà retirée, c'est elle qui fait foi et l'ancienne sauvegarde est périmée.
def supprimer_sauvegardes_perimees(base_dir, terrain, resultat):
    for fichier in lister_fichiers_origin(base_dir, terrain):
        if not os.path.isfile(os.path.join(chemin_kneeboard(base_dir, terrain), fichier)):
            continue
        try:
            os.remove(os.path.join(chemin_sauvegarde(base_dir, terrain), fichier))
            resultat.perimees.append(fichier)
        except OSError as e:
            resultat.echecs[fichier] = f"Sauvegarde périmée impossible à supprimer : {e}"


# Restaure des fichiers de Kneeboard_origin : chacun est déplacé dans Kneeboard.
# La sauvegarde n'est supprimée qu'une fois la copie vérifiée identique ; si elle ne
# peut pas l'être, le fichier reste restauré et l'échec est signalé. Une carte déjà
# présente dans Kneeboard n'est jamais remplacée : les sauvegardes périmées du terrain
# sont d'abord supprimées. Kneeboard_origin est supprimé quand il est vide.
def restaurer_fichiers(fichiers, base_dir, terrain):
    kneeboard_origin_path = chemin_sauvegarde(base_dir, terrain)
    kneeboard_path = chemin_kneeboard(base_dir, terrain)
    resultat = Resultat()
    supprimer_sauvegardes_perimees(base_dir, terrain, resultat)
    for fichier in fichiers:
        if fichier in resultat.perimees or fichier in resultat.echecs:
            continue
        sauvegarde = os.path.join(kneeboard_origin_path, fichier)
        copie = os.path.join(kneeboard_path, fichier)
        try:
            os.makedirs(kneeboard_path, exist_ok=True)
            if os.path.lexists(copie):
                raise OSError("ce nom est déjà pris dans Kneeboard, rien n'a été remplacé")
            copier_fichier(sauvegarde, copie)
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

# Fonction pour sauvegarder un fichier dans le répertoire origin, sous son nom.
# Une sauvegarde au contenu différent est périmée : DCS a installé une autre version de la
# carte depuis. Elle est remplacée, une fois la nouvelle copie vérifiée identique.
def sauvegarder_fichier(fichier, base_dir, terrain):
    src = os.path.join(chemin_kneeboard(base_dir, terrain), fichier)
    dest = os.path.join(chemin_sauvegarde(base_dir, terrain), fichier)
    os.makedirs(chemin_sauvegarde(base_dir, terrain), exist_ok=True)
    if os.path.lexists(dest):
        if not os.path.isfile(dest):
            raise OSError(f"{dest} existe et n'est pas un fichier")
        if sont_identiques(src, dest):
            return
    copier_fichier(src, dest)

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


# Chaîne vide si le dossier de DCS n'est pas connu
def dossier_terrains(dossier_dcs):
    if not dossier_dcs:
        return ""
    return os.path.join(dossier_dcs, *SOUS_DOSSIER_TERRAINS)


# Dossier d'installation de DCS à partir d'un dossier choisi ou mémorisé : remonte de
# Mods\terrains ou de Mods au dossier de DCS. Accepte les séparateurs de Windows et de Linux.
def dossier_dcs_depuis(dossier):
    return re.sub(r"[\\/]+Mods([\\/]+terrains)?[\\/]*$", "", dossier, flags=re.IGNORECASE) or dossier


# Fiches des mods dans Kneeboard : conservées lors de la suppression
def lister_fichiers_conserves(base_dir, terrain):
    kneeboard_path = chemin_kneeboard(base_dir, terrain)
    if not os.path.isdir(kneeboard_path):
        return []
    fichiers = [
        f for f in os.listdir(kneeboard_path)
        if est_conservee(f) and not est_temporaire(f) and os.path.isfile(os.path.join(kneeboard_path, f))
    ]
    return sorted(fichiers, key=str.lower)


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
    total.perimees.extend(f"{terrain}/{f}" for f in resultat.perimees)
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


# Remet les fiches d'origine de tous les terrains, et supprime les sauvegardes périmées,
# même des terrains qui n'ont rien à restaurer. Un terrain illisible est signalé,
# les autres sont traités.
def restaurer_tous_les_terrains(base_dir, terrains):
    total = Resultat()
    for terrain in terrains:
        try:
            resultat = restaurer_fichiers(lister_fichiers_a_restaurer(base_dir, terrain), base_dir, terrain)
        except OSError as e:
            total.echecs[terrain] = f"Lecture impossible : {e}"
            continue
        ajouter_resultat(total, resultat, terrain)
    return total
