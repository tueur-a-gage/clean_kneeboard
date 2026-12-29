"""Actions sur les fiches, et affichage de leur résultat."""
from tkinter import messagebox

from clean_kneeboard.metier import (
    SauvegardeErreur,
    lister_fichiers_a_restaurer,
    lister_fichiers_a_supprimer,
    nettoyer_tous_les_terrains,
    restaurer_fichiers,
    restaurer_tous_les_terrains,
    supprimer_fichiers,
)


class Actions:
    """Partie d'Application qui retire et remet les fiches. Les fichiers sont traités par metier.py."""

    def supprimer_tous_les_fichiers(self):
        terrain = self.terrain_selectionne()
        if not terrain:
            return
        fichiers = lister_fichiers_a_supprimer(self.base_dir, terrain)
        if not fichiers:
            self.afficher_message(f"Aucun fichier à supprimer pour {terrain}.")
            return
        self.supprimer(terrain, fichiers)

    def supprimer_selection(self):
        terrain = self.terrain_selectionne()
        selection = [self.listbox_fichiers_a_supprimer.get(i) for i in self.listbox_fichiers_a_supprimer.curselection()]
        if not terrain or not selection:
            self.afficher_message("Sélectionnez les fichiers à supprimer.", erreur=True)
            return
        # Ne garder que les fichiers encore supprimables, jamais ceux qui sont conservés
        fichiers = [f for f in lister_fichiers_a_supprimer(self.base_dir, terrain) if f in selection]
        if not fichiers:
            self.mettre_a_jour_listes()
            return
        self.supprimer(terrain, fichiers)

    # Sauvegarde puis supprime les fichiers du terrain
    def supprimer(self, terrain, fichiers):
        try:
            resultat = supprimer_fichiers(fichiers, self.base_dir, terrain)
        except SauvegardeErreur as e:
            self.mettre_a_jour_listes()
            self.afficher_message("Suppression annulée, aucun fichier supprimé.", erreur=True)
            messagebox.showerror("Suppression annulée", f"{e}\n\nAucun fichier n'a été supprimé.")
            return
        self.mettre_a_jour_listes()
        self.afficher_resultat(resultat, "supprimé(s)")

    def restaurer_fichier_selectionne(self):
        terrain = self.terrain_selectionne()
        selected_indices = self.listbox_fichiers_a_restaurer.curselection()
        if terrain and selected_indices:
            fichiers = [self.listbox_fichiers_a_restaurer.get(i) for i in selected_indices]
            resultat = restaurer_fichiers(fichiers, self.base_dir, terrain)
            self.mettre_a_jour_listes()
            self.afficher_resultat(resultat, "restauré(s)")

    def restaurer_tous_les_fichiers(self):
        terrain = self.terrain_selectionne()
        if not terrain:
            return
        fichiers = lister_fichiers_a_restaurer(self.base_dir, terrain)
        if not fichiers:
            self.afficher_message(f"Aucun fichier à restaurer pour {terrain}.")
            return
        resultat = restaurer_fichiers(fichiers, self.base_dir, terrain)
        self.mettre_a_jour_listes()
        self.afficher_resultat(resultat, "restauré(s)")

    # Retire les fiches de DCS de tous les terrains ; celles des mods sont conservées
    def nettoyer_tout(self):
        resultat = nettoyer_tous_les_terrains(self.base_dir, self.terrains)
        self.mettre_a_jour_listes()
        self.afficher_resultat(resultat, "supprimé(s)", tous_les_terrains=True)

    # Remet les fiches d'origine de tous les terrains
    def restaurer_tout(self):
        resultat = restaurer_tous_les_terrains(self.base_dir, self.terrains)
        self.mettre_a_jour_listes()
        self.afficher_resultat(resultat, "restauré(s)", tous_les_terrains=True)

    # À appeler après mettre_a_jour_listes(), qui remplace le message affiché.
    # Pour tous les terrains, les noms des fichiers sont « terrain/fichier ».
    def afficher_resultat(self, resultat, action, tous_les_terrains=False):
        message = f"{len(resultat.reussis)} fichier(s) {action}"
        if tous_les_terrains:
            terrains = {nom.split("/")[0] for nom in resultat.reussis}
            message += f" sur {len(terrains)} terrain(s)"
        message += "."
        if resultat.perimees:
            message += f" {len(resultat.perimees)} sauvegarde(s) périmée(s) supprimée(s)."
        if not resultat.echecs:
            self.afficher_message(message)
            return
        message += f" {len(resultat.echecs)} échec(s)."
        self.afficher_message(message, erreur=True)
        details = [f"{fichier} : {erreur}" for fichier, erreur in resultat.echecs.items()]
        if len(details) > 10:
            details = details[:10] + [f"... et {len(details) - 10} autre(s)"]
        messagebox.showerror("Opération incomplète", message + "\n\n" + "\n".join(details))
