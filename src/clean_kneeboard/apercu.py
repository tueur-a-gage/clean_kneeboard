"""Aperçu de la fiche sélectionnée."""
import os
import tkinter as tk

from PIL import Image, ImageTk

from clean_kneeboard.images import redimensionner_apercu
from clean_kneeboard.metier import DOSSIER_KNEEBOARD, DOSSIER_SAUVEGARDE
from clean_kneeboard.themes import colorer

EXTENSIONS_IMAGES = (".png", ".jpg", ".jpeg")


class Apercu:
    """Partie d'Application qui montre la fiche sélectionnée dans une des listes."""

    def vider_apercu(self):
        # Cette fonction va vider la zone d'aperçu avant de montrer une nouvelle image
        for widget in self.frame_apercu.winfo_children():
            widget.destroy()

        # Ajouter un texte de remplacement si nécessaire pour remplir la zone de taille fixe
        self.label_apercu = tk.Label(self.frame_apercu, text="Aucun fichier sélectionné", anchor="center")
        self.label_apercu.place(relx=0.5, rely=0.5, anchor="center")
        colorer(self.frame_apercu, self.palette())

    def afficher_apercu_fichier(self, chemin_fichier):
        # Nettoyer l'ancien contenu
        for widget in self.frame_apercu.winfo_children():
            widget.destroy()

        ext = os.path.splitext(chemin_fichier)[1].lower()
        if ext in EXTENSIONS_IMAGES:
            try:
                # Adapter l'image au cadre sans la déformer, puis fermer le fichier :
                # sous Windows, un fichier ouvert ne peut pas être supprimé
                with Image.open(chemin_fichier) as originale:
                    image = redimensionner_apercu(originale)

                # Convertir l'image pour l'utiliser avec Tkinter
                self.apercu_img = ImageTk.PhotoImage(image)

                # Afficher l'image dans la zone d'aperçu
                label_img = tk.Label(self.frame_apercu, image=self.apercu_img)
                label_img.pack(fill=tk.BOTH, expand=True)
            except Exception as e:
                tk.Label(self.frame_apercu, text=f"Erreur : {e}").pack()
        else:
            tk.Label(self.frame_apercu, text="Seuls les fichiers PNG et JPEG sont supportés.").pack()
        colorer(self.frame_apercu, self.palette())

    def on_selection_fichier_restaurer(self, event):
        self.selection_changee(self.listbox_fichiers_a_restaurer, DOSSIER_SAUVEGARDE)

    def on_selection_fichier_supprimer(self, event):
        self.selection_changee(self.listbox_fichiers_a_supprimer, DOSSIER_KNEEBOARD)

    def on_selection_mod(self, event):
        self.selection_changee(self.listbox_mods, DOSSIER_KNEEBOARD)

    # L'aperçu montre le fichier sélectionné : sélectionner dans une liste vide les autres.
    # Les boutons suivent la sélection.
    def selection_changee(self, listbox, dossier):
        selected = listbox.curselection()
        if selected:
            for autre in (self.listbox_fichiers_a_supprimer, self.listbox_fichiers_a_restaurer, self.listbox_mods):
                if autre is not listbox:
                    autre.selection_clear(0, tk.END)
            filename = listbox.get(selected[0])
            self.afficher_apercu_fichier(os.path.join(self.base_dir, self.terrain_selectionne(), dossier, filename))
        self.mettre_a_jour_boutons()
