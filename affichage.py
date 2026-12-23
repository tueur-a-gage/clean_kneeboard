import os
from collections import Counter
from PIL import Image, ImageOps, ImageTk
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from config import THEME_PAR_DEFAUT, charger_dossier, charger_theme, enregistrer_dossier, enregistrer_theme
from metier import (
    D_ORIGINE,
    DOSSIER_KNEEBOARD,
    DOSSIER_SAUVEGARDE,
    NETTOYE,
    PARTIEL,
    RIEN_A_GERER,
    SauvegardeErreur,
    compter,
    dossier_dcs_depuis,
    dossier_terrains,
    lister_fichiers_a_restaurer,
    lister_fichiers_a_supprimer,
    lister_terrains,
    nettoyer_tous_les_terrains,
    restaurer_fichiers,
    restaurer_tous_les_terrains,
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

# Symbole de chaque statut de terrain, dans la liste des terrains et dans les totaux
SYMBOLES = {NETTOYE: "✔", D_ORIGINE: "●", PARTIEL: "◐", RIEN_A_GERER: "–"}


# Numéro de version affiché en bas à droite
def texte_version():
    return "version de développement" if VERSION == "dev" else f"v{VERSION}"


# Agrandit ou réduit l'image pour qu'elle tienne dans l'aperçu, sans la déformer
def redimensionner_apercu(image):
    return ImageOps.contain(image, TAILLE_MAX_APERCU, Image.LANCZOS)


# Nombre de terrains de chaque statut, sous la liste des terrains
def texte_totaux(compteurs):
    n = Counter(c.statut for c in compteurs.values())
    return (f"{SYMBOLES[NETTOYE]} Nettoyés : {n[NETTOYE]}    {SYMBOLES[D_ORIGINE]} D'origine : {n[D_ORIGINE]}\n"
            f"{SYMBOLES[PARTIEL]} Partiels : {n[PARTIEL]}    {SYMBOLES[RIEN_A_GERER]} Rien à gérer : {n[RIEN_A_GERER]}")


class InfoBulle:
    """Bulle d'aide affichée au survol d'un widget, aux couleurs du thème."""

    DELAI = 500  # millisecondes

    def __init__(self, widget, texte, palette):
        self.widget = widget
        self.texte = texte
        self.palette = palette  # fonction qui renvoie les couleurs du thème courant
        self.fenetre = None
        self.attente = None
        widget.bind("<Enter>", self.programmer, add="+")
        widget.bind("<Leave>", self.cacher, add="+")
        widget.bind("<ButtonPress>", self.cacher, add="+")

    def programmer(self, event=None):
        self.annuler()
        self.attente = self.widget.after(self.DELAI, self.montrer)

    def annuler(self):
        if self.attente:
            self.widget.after_cancel(self.attente)
            self.attente = None

    def montrer(self):
        self.attente = None
        p = self.palette()
        self.fenetre = tk.Toplevel(self.widget)
        self.fenetre.wm_overrideredirect(True)
        x = self.widget.winfo_rootx() + 10
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.fenetre.wm_geometry(f"+{x}+{y}")
        tk.Label(self.fenetre, text=self.texte, background=p["surface"], foreground=p["texte"],
                 relief="solid", borderwidth=1, padx=6, pady=2).pack()

    def cacher(self, event=None):
        self.annuler()
        if self.fenetre:
            self.fenetre.destroy()
            self.fenetre = None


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

        # Terrains, et compteurs de leurs fiches
        self.terrains = lister_terrains(self.base_dir)
        self.compteurs = {}
        # Terrain dont les fiches sont affichées
        self.terrain_affiche = ""
        self.apercu_img = None

        # Création de l'interface
        self.create_widgets()

        # Mise à jour des listes (après que tout soit créé)
        self.afficher_etat_dossier()
        self.mettre_a_jour_listes()
        self.appliquer_theme(theme if theme in THEMES else THEME_PAR_DEFAUT)

    def create_widgets(self):
        # Frame pour le haut (titre + choix du thème)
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

        # Trois colonnes : les terrains, les fiches du terrain choisi, l'aperçu
        frame_principal = tk.Frame(self.root)
        frame_principal.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        frame_principal.grid_rowconfigure(0, weight=1)
        frame_principal.grid_columnconfigure(1, weight=1)
        # Les listes ont une petite hauteur minimale et s'étirent : c'est l'aperçu qui fixe
        # la hauteur de la fenêtre, la même pour tous les thèmes
        self.creer_colonne_terrains(frame_principal)
        self.creer_colonne_fiches(frame_principal)

        # Aperçu à droite, sur toute la hauteur : les fiches sont en portrait
        self.frame_apercu = tk.LabelFrame(frame_principal, text="Aperçu du fichier sélectionné")
        self.frame_apercu.config(width=TAILLE_CADRE_APERCU[0], height=TAILLE_CADRE_APERCU[1])
        self.frame_apercu.grid(row=0, column=2, sticky="ns")
        # Le cadre garde sa taille quel que soit son contenu, placé avec pack
        self.frame_apercu.pack_propagate(False)
        self.label_apercu = tk.Label(self.frame_apercu, text="Aucun fichier sélectionné", anchor="center")
        self.label_apercu.place(relx=0.5, rely=0.5, anchor="center")

        # En bas : le logo de l'escadron du thème, ou de la 3rd Wing, les messages,
        # et le numéro de version à droite
        frame_bas = tk.Frame(self.root)
        frame_bas.pack(fill=tk.X, padx=10, pady=(0, 10))
        # Cadre de taille fixe : la fenêtre garde sa hauteur quel que soit le logo
        frame_logo = tk.Frame(frame_bas, width=TAILLE_LOGO[0], height=TAILLE_LOGO[1])
        frame_logo.pack(side=tk.LEFT)
        frame_logo.pack_propagate(False)
        self.label_logo = tk.Label(frame_logo)
        self.label_logo.pack(expand=True)
        self.logo_img = None
        self.logo_affiche = None
        self.label_version = tk.Label(frame_bas, text=texte_version(), anchor="e")
        self.label_version.pack(side=tk.RIGHT, anchor="s")
        self.label_message = tk.Label(frame_bas, text="", fg="green", anchor="w", justify="left")
        self.label_message.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 0))

    # Colonne de gauche : les terrains avec leur statut, les totaux, et les actions
    # sur tous les terrains
    def creer_colonne_terrains(self, parent):
        frame = tk.LabelFrame(parent, text="Terrains")
        frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        frame_arbre = tk.Frame(frame)
        frame_arbre.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar = tk.Scrollbar(frame_arbre)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.arbre_terrains = ttk.Treeview(frame_arbre, columns=("presentes", "retirees", "mods"),
                                           selectmode="browse", height=5, yscrollcommand=scrollbar.set)
        self.arbre_terrains.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.arbre_terrains.yview)
        self.arbre_terrains.heading("#0", text="Terrain", anchor="w")
        self.arbre_terrains.column("#0", width=170, stretch=True)
        for colonne, titre in (("presentes", "DCS"), ("retirees", "Retirées"), ("mods", "Mods")):
            self.arbre_terrains.heading(colonne, text=titre)
            self.arbre_terrains.column(colonne, width=62, anchor="center", stretch=False)
        self.arbre_terrains.bind("<<TreeviewSelect>>", self.terrain_choisi)

        self.label_totaux = tk.Label(frame, text="", justify="left", anchor="w")
        self.label_totaux.pack(fill=tk.X, padx=5)
        self.check_terrains_vides = tk.Checkbutton(frame, text="Masquer les terrains sans rien à gérer",
                                                   variable=self.masquer_terrains_vides_var,
                                                   command=self.mettre_a_jour_listes)
        self.check_terrains_vides.pack(anchor="w", padx=5, pady=(5, 0))

        self.bouton_nettoyer_tout = tk.Button(frame, text="Nettoyer tout", command=self.nettoyer_tout)
        self.bouton_nettoyer_tout.pack(fill=tk.X, padx=5, pady=(10, 5))
        InfoBulle(self.bouton_nettoyer_tout,
                  "Retirer les cartes de DCS de tous les terrains, après les avoir sauvegardées.\n"
                  "Les cartes des mods sont conservées.", self.palette)
        self.bouton_restaurer_tout = tk.Button(frame, text="Restaurer tout", command=self.restaurer_tout)
        self.bouton_restaurer_tout.pack(fill=tk.X, padx=5, pady=(0, 5))
        InfoBulle(self.bouton_restaurer_tout, "Remettre les cartes d'origine de DCS sur tous les terrains.",
                  self.palette)

    # Colonne du milieu : les fiches de DCS du terrain choisi au-dessus, les fiches
    # retirées en dessous, et entre les deux les boutons qui les font passer de l'une à l'autre
    def creer_colonne_fiches(self, parent):
        self.frame_fiches = tk.LabelFrame(parent, text="Cartes du terrain")
        self.frame_fiches.grid(row=0, column=1, sticky="nsew", padx=(0, 10))

        self.label_presentes = tk.Label(self.frame_fiches, text="", anchor="w")
        self.label_presentes.pack(fill=tk.X, padx=5, pady=(5, 0))
        self.listbox_fichiers_a_supprimer = self.creer_liste(self.frame_fiches)
        self.listbox_fichiers_a_supprimer.bind("<<ListboxSelect>>", self.on_selection_fichier_supprimer)

        frame_boutons = tk.Frame(self.frame_fiches)
        frame_boutons.pack(pady=5)
        boutons = (
            ("bouton_retirer_selection", "▼", self.supprimer_selection,
             "Retirer les cartes sélectionnées, après les avoir sauvegardées"),
            ("bouton_retirer_tout", "▼▼", self.supprimer_tous_les_fichiers,
             "Retirer toutes les cartes de DCS de ce terrain, après les avoir sauvegardées"),
            ("bouton_remettre_selection", "▲", self.restaurer_fichier_selectionne,
             "Remettre les cartes sélectionnées"),
            ("bouton_remettre_tout", "▲▲", self.restaurer_tous_les_fichiers,
             "Remettre toutes les cartes retirées de ce terrain"),
        )
        for attribut, texte, commande, aide in boutons:
            bouton = tk.Button(frame_boutons, text=texte, width=4, command=commande)
            bouton.pack(side=tk.LEFT, padx=3)
            InfoBulle(bouton, aide, self.palette)
            setattr(self, attribut, bouton)

        self.label_retirees = tk.Label(self.frame_fiches, text="", anchor="w")
        self.label_retirees.pack(fill=tk.X, padx=5)
        self.listbox_fichiers_a_restaurer = self.creer_liste(self.frame_fiches)
        self.listbox_fichiers_a_restaurer.bind("<<ListboxSelect>>", self.on_selection_fichier_restaurer)

    def creer_liste(self, parent):
        cadre = tk.Frame(parent)
        cadre.pack(fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))
        scrollbar = tk.Scrollbar(cadre)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        liste = tk.Listbox(cadre, width=40, height=5, selectmode=tk.EXTENDED, exportselection=False,
                           yscrollcommand=scrollbar.set)
        liste.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=liste.yview)
        return liste

    def terrain_selectionne(self):
        selection = self.arbre_terrains.selection()
        return selection[0] if selection else ""

    # Terrain choisi dans la liste. La liste se met aussi à jour elle-même
    # (après une action, par exemple) : seul un nouveau terrain recharge les fiches.
    def terrain_choisi(self, event=None):
        terrain = self.terrain_selectionne()
        if terrain and terrain != self.terrain_affiche:
            self.mettre_a_jour_listes()

    def choisir_terrain(self, terrain):
        self.arbre_terrains.selection_set(terrain)
        self.terrain_choisi()

    # Recompte les fiches de tous les terrains, puis affiche celles du terrain choisi
    def mettre_a_jour_listes(self, event=None):
        self.vider_apercu()

        # Choisir le terrain avant de remplir les listes, pour qu'elles
        # correspondent toujours au terrain sélectionné
        terrain = self.filtrer_terrains()
        self.terrain_affiche = terrain

        self.listbox_fichiers_a_supprimer.delete(0, tk.END)
        self.listbox_fichiers_a_restaurer.delete(0, tk.END)
        presentes, retirees = [], []
        if terrain:
            presentes = lister_fichiers_a_supprimer(self.base_dir, terrain)
            retirees = lister_fichiers_a_restaurer(self.base_dir, terrain)
        for fichier in presentes:
            self.listbox_fichiers_a_supprimer.insert(tk.END, fichier)
        for fichier in retirees:
            self.listbox_fichiers_a_restaurer.insert(tk.END, fichier)
        self.frame_fiches.config(text=f"Cartes de {terrain}" if terrain else "Cartes du terrain")
        self.label_presentes.config(text=f"Cartes DCS ({len(presentes)})")
        self.label_retirees.config(text=f"Retirées ({len(retirees)})")
        self.mettre_a_jour_boutons()

        if terrain:
            self.afficher_message("")
        else:
            self.afficher_message(self.message_aucun_terrain(), erreur=True)

    # Les actions impossibles sont grisées
    def mettre_a_jour_boutons(self):
        def etat(possible):
            return tk.NORMAL if possible else tk.DISABLED

        presentes, retirees = self.listbox_fichiers_a_supprimer, self.listbox_fichiers_a_restaurer
        self.bouton_retirer_selection.config(state=etat(presentes.curselection()))
        self.bouton_retirer_tout.config(state=etat(presentes.size()))
        self.bouton_remettre_selection.config(state=etat(retirees.curselection()))
        self.bouton_remettre_tout.config(state=etat(retirees.size()))
        self.bouton_nettoyer_tout.config(state=etat(any(c.presentes for c in self.compteurs.values())))
        self.bouton_restaurer_tout.config(state=etat(any(c.retirees for c in self.compteurs.values())))

    def message_aucun_terrain(self):
        if not os.path.isdir(self.dossier_dcs):
            return f"Dossier introuvable : {self.dossier_dcs}\nCliquez sur « Changer de dossier… »."
        if not os.path.isdir(self.base_dir):
            return (f"Pas de dossier Mods\\terrains dans {self.dossier_dcs}\n"
                    "Choisissez le dossier d'installation de DCS World, par exemple S:\\DCS World.")
        if not self.terrains:
            return f"Aucun terrain dans {self.base_dir}"
        return (f"Aucun terrain avec des kneeboards dans {self.base_dir}\n"
                "Vérifiez le dossier ou décochez « Masquer les terrains sans rien à gérer ».")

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

    # Recompte les fiches de chaque terrain et remplit la liste des terrains, selon la
    # case à cocher. Renvoie le terrain sélectionné : si le terrain actuel n'est plus
    # proposé, le premier de la liste.
    def filtrer_terrains(self):
        self.compteurs = {t: compter(self.base_dir, t) for t in self.terrains}
        terrains = self.terrains
        if self.masquer_terrains_vides_var.get():
            terrains = [t for t in terrains if self.compteurs[t].statut != RIEN_A_GERER]

        terrain = self.terrain_selectionne()
        arbre = self.arbre_terrains
        if list(arbre.get_children()) != terrains:
            arbre.delete(*arbre.get_children())
            for t in terrains:
                arbre.insert("", tk.END, iid=t)
        for t in terrains:
            c = self.compteurs[t]
            arbre.item(t, text=f"{SYMBOLES[c.statut]}  {t}", values=(c.presentes, c.retirees, c.mods))
        self.label_totaux.config(text=texte_totaux(self.compteurs))

        if terrain not in terrains:
            terrain = terrains[0] if terrains else ""
        if terrain and arbre.selection() != (terrain,):
            arbre.selection_set(terrain)
        if terrain:
            arbre.see(terrain)
        return terrain

    def vider_apercu(self):
        # Cette fonction va vider la zone d'aperçu avant de montrer une nouvelle image
        for widget in self.frame_apercu.winfo_children():
            widget.destroy()

        # Ajouter un texte de remplacement si nécessaire pour remplir la zone de taille fixe
        self.label_apercu = tk.Label(self.frame_apercu, text="Aucun fichier sélectionné", anchor="center")
        self.label_apercu.place(relx=0.5, rely=0.5, anchor="center")
        colorer(self.frame_apercu, self.palette())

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

    # Affiche le logo, réduit pour tenir dans TAILLE_LOGO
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
        colorer_ttk(self.root, palette, theme_ttk, (self.combo_themes,))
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

    # L'aperçu montre le fichier sélectionné : sélectionner dans une liste vide l'autre.
    # Les boutons suivent la sélection.
    def selection_changee(self, listbox, autre_listbox, dossier):
        selected = listbox.curselection()
        if selected:
            autre_listbox.selection_clear(0, tk.END)
            filename = listbox.get(selected[0])
            self.afficher_apercu_fichier(os.path.join(self.base_dir, self.terrain_selectionne(), dossier, filename))
        self.mettre_a_jour_boutons()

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
