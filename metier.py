import os
import shutil

# Fonction pour récupérer les fichiers à supprimer pour un terrain donné
def lister_fichiers_a_supprimer(base_dir, terrain):
    kneeboard_path = os.path.join(base_dir, terrain, "Kneeboard")
    fichiers_cibles = []
    if os.path.isdir(kneeboard_path):
        fichiers_cibles = [
            f for f in os.listdir(kneeboard_path)
            if not f.startswith("04_AD") and os.path.isfile(os.path.join(kneeboard_path, f))
        ]
    return fichiers_cibles

# Fonction pour lister les fichiers dans le répertoire origin pour la restauration
def lister_fichiers_origin(base_dir, terrain):
    kneeboard_origin_path = os.path.join(base_dir, terrain, "Kneeboard_origin")
    fichiers_origin = []
    if os.path.isdir(kneeboard_origin_path):
        fichiers_origin = [
            f for f in os.listdir(kneeboard_origin_path)
            if os.path.isfile(os.path.join(kneeboard_origin_path, f))
        ]
    return fichiers_origin

# Fonction pour restaurer un fichier du répertoire origin
def restaurer_fichier(file_name, base_dir, terrain):
    kneeboard_origin_path = os.path.join(base_dir, terrain, "Kneeboard_origin")
    kneeboard_path = os.path.join(base_dir, terrain, "Kneeboard")
    src = os.path.join(kneeboard_origin_path, file_name)
    dest = os.path.join(kneeboard_path, file_name)
    try:
        shutil.copy(src, dest)
        return f"Fichier {file_name} restauré avec succès !"
    except Exception as e:
        return f"Erreur lors de la restauration de {file_name}: {e}"

# Fonction pour supprimer tous les fichiers d'un terrain donné
def supprimer_fichiers(terrain, base_dir):
    kneeboard_path = os.path.join(base_dir, terrain, "Kneeboard")
    if os.path.isdir(kneeboard_path):
        for fichier in os.listdir(kneeboard_path):
            if not fichier.startswith("04_AD"):
                try:
                    os.remove(os.path.join(kneeboard_path, fichier))
                except Exception as e:
                    return f"Erreur lors de la suppression de {fichier}: {e}"
        return f"Tous les fichiers du terrain {terrain} ont été supprimés !"
    return f"Le répertoire Kneeboard pour le terrain {terrain} n'existe pas."

# Fonction pour lister tous les terrains
def lister_terrains(base_dir):
    terrains = [d for d in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, d))]
    return terrains
