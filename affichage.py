import os
import tkinter as tk
from tkinter import messagebox, ttk
from metier import lister_terrains, lister_fichiers_a_supprimer, lister_fichiers_origin, supprimer_fichiers, restaurer_fichier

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
        except Exception as e:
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
        if terrain:
            result = supprimer_fichiers(terrain, self.base_dir)
            self.afficher_message(result)
            self.mettre_a_jour_listes()

    def restaurer_fichier_selectionne(self):
        terrain = self.combo_terrains.get()
        selected_indices = self.listbox_fichiers_a_restaurer.curselection()
        if terrain and selected_indices:
            for i in selected_indices:
                file_name = self.listbox_fichiers_a_restaurer.get(i)
                restaurer_fichier(file_name, self.base_dir, terrain)
            self.afficher_message(f"{len(selected_indices)} fichier(s) restauré(s) avec succès.")
            self.mettre_a_jour_listes()

    def afficher_message(self, message):
        self.label_message.config(text=message)

    def afficher_apercu_fichier(self, chemin_fichier):
        # Nettoyer l'ancien contenu
        for widget in self.frame_apercu.winfo_children():
            widget.destroy()

        ext = os.path.splitext(chemin_fichier)[1].lower()
        if ext == ".png":
            try:
                # Charger l'image
                image_originale = tk.PhotoImage(file=chemin_fichier)

                # Obtenir taille originale
                w, h = image_originale.width(), image_originale.height()

                # Taille de la zone d’aperçu
                max_w, max_h = 480, 600

                # Calcul du facteur de réduction (entier uniquement !)
                facteur_w = max(1, w // max_w)
                facteur_h = max(1, h // max_h)

                facteur = max(facteur_w, facteur_h)

                # Redimensionnement
                image_redimensionnee = image_originale.subsample(facteur)

                self.apercu_img = image_redimensionnee  # Référence persistante
                label_img = tk.Label(self.frame_apercu, image=self.apercu_img)
                label_img.place(relx=0.5, rely=0.5, anchor="center")
            except Exception as e:
                tk.Label(self.frame_apercu, text=f"Erreur : {e}").place(relx=0.5, rely=0.5, anchor="center")
        else:
            tk.Label(self.frame_apercu, text="Seuls les fichiers PNG sont supportés.").place(relx=0.5, rely=0.5, anchor="center")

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
