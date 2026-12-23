import os
from PIL import Image, ImageOps, ImageTk
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from config import THEME_PAR_DEFAUT, charger_dossier, charger_theme, enregistrer_dossier, enregistrer_theme
from metier import (
    DOSSIER_KNEEBOARD,
    DOSSIER_SAUVEGARDE,
    SauvegardeErreur,
    lister_fichiers_a_supprimer,
    lister_fichiers_a_restaurer,
    lister_terrains,
    terrain_vide,
    dossier_dcs_depuis,
    dossier_terrains,
    restaurer_fichiers,
    supprimer_fichiers,
)
from themes import THEMES, colorer, colorer_ttk, palette_systeme
from version import VERSION

TITRE = "Gestion des kneeboards de terrain"

# Logos des escadrons et de la 3rd Wing
DOSSIER_LOGOS = os.path.join(os.path.dirname(__file__), "logos")

# Taille du cadre d'aperçu, et taille maximale de l'image, qui doit laisser
# la place à la bordure et au titre du cadre
TAILLE_CADRE_APERCU = (640, 800)
TAILLE_MAX_APERCU = (620, 770)
# Cadre où tient chaque logo, quelle que soit sa forme
TAILLE_LOGO = (112, 112)
EXTENSIONS_IMAGES = (".png", ".jpg", ".jpeg")


# Numéro de version affiché en bas à droite
def texte_version():
    return "version de développement" if VERSION == "dev" else f"v{VERSION}"


# Agrandit ou réduit l'image pour qu'elle tienne dans l'aperçu, sans la déformer
def redimensionner_apercu(image):
    return ImageOps.contain(image, TAILLE_MAX_APERCU, Image.LANCZOS)


class Application:
    def __init__(self, root, dossier_dcs, theme=THEME_PAR_DEFAUT):
        self.root = root
        # Dossier d'installation de DCS, choisi par l'utilisateur, et son dossier des terrains
        self.dossier_dcs = dossier_dcs
        self.base_dir = dossier_terrains(dossier_dcs)
        # Couleurs du système, relevées avant d'appliquer un thème
        self.palette_classique = palette_systeme(root)
        self.theme_ttk_systeme = ttk.Style(root).theme_use()
        self.theme = THEME_PAR_DEFAUT
        self.message_erreur = False
        self.root.title(TITRE)

        # Case à cocher "Masquer les terrains vides"
        self.masquer_terrains_vides_var = tk.BooleanVar(value=True)

        try:
            icon_path = os.path.join(os.path.dirname(__file__), "dcs_icon.ico")
            self.root.iconbitmap(icon_path)
        except Exception as e:
            print(f"Erreur chargement icône : {e}")

        # Liste des terrains
        self.terrains = lister_terrains(self.base_dir)
        
        # Création de l'interface
        self.create_widgets()

        # En bas : les messages d'information à gauche, le numéro de version à droite
        frame_bas = tk.Frame(self.root)
        frame_bas.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.label_version = tk.Label(frame_bas, text=texte_version(), anchor="e")
        self.label_version.pack(side=tk.RIGHT, anchor="s")
        self.label_message = tk.Label(frame_bas, text="", fg="green", anchor="w", justify="left")
        self.label_message.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Connexion de l’événement
        self.listbox_fichiers_a_restaurer.bind("<<ListboxSelect>>", self.on_selection_fichier_restaurer)

        # Initialisation des attributs
        self.apercu_img = None

        # Mise à jour des listes (après que tout soit créé)
        self.afficher_etat_dossier()
        self.mettre_a_jour_listes()
        self.appliquer_theme(theme if theme in THEMES else THEME_PAR_DEFAUT)

    def create_widgets(self):
        # Frame pour le haut (titre + logo)
        frame_top = tk.Frame(self.root)
        frame_top.pack(fill=tk.X, padx=10, pady=(10, 0))

        # Titre à gauche
        self.label_titre = tk.Label(frame_top, text=TITRE, font=("Helvetica", 14, "bold"))
        self.label_titre.pack(side=tk.LEFT)

        # Choix du thème à droite
        self.combo_themes = ttk.Combobox(frame_top, values=list(THEMES), state="readonly", width=15)
        self.combo_themes.pack(side=tk.RIGHT)
        self.combo_themes.bind("<<ComboboxSelected>>", self.theme_choisi)
        tk.Label(frame_top, text="Thème :").pack(side=tk.RIGHT, padx=(0, 5))

        # Dossier de DCS, bouton pour le changer, et résultat de sa vérification
        frame_dossier = tk.Frame(self.root)
        frame_dossier.pack(fill=tk.X, padx=10, pady=(5, 0))
        tk.Label(frame_dossier, text="Dossier DCS :").pack(side=tk.LEFT)
        self.label_dossier = tk.Label(frame_dossier, text=self.dossier_dcs, anchor="w")
        self.label_dossier.pack(side=tk.LEFT, padx=(5, 10))
        self.button_dossier = tk.Button(frame_dossier, text="Changer de dossier…", command=self.choisir_dossier)
        self.button_dossier.pack(side=tk.LEFT)
        self.label_etat_dossier = tk.Label(frame_dossier, text="", anchor="w")
        self.label_etat_dossier.pack(side=tk.LEFT, padx=(10, 0))
        self.dossier_valide = False

        # Frame principale
        frame_principal = tk.Frame(self.root)
        frame_principal.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        # ComboBox pour sélectionner le terrain
        label_terrain = tk.Label(frame_principal, text="Sélectionner un terrain")
        label_terrain.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        self.combo_terrains = ttk.Combobox(frame_principal, values=self.terrains, state="readonly")
        self.combo_terrains.grid(row=0, column=1, padx=10, pady=10)
        self.combo_terrains.bind("<<ComboboxSelected>>", self.mettre_a_jour_listes)

        # Case à cocher "Masquer les terrains vides"
        self.check_terrains_vides = tk.Checkbutton(frame_principal, 
                                                   text="Masquer les terrains vides", 
                                                   variable=self.masquer_terrains_vides_var, 
                                                   command=self.mettre_a_jour_listes)
        self.check_terrains_vides.grid(row=0, column=2, padx=10, pady=10, sticky="w")

        # Frame pour la liste des fichiers à supprimer
        frame_supprimer = tk.Frame(frame_principal)
        frame_supprimer.grid(row=1, column=0, rowspan=2, padx=10, sticky="nsew")
        
        label_fichiers_a_supprimer = tk.Label(frame_supprimer, text="Fichiers à supprimer")
        label_fichiers_a_supprimer.pack(anchor="w")
        
        # Frame avec scrollbar pour la listbox de gauche
        frame_scroll_supprimer = tk.Frame(frame_supprimer)
        frame_scroll_supprimer.pack(fill=tk.BOTH, expand=True)
        
        scrollbar_supprimer = tk.Scrollbar(frame_scroll_supprimer)
        scrollbar_supprimer.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.listbox_fichiers_a_supprimer = tk.Listbox(frame_scroll_supprimer, height=15, width=40,
                                                       selectmode=tk.EXTENDED, exportselection=False)
        self.listbox_fichiers_a_supprimer.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.listbox_fichiers_a_supprimer.config(yscrollcommand=scrollbar_supprimer.set)
        scrollbar_supprimer.config(command=self.listbox_fichiers_a_supprimer.yview)
        self.listbox_fichiers_a_supprimer.bind("<<ListboxSelect>>", self.on_selection_fichier_supprimer)

        frame_boutons_supprimer = tk.Frame(frame_supprimer)
        frame_boutons_supprimer.pack(pady=(5, 5))
        tk.Button(frame_boutons_supprimer, text="Supprimer la sélection",
                  command=self.supprimer_selection).pack(side=tk.LEFT, padx=(0, 5))
        tk.Button(frame_boutons_supprimer, text="Supprimer tous les fichiers",
                  command=self.supprimer_tous_les_fichiers).pack(side=tk.LEFT)

        # Frame pour la liste des fichiers à restaurer
        frame_restaurer = tk.Frame(frame_principal)
        frame_restaurer.grid(row=1, column=1, rowspan=2, padx=10, sticky="nsew")
        
        label_fichiers_a_restaurer = tk.Label(frame_restaurer, text="Fichiers à restaurer")
        label_fichiers_a_restaurer.pack(anchor="w")
        
        # Frame avec scrollbar pour la listbox de droite
        frame_scroll_restaurer = tk.Frame(frame_restaurer)
        frame_scroll_restaurer.pack(fill=tk.BOTH, expand=True)
        
        scrollbar_restaurer = tk.Scrollbar(frame_scroll_restaurer)
        scrollbar_restaurer.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.listbox_fichiers_a_restaurer = tk.Listbox(frame_scroll_restaurer, height=15, width=40,
                                                       selectmode=tk.EXTENDED, exportselection=False)
        self.listbox_fichiers_a_restaurer.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.listbox_fichiers_a_restaurer.config(yscrollcommand=scrollbar_restaurer.set)
        scrollbar_restaurer.config(command=self.listbox_fichiers_a_restaurer.yview)

        frame_boutons_restaurer = tk.Frame(frame_restaurer)
        frame_boutons_restaurer.pack(pady=(5, 5))
        tk.Button(frame_boutons_restaurer, text="Restaurer la sélection",
                  command=self.restaurer_fichier_selectionne).pack(side=tk.LEFT, padx=(0, 5))
        tk.Button(frame_boutons_restaurer, text="Tout restaurer",
                  command=self.restaurer_tous_les_fichiers).pack(side=tk.LEFT)

        # Frame pour l'aperçu d'image à droite
        self.frame_apercu = tk.LabelFrame(frame_principal, text="Aperçu du fichier sélectionné")
        self.frame_apercu.config(width=TAILLE_CADRE_APERCU[0], height=TAILLE_CADRE_APERCU[1])
        self.frame_apercu.grid(row=1, column=2, rowspan=3, padx=(10, 0), pady=10, sticky="nsew")
        # Le cadre garde sa taille quel que soit son contenu, placé avec pack
        self.frame_apercu.pack_propagate(False)

        # Widget image par défaut
        self.label_apercu = tk.Label(self.frame_apercu, text="Aucun fichier sélectionné", anchor="center")
        self.label_apercu.place(relx=0.5, rely=0.5, anchor="center")

        frame_principal.grid_columnconfigure(2, weight=1)

        # Ajouter après la création des deux frames principales (supprimer et restaurer):

        # Logo en bas à gauche : celui de l'escadron du thème, ou de la 3rd Wing
        frame_logo = tk.Frame(frame_principal)
        frame_logo.grid(row=3, column=0, columnspan=2, pady=(10,0), sticky="nsew")
        self.label_logo = tk.Label(frame_logo)
        self.label_logo.pack(anchor="center", expand=True)
        self.logo_img = None
        self.logo_affiche = None

    def mettre_a_jour_listes(self, event=None):
        # Vider la zone d'aperçu
        self.vider_apercu()

        # Choisir le terrain avant de remplir les listes, pour qu'elles
        # correspondent toujours au terrain sélectionné
        terrain = self.filtrer_terrains()

        self.listbox_fichiers_a_supprimer.delete(0, tk.END)
        self.listbox_fichiers_a_restaurer.delete(0, tk.END)
        if not terrain:
            self.afficher_message(self.message_aucun_terrain(), erreur=True)
            return

        for fichier in lister_fichiers_a_supprimer(self.base_dir, terrain):
            self.listbox_fichiers_a_supprimer.insert(tk.END, fichier)
        for fichier in lister_fichiers_a_restaurer(self.base_dir, terrain):
            self.listbox_fichiers_a_restaurer.insert(tk.END, fichier)
        self.afficher_message(f"Fichiers à restaurer pour {terrain}")

    def message_aucun_terrain(self):
        if not os.path.isdir(self.dossier_dcs):
            return f"Dossier introuvable : {self.dossier_dcs}\nCliquez sur « Changer de dossier… »."
        if not os.path.isdir(self.base_dir):
            return (f"Pas de dossier Mods\\terrains dans {self.dossier_dcs}\n"
                    "Choisissez le dossier d'installation de DCS World, par exemple S:\\DCS World.")
        if not self.terrains:
            return f"Aucun terrain dans {self.base_dir}"
        return (f"Aucun terrain avec des kneeboards dans {self.base_dir}\n"
                "Vérifiez le dossier ou décochez « Masquer les terrains vides ».")

    # Demande le dossier d'installation de DCS et le mémorise. Si l'utilisateur choisit
    # Mods ou Mods\terrains, c'est le dossier de DCS au-dessus qui est retenu.
    def choisir_dossier(self):
        dossier = filedialog.askdirectory(
            parent=self.root,
            title="Choisir le dossier d'installation de DCS World",
            initialdir=self.dossier_dcs if os.path.isdir(self.dossier_dcs) else None,
            mustexist=True,
        )
        if not dossier:
            return
        self.changer_dossier(dossier_dcs_depuis(os.path.normpath(dossier)))
        try:
            enregistrer_dossier(self.dossier_dcs)
        except OSError as e:
            messagebox.showwarning("Dossier non mémorisé", f"Le dossier sera à choisir de nouveau au prochain lancement.\n\n{e}")

    def changer_dossier(self, dossier_dcs):
        self.dossier_dcs = dossier_dcs
        self.base_dir = dossier_terrains(dossier_dcs)
        self.terrains = lister_terrains(self.base_dir)
        self.label_dossier.config(text=dossier_dcs)
        self.combo_terrains.set("")
        self.afficher_etat_dossier()
        self.mettre_a_jour_listes()

    # Vérifie le dossier de DCS : renvoie le texte affiché à côté du chemin, et s'il est valide
    def etat_dossier(self):
        if not os.path.isdir(self.dossier_dcs):
            return "✖ Dossier introuvable", False
        if not os.path.isdir(self.base_dir):
            return "✖ Mods\\terrains introuvable : ce n'est pas un dossier DCS", False
        pluriel = "s" if len(self.terrains) > 1 else ""
        return f"✔ {len(self.terrains)} terrain{pluriel} trouvé{pluriel}", True

    def afficher_etat_dossier(self):
        texte, self.dossier_valide = self.etat_dossier()
        self.label_etat_dossier.config(text=texte, fg=self.palette()["succes" if self.dossier_valide else "erreur"])

    # Met à jour la ComboBox selon la case à cocher et renvoie le terrain sélectionné.
    # Si le terrain actuel n'est plus proposé, le premier de la liste est sélectionné.
    def filtrer_terrains(self):
        terrains = self.terrains
        if self.masquer_terrains_vides_var.get():
            terrains = [t for t in terrains if not terrain_vide(self.base_dir, t)]
        self.combo_terrains["values"] = terrains
        if self.combo_terrains.get() not in terrains:
            self.combo_terrains.set(terrains[0] if terrains else "")
        return self.combo_terrains.get()

    def vider_apercu(self):
        # Cette fonction va vider la zone d'aperçu avant de montrer une nouvelle image
        for widget in self.frame_apercu.winfo_children():
            widget.destroy()

        # Ajouter un texte de remplacement si nécessaire pour remplir la zone de taille fixe
        self.label_apercu = tk.Label(self.frame_apercu, text="Aucun fichier sélectionné", anchor="center")
        self.label_apercu.place(relx=0.5, rely=0.5, anchor="center")
        colorer(self.frame_apercu, self.palette())

    def supprimer_tous_les_fichiers(self):
        terrain = self.combo_terrains.get()
        if not terrain:
            return
        fichiers = lister_fichiers_a_supprimer(self.base_dir, terrain)
        if not fichiers:
            self.afficher_message(f"Aucun fichier à supprimer pour {terrain}.")
            return
        self.supprimer(terrain, fichiers)

    def supprimer_selection(self):
        terrain = self.combo_terrains.get()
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
        terrain = self.combo_terrains.get()
        selected_indices = self.listbox_fichiers_a_restaurer.curselection()
        if terrain and selected_indices:
            fichiers = [self.listbox_fichiers_a_restaurer.get(i) for i in selected_indices]
            resultat = restaurer_fichiers(fichiers, self.base_dir, terrain)
            self.mettre_a_jour_listes()
            self.afficher_resultat(resultat, "restauré(s)")

    def restaurer_tous_les_fichiers(self):
        terrain = self.combo_terrains.get()
        if not terrain:
            return
        fichiers = lister_fichiers_a_restaurer(self.base_dir, terrain)
        if not fichiers:
            self.afficher_message(f"Aucun fichier à restaurer pour {terrain}.")
            return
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
        self.message_erreur = erreur
        self.label_message.config(text=message, fg=self.palette()["erreur" if erreur else "succes"])

    # Couleurs du thème courant
    def palette(self):
        return THEMES[self.theme].palette or self.palette_classique

    # Affiche le logo, réduit à 112 px de large
    def afficher_logo(self, fichier):
        try:
            with Image.open(os.path.join(DOSSIER_LOGOS, fichier)) as img:
                self.logo_img = ImageTk.PhotoImage(ImageOps.contain(img, TAILLE_LOGO, Image.LANCZOS))
        except Exception as e:
            print(f"Erreur chargement logo {fichier} : {e}")
            self.logo_img = None
        self.label_logo.config(image=self.logo_img or "")
        self.logo_affiche = fichier

    def appliquer_theme(self, nom):
        self.theme = nom
        palette = self.palette()
        colorer(self.root, palette)
        self.label_titre.config(fg=palette["titre"])
        self.label_message.config(fg=palette["erreur" if self.message_erreur else "succes"])
        self.label_etat_dossier.config(fg=palette["succes" if self.dossier_valide else "erreur"])
        theme_ttk = "clam" if THEMES[nom].palette else self.theme_ttk_systeme
        colorer_ttk(self.root, palette, theme_ttk, (self.combo_terrains, self.combo_themes))
        self.combo_themes.set(nom)
        self.afficher_logo(THEMES[nom].logo)

    # Thème choisi dans la liste : appliqué tout de suite et mémorisé
    def theme_choisi(self, event=None):
        self.appliquer_theme(self.combo_themes.get())
        try:
            enregistrer_theme(self.theme)
        except OSError as e:
            self.afficher_message(f"Thème non mémorisé : {e}", erreur=True)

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
        self.selection_changee(self.listbox_fichiers_a_restaurer, self.listbox_fichiers_a_supprimer, DOSSIER_SAUVEGARDE)

    def on_selection_fichier_supprimer(self, event):
        self.selection_changee(self.listbox_fichiers_a_supprimer, self.listbox_fichiers_a_restaurer, DOSSIER_KNEEBOARD)

    # L'aperçu montre le fichier sélectionné : sélectionner dans une liste vide l'autre
    def selection_changee(self, listbox, autre_listbox, dossier):
        selected = listbox.curselection()
        if not selected:
            return
        autre_listbox.selection_clear(0, tk.END)
        filename = listbox.get(selected[0])
        self.afficher_apercu_fichier(os.path.join(self.base_dir, self.combo_terrains.get(), dossier, filename))

if __name__ == "__main__":
    # Création de la fenêtre principale
    root = tk.Tk()
    app = Application(root, charger_dossier(), charger_theme())

    # Centrer la fenêtre principale
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")

    # Dossier absent : le demander dès l'ouverture de la fenêtre
    if not os.path.isdir(app.base_dir):
        root.after(200, app.choisir_dossier)

    root.mainloop()
