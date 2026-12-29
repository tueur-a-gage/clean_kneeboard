"""Textes qui décrivent le résultat d'une action sur les fiches."""

# Au-delà, les échecs sont seulement comptés
MAX_ECHECS_DETAILLES = 10


# Résumé d'une action, « supprimé(s) » ou « restauré(s) ».
# Pour tous les terrains, les noms des fichiers sont « terrain/fichier ».
def resumer(resultat, action, tous_les_terrains=False):
    message = f"{len(resultat.reussis)} fichier(s) {action}"
    if tous_les_terrains:
        terrains = {nom.split("/")[0] for nom in resultat.reussis}
        message += f" sur {len(terrains)} terrain(s)"
    message += "."
    if resultat.perimees:
        message += f" {len(resultat.perimees)} sauvegarde(s) périmée(s) supprimée(s)."
    if resultat.echecs:
        message += f" {len(resultat.echecs)} échec(s)."
    return message


# Un échec par ligne, avec sa raison
def detailler_echecs(echecs):
    details = [f"{fichier} : {erreur}" for fichier, erreur in echecs.items()]
    if len(details) > MAX_ECHECS_DETAILLES:
        autres = len(details) - MAX_ECHECS_DETAILLES
        details = details[:MAX_ECHECS_DETAILLES] + [f"... et {autres} autre(s)"]
    return "\n".join(details)
