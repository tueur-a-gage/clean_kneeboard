import os
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import messagebox, ttk
from metier import (
    SauvegardeErreur,
    lister_fichiers_a_supprimer,
    lister_fichiers_origin,
    lister_terrains,
    restaurer_fichiers,
    supprimer_fichiers,
)

class Application:
    def __init__(self, root, base_dir):
        self.root = root
        self.base_dir = base_dir
        self.root.title("Gestion des terrains et fichiers DCS")
        
        # Liste des terrains
        self.terrains = lister_terrains(self.base_dir)
        
        # Création de l'interface
        self.create_widgets()

        # Label pour les messages d'information
        self.label_message = tk.Label(self.root, text="", fg="green", anchor="w", justify="left")
        self.label_message.pack(fill=tk.X, padx=10, pady=(0, 10))

        # Connexion de l’événement
        self.listbox_fichiers_a_restaurer.bind("<<ListboxSelect>>", self.on_selection_fichier_restaurer)

        # Initialisation des attributs
        self.apercu_img = None

        # Mise à jour des listes (après que tout soit créé)
        if self.terrains:
            self.combo_terrains.current(0)
            self.mettre_a_jour_listes()

    def create_widgets(self):
        # Frame pour le haut (titre + logo)
        frame_top = tk.Frame(self.root)
        frame_top.pack(fill=tk.X, padx=10, pady=(10, 0))

        # Titre à gauche
        label_titre = tk.Label(frame_top, text="Gestion des terrains DCS", font=("Helvetica", 14, "bold"))
        label_titre.pack(side=tk.LEFT)

        # Logo à droite
        try:
            image_path = os.path.join(os.path.dirname(__file__), "logo3rd.png")
            self.logo_img = tk.PhotoImage(file=image_path)
            label_logo = tk.Label(frame_top, image=self.logo_img)
            label_logo.pack(side=tk.RIGHT)
        except tk.TclError as e:
            print(f"Erreur chargement logo : {e}")

        # Frame principale
        frame_principal = tk.Frame(self.root)
        frame_principal.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        # ComboBox pour sélectionner le terrain
        label_terrain = tk.Label(frame_principal, text="Sélectionner un terrain")
        label_terrain.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        self.combo_terrains = ttk.Combobox(frame_principal, values=self.terrains, state="readonly")
        self.combo_terrains.grid(row=0, column=1, padx=10, pady=10)
        self.combo_terrains.bind("<<ComboboxSelected>>", self.mettre_a_jour_listes)

        # Liste des fichiers à supprimer
        label_fichiers_a_supprimer = tk.Label(frame_principal, text="Fichiers à supprimer")
        label_fichiers_a_supprimer.grid(row=1, column=0, padx=10, pady=10, sticky="w")

        self.listbox_fichiers_a_supprimer = tk.Listbox(frame_principal, height=15, width=40)
        self.listbox_fichiers_a_supprimer.grid(row=2, column=0, padx=10, pady=10)

        button_supprimer = tk.Button(frame_principal, text="Supprimer tous les fichiers", 
                                     command=self.supprimer_tous_les_fichiers)
        button_supprimer.grid(row=3, column=0, padx=10, pady=10)

        # Liste des fichiers à restaurer
        label_fichiers_a_restaurer = tk.Label(frame_principal, text="Fichiers à restaurer")
        label_fichiers_a_restaurer.grid(row=1, column=1, padx=10, pady=10, sticky="w")

        self.listbox_fichiers_a_restaurer = tk.Listbox(frame_principal, height=15, width=40, selectmode=tk.EXTENDED)
        self.listbox_fichiers_a_restaurer.grid(row=2, column=1, padx=10, pady=10)

        button_restaurer = tk.Button(frame_principal, text="Restaurer le fichier sélectionné", 
                                     command=self.restaurer_fichier_selectionne)
        button_restaurer.grid(row=3, column=1, padx=10, pady=10)

        # Frame pour l'aperçu d'image à droite
        self.frame_apercu = tk.LabelFrame(frame_principal, text="Aperçu du fichier sélectionné")
        self.frame_apercu.config(width=640, height=800)
        self.frame_apercu.grid(row=1, column=2, rowspan=3, padx=(10, 0), pady=10, sticky="nsew")
        self.frame_apercu.grid_propagate(False)  # si tu utilises grid

        # Widget image par défaut
        self.label_apercu = tk.Label(self.frame_apercu, text="Aucun fichier sélectionné", anchor="center")
        self.label_apercu.place(relx=0.5, rely=0.5, anchor="center")

        frame_principal.grid_columnconfigure(2, weight=1)

        # Mise à jour initiale des listes
        self.mettre_a_jour_listes()
        
    def mettre_a_jour_listes(self, event=None):
        terrain = self.combo_terrains.get()
        if terrain:
            fichiers_a_supprimer = lister_fichiers_a_supprimer(self.base_dir, terrain)
            fichiers_a_restaurer = lister_fichiers_origin(self.base_dir, terrain)

            # Mise à jour des ListBox
            self.listbox_fichiers_a_supprimer.delete(0, tk.END)
            self.listbox_fichiers_a_restaurer.delete(0, tk.END)

            for fichier in fichiers_a_supprimer:
                self.listbox_fichiers_a_supprimer.insert(tk.END, fichier)

            for fichier in fichiers_a_restaurer:
                self.listbox_fichiers_a_restaurer.insert(tk.END, fichier)

            # ➕ Afficher les chemins complets dans la zone de message
            chemins_complets = "\n".join([
                os.path.join(self.base_dir, terrain, "Kneeboard_origin", f)
                for f in fichiers_a_restaurer
            ])
            self.afficher_message(f"Fichiers à restaurer pour {terrain} :\n{chemins_complets}")

    def supprimer_tous_les_fichiers(self):
        terrain = self.combo_terrains.get()
        if not terrain:
            return
        fichiers = lister_fichiers_a_supprimer(self.base_dir, terrain)
        if not fichiers:
            self.afficher_message(f"Aucun fichier à supprimer pour {terrain}.")
            return
        if not messagebox.askyesno(
            "Confirmer la suppression",
            f"Supprimer {len(fichiers)} fichier(s) du terrain {terrain} ?\n\n"
            "Ils seront d'abord sauvegardés dans Kneeboard_origin.",
            icon="warning",
            default="no",
        ):
            return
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
        terrain = self.combo_terrains.get()
        selected_indices = self.listbox_fichiers_a_restaurer.curselection()
        if terrain and selected_indices:
            fichiers = [self.listbox_fichiers_a_restaurer.get(i) for i in selected_indices]
            resultat = restaurer_fichiers(fichiers, self.base_dir, terrain)
            self.mettre_a_jour_listes()
            self.afficher_resultat(resultat, "restauré(s)")

    # À appeler après mettre_a_jour_listes(), qui remplace le message affiché
    def afficher_resultat(self, resultat, action):
        message = f"{len(resultat.reussis)} fichier(s) {action}."
        if not resultat.echecs:
            self.afficher_message(message)
            return
        message += f" {len(resultat.echecs)} échec(s)."
        self.afficher_message(message, erreur=True)
        details = [f"{fichier} : {erreur}" for fichier, erreur in resultat.echecs.items()]
        if len(details) > 10:
            details = details[:10] + [f"... et {len(details) - 10} autre(s)"]
        messagebox.showerror("Opération incomplète", message + "\n\n" + "\n".join(details))

    def afficher_message(self, message, erreur=False):
        self.label_message.config(text=message, fg="red" if erreur else "green")

    def afficher_apercu_fichier(self, chemin_fichier):
        # Nettoyer l'ancien contenu
        for widget in self.frame_apercu.winfo_children():
            widget.destroy()

        ext = os.path.splitext(chemin_fichier)[1].lower()
        if ext == ".png" or ext == ".jpg":  # Assurez-vous d'accepter les deux formats
            try:
                # Charger l'image avec Pillow
                image = Image.open(chemin_fichier)

                # Redimensionner l'image à la taille souhaitée (par exemple 480x600)
                image = image.resize((480, 600))

                # Convertir l'image pour l'utiliser avec Tkinter
                self.apercu_img = ImageTk.PhotoImage(image)

                # Afficher l'image dans la zone d'aperçu
                label_img = tk.Label(self.frame_apercu, image=self.apercu_img)
                label_img.pack(fill=tk.BOTH, expand=True)
            except Exception as e:
                tk.Label(self.frame_apercu, text=f"Erreur : {e}").pack()
        else:
            tk.Label(self.frame_apercu, text="Seuls les fichiers PNG et JPG sont supportés.").pack()

    def on_selection_fichier_restaurer(self, event):
        terrain = self.combo_terrains.get()
        selected = self.listbox_fichiers_a_restaurer.curselection()
        if selected:
            filename = self.listbox_fichiers_a_restaurer.get(selected[0])
            chemin = os.path.join(self.base_dir, terrain, "Kneeboard_origin", filename)
            self.afficher_apercu_fichier(chemin)

# Création de la fenêtre principale
root = tk.Tk()
app = Application(root, r"S:\DCS World\Mods\terrains")

root.mainloop()
