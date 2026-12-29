import os
import sys
import tkinter as tk
import traceback
from collections import Counter
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageOps, ImageTk

from clean_kneeboard.config import (
    THEME_PAR_DEFAUT,
    charger_dossier,
    charger_prefixes,
    charger_theme,
    chemin_journal,
    completer_config,
    enregistrer_dossier,
    enregistrer_theme,
    journaliser,
)
from clean_kneeboard.metier import (
    D_ORIGINE,
    DOSSIER_KNEEBOARD,
    DOSSIER_SAUVEGARDE,
    ILLISIBLE,
    NETTOYE,
    PARTIEL,
    RIEN_A_GERER,
    SauvegardeErreur,
    compter,
    definir_prefixes_conserves,
    dossier_dcs_depuis,
    dossier_terrains,
    lister_fichiers_a_restaurer,
    lister_fichiers_a_supprimer,
    lister_fichiers_conserves,
    lister_terrains,
    nettoyer_tous_les_terrains,
    restaurer_fichiers,
    restaurer_tous_les_terrains,
    supprimer_fichiers,
)
from clean_kneeboard.themes import THEMES, colorer, colorer_ttk, palette_systeme
from clean_kneeboard.version import VERSION

TITRE = "Gestion des kneeboards de terrain"

# Images livrées avec l'application : son icône, et les logos des escadrons et de la 3rd Wing
DOSSIER_RESSOURCES = os.path.join(os.path.dirname(__file__), "ressources")
ICONE = os.path.join(DOSSIER_RESSOURCES, "icone.ico")
DOSSIER_LOGOS = os.path.join(DOSSIER_RESSOURCES, "logos")

# Taille du cadre d'aperçu, et taille maximale de l'image, qui doit laisser
# la place à la bordure et au titre du cadre
TAILLE_CADRE_APERCU = (520, 700)
TAILLE_MAX_APERCU = (500, 670)
# Cadre où tient chaque logo, quelle que soit sa forme
TAILLE_LOGO = (112, 112)
EXTENSIONS_IMAGES = (".png", ".jpg", ".jpeg")

# Statuts des terrains : dans l'ordre des totaux, avec leur nom au pluriel.
# Leur icône est dessinée par dessiner_icone : les symboles ✔ ● ◐ – de la police
# sont trop petits sous Windows.
LIBELLES = {NETTOYE: "Nettoyés", D_ORIGINE: "D'origine", PARTIEL: "Partiels", RIEN_A_GERER: "Rien à gérer",
            ILLISIBLE: "Illisibles"}
TAILLE_ICONE = 18
# Hauteur d'une ligne de la liste des terrains, pour que l'icône y tienne
HAUTEUR_LIGNE = 26
# Largeur des messages avant que la fenêtre soit affichée : ensuite, celle de leur colonne
LARGEUR_MESSAGE = 400
# Lignes visibles sans ascenseur : au moins dans la liste des terrains, qui s'étire jusqu'au logo,
# et dans celle des cartes des mods
LIGNES_TERRAINS = 15
LIGNES_MODS = 5


# Numéro de version affiché en haut à droite
def texte_version():
    return "by Tag, " + ("version de développement" if VERSION == "dev" else f"version {VERSION}")


# Agrandit ou réduit l'image pour qu'elle tienne dans l'aperçu, sans la déformer
def redimensionner_apercu(image):
    return ImageOps.contain(image, TAILLE_MAX_APERCU, Image.LANCZOS)


# Icône d'un statut, dans la couleur donnée (r, v, b) : coche, disque plein,
# disque à moitié plein, tiret, croix. Dessinée 4 fois plus grande puis réduite, pour des bords lisses.
def dessiner_icone(statut, couleur):
    grand = TAILLE_ICONE * 4
    image = Image.new("RGBA", (grand, grand), (0, 0, 0, 0))
    dessin = ImageDraw.Draw(image)
    disque = (grand * 0.15, grand * 0.15, grand * 0.85, grand * 0.85)
    if statut == NETTOYE:
        dessin.line([(grand * 0.15, grand * 0.52), (grand * 0.4, grand * 0.78), (grand * 0.88, grand * 0.2)],
                    fill=couleur, width=int(grand * 0.15), joint="curve")
    elif statut == D_ORIGINE:
        dessin.ellipse(disque, fill=couleur)
    elif statut == PARTIEL:
        dessin.ellipse(disque, outline=couleur, width=int(grand * 0.08))
        dessin.pieslice(disque, 90, 270, fill=couleur)
    elif statut == ILLISIBLE:
        for y1, y2 in ((0.2, 0.8), (0.8, 0.2)):
            dessin.line([(grand * 0.2, grand * y1), (grand * 0.8, grand * y2)], fill=couleur, width=int(grand * 0.15))
    else:
        dessin.line([(grand * 0.2, grand * 0.5), (grand * 0.8, grand * 0.5)], fill=couleur, width=int(grand * 0.1))
    return image.resize((TAILLE_ICONE, TAILLE_ICONE), Image.LANCZOS)


class SignalerErreur:
    """Affiche et journalise les erreurs imprévues des actions de l'interface.

    L'exe n'a pas de console : sans cela, une action qui échoue ne montrerait rien.
    S'utilise comme report_callback_exception de la fenêtre principale."""

    def __init__(self, root):
        self.root = root
        self.message_ouvert = False

    def __call__(self, type_erreur, erreur, trace):
        texte = "".join(traceback.format_exception(type_erreur, erreur, trace))
        if sys.stderr:  # None dans l'exe
            sys.stderr.write(texte)
        try:
            journaliser(texte)
            suite = f"Le détail est enregistré dans :\n{chemin_journal()}"
        except OSError as e:
            suite = f"Le détail n'a pas pu être enregistré : {e}"
        # Un seul message à la fois : les erreurs suivantes sont seulement journalisées
        if self.message_ouvert:
            return
        self.message_ouvert = True
        try:
            messagebox.showerror("Erreur imprévue", f"{type_erreur.__name__} : {erreur}\n\n{suite}", parent=self.root)
        except tk.TclError:
            pass  # la fenêtre est en cours de fermeture
        finally:
            self.message_ouvert = False


# Nombre de terrains de chaque statut, sous la liste des terrains
def totaux(compteurs):
    n = Counter(c.statut for c in compteurs.values())
    return {statut: n[statut] for statut in LIBELLES}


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
    def __init__(self, root, dossier_dcs, theme=THEME_PAR_DEFAUT, erreur_config=""):
        self.root = root
        # Problème des mods dans config.json, affiché tant qu'il n'y a pas d'autre message
        self.erreur_config = erreur_config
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
            self.root.iconbitmap(ICONE)
        except Exception as e:
            print(f"Erreur chargement icône : {e}")

        # Terrains, et compteurs de leurs fiches
        self.charger_terrains()
        self.compteurs = {}
        # Terrain dont les fiches sont affichées
        self.terrain_affiche = ""
        self.apercu_img = None
        # Icônes des statuts, aux couleurs du thème
        self.icones = {}

        # Création de l'interface
        self.create_widgets()

        # Mise à jour des listes (après que tout soit créé)
        self.afficher_etat_dossier()
        self.mettre_a_jour_listes()
        self.appliquer_theme(theme if theme in THEMES else THEME_PAR_DEFAUT)

    def create_widgets(self):
        # En haut : le titre à gauche, le choix du thème aligné sur la gauche de la colonne
        # des cartes, le numéro de version à droite
        self.frame_top = tk.Frame(self.root)
        self.frame_top.pack(fill=tk.X, padx=10, pady=(10, 0))
        self.frame_top.grid_columnconfigure(2, weight=1)
        self.label_titre = tk.Label(self.frame_top, text=TITRE, font=("Helvetica", 14, "bold"))
        self.label_titre.grid(row=0, column=0, sticky="w")
        ligne_theme = tk.Frame(self.frame_top)
        ligne_theme.grid(row=0, column=1, sticky="w")
        tk.Label(ligne_theme, text="Thème :").pack(side=tk.LEFT, padx=(0, 5))
        self.combo_themes = ttk.Combobox(ligne_theme, values=list(THEMES), state="readonly", width=15)
        self.combo_themes.pack(side=tk.LEFT)
        self.combo_themes.bind("<<ComboboxSelected>>", self.theme_choisi)
        self.label_version = tk.Label(self.frame_top, text=texte_version(), anchor="e")
        self.label_version.grid(row=0, column=2, sticky="e")

        # Trois colonnes : les terrains et le logo, les fiches du terrain choisi, l'aperçu.
        # Sous les fiches, les messages ; sous l'aperçu, le dossier de DCS.
        # Le bas du logo est au niveau du bouton du dossier.
        frame_principal = tk.Frame(self.root)
        frame_principal.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        frame_principal.grid_rowconfigure(0, weight=1)
        frame_principal.grid_columnconfigure(1, weight=1)
        # Les listes des cartes ont une hauteur minimale et s'étirent : c'est l'aperçu qui fixe
        # la hauteur de la fenêtre, la même pour tous les thèmes
        colonne_gauche = tk.Frame(frame_principal)
        colonne_gauche.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(0, 10))
        self.creer_colonne_terrains(colonne_gauche)
        self.creer_colonne_fiches(frame_principal)
        self.frame_fiches.bind("<Configure>", self.aligner_theme, add="+")

        # Aperçu à droite : les cartes sont en portrait
        self.frame_apercu = tk.LabelFrame(frame_principal, text="Aperçu du fichier sélectionné")
        self.frame_apercu.config(width=TAILLE_CADRE_APERCU[0], height=TAILLE_CADRE_APERCU[1])
        self.frame_apercu.grid(row=0, column=2, sticky="n")
        # Le cadre garde sa taille quel que soit son contenu, placé avec pack
        self.frame_apercu.pack_propagate(False)
        self.label_apercu = tk.Label(self.frame_apercu, text="Aucun fichier sélectionné", anchor="center")
        self.label_apercu.place(relx=0.5, rely=0.5, anchor="center")

        # En bas à gauche, centré sous les terrains : le logo de l'escadron du thème, ou de la 3rd Wing.
        # Cadre de taille fixe : la fenêtre garde sa hauteur quel que soit le logo.
        frame_logo = tk.Frame(colonne_gauche, width=TAILLE_LOGO[0], height=TAILLE_LOGO[1])
        frame_logo.pack(side=tk.BOTTOM, pady=(10, 0))
        frame_logo.pack_propagate(False)
        self.label_logo = tk.Label(frame_logo)
        self.label_logo.pack(expand=True)
        self.logo_img = None
        self.logo_affiche = None

        # Au milieu, sous les cartes : les messages. Un message long passe à la ligne, à la
        # largeur de la colonne, pour être lu en entier sans élargir la fenêtre.
        self.label_message = tk.Label(frame_principal, text="", fg="green", anchor="sw", justify="left",
                                      wraplength=LARGEUR_MESSAGE)
        self.label_message.grid(row=1, column=1, sticky="sew", padx=(0, 10), pady=(10, 0))
        self.label_message.bind("<Configure>", self.ajuster_largeur_message)

        # En bas à droite, sous l'aperçu : sur deux lignes, le dossier de DCS,
        # puis le résultat de sa vérification et le bouton pour le changer.
        # Un chemin long passe à la ligne, pour ne pas élargir la colonne.
        frame_dossier = tk.Frame(frame_principal)
        frame_dossier.grid(row=1, column=2, sticky="sew", pady=(10, 0))
        ligne_dossier = tk.Frame(frame_dossier)
        ligne_dossier.pack(fill=tk.X)
        tk.Label(ligne_dossier, text="Dossier DCS :").pack(side=tk.LEFT, anchor="n")
        self.label_dossier = tk.Label(ligne_dossier, text=self.dossier_dcs, anchor="w", justify="left",
                                      wraplength=TAILLE_CADRE_APERCU[0] - 110)
        self.label_dossier.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
        ligne_etat = tk.Frame(frame_dossier)
        ligne_etat.pack(fill=tk.X, pady=(3, 0))
        self.button_dossier = tk.Button(ligne_etat, text="Changer de dossier…", command=self.choisir_dossier)
        self.button_dossier.pack(side=tk.RIGHT)
        self.label_etat_dossier = tk.Label(ligne_etat, text="", anchor="w")
        self.label_etat_dossier.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.dossier_valide = False

    # Place le choix du thème au-dessus de la gauche de la colonne des cartes : la première
    # colonne de la ligne du haut a la largeur de la colonne des terrains. Les deux lignes
    # ont la même marge à gauche. Un titre plus large pousse le thème vers la droite.
    def aligner_theme(self, event=None):
        # À la fermeture, la ligne du haut est détruite avant la colonne des cartes
        if not self.frame_top.winfo_exists():
            return
        self.frame_top.grid_columnconfigure(0, minsize=self.frame_fiches.winfo_x())

    # Colonne de gauche : les terrains avec leur statut, les totaux, et les actions
    # sur tous les terrains
    def creer_colonne_terrains(self, parent):
        frame = tk.LabelFrame(parent, text="Terrains")
        frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # Au moins LIGNES_TERRAINS lignes ; la liste s'étire jusqu'au logo
        frame_arbre = tk.Frame(frame)
        frame_arbre.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar = tk.Scrollbar(frame_arbre)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.arbre_terrains = ttk.Treeview(frame_arbre, columns=("presentes", "retirees", "mods"),
                                           selectmode="browse", height=LIGNES_TERRAINS, yscrollcommand=scrollbar.set)
        self.arbre_terrains.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.arbre_terrains.yview)
        self.arbre_terrains.heading("#0", text="Terrain", anchor="w")
        self.arbre_terrains.column("#0", width=170, stretch=True)
        for colonne, titre in (("presentes", "DCS"), ("retirees", "Retirées"), ("mods", "Mods")):
            self.arbre_terrains.heading(colonne, text=titre)
            self.arbre_terrains.column(colonne, width=62, anchor="center", stretch=False)
        self.arbre_terrains.bind("<<TreeviewSelect>>", self.terrain_choisi)

        # Totaux par statut, sur deux colonnes
        frame_totaux = tk.Frame(frame)
        frame_totaux.pack(fill=tk.X, padx=5)
        self.labels_totaux = {}
        for i, statut in enumerate(LIBELLES):
            label = tk.Label(frame_totaux, text="", compound=tk.LEFT, anchor="w", padx=2)
            label.grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 15))
            self.labels_totaux[statut] = label
        self.check_terrains_vides = tk.Checkbutton(frame, text="Masquer les terrains sans rien à gérer",
                                                   variable=self.masquer_terrains_vides_var,
                                                   command=self.mettre_a_jour_listes)
        self.check_terrains_vides.pack(anchor="w", padx=5, pady=(5, 0))

        # Les deux boutons, centrés, sur les deux tiers de la largeur de la colonne
        frame_tout = tk.Frame(frame)
        frame_tout.pack(fill=tk.X, padx=5, pady=(10, 5))
        frame_tout.grid_columnconfigure((0, 2), weight=1, uniform="tout")
        frame_tout.grid_columnconfigure(1, weight=4, uniform="tout")
        self.bouton_nettoyer_tout = tk.Button(frame_tout, text="Nettoyer tout", command=self.nettoyer_tout)
        self.bouton_nettoyer_tout.grid(row=0, column=1, sticky="ew", pady=(0, 5))
        InfoBulle(self.bouton_nettoyer_tout,
                  "Retirer les cartes de DCS de tous les terrains, après les avoir sauvegardées.\n"
                  "Les cartes des mods sont conservées.", self.palette)
        self.bouton_restaurer_tout = tk.Button(frame_tout, text="Restaurer tout", command=self.restaurer_tout)
        self.bouton_restaurer_tout.grid(row=1, column=1, sticky="ew")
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

        # En bas, les cartes des mods installées dans Kneeboard : conservées, aucune action
        self.label_mods = tk.Label(self.frame_fiches, text="", anchor="w")
        self.label_mods.pack(fill=tk.X, padx=5, pady=(10, 0))
        self.listbox_mods = self.creer_liste(self.frame_fiches, LIGNES_MODS, etirer=False)
        self.listbox_mods.bind("<<ListboxSelect>>", self.on_selection_mod)

    # Liste avec son ascenseur. Une liste étirée prend la hauteur libre de la colonne.
    def creer_liste(self, parent, lignes=5, etirer=True):
        cadre = tk.Frame(parent)
        cadre.pack(fill=tk.BOTH, expand=etirer, padx=5, pady=(0, 5))
        scrollbar = tk.Scrollbar(cadre)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        liste = tk.Listbox(cadre, width=52, height=lignes, selectmode=tk.EXTENDED, exportselection=False,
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

        presentes, retirees, mods = [], [], []
        erreur = ""
        if terrain:
            try:
                presentes = lister_fichiers_a_supprimer(self.base_dir, terrain)
                retirees = lister_fichiers_a_restaurer(self.base_dir, terrain)
                mods = lister_fichiers_conserves(self.base_dir, terrain)
            except OSError as e:
                presentes, retirees, mods = [], [], []
                erreur = f"Lecture de {terrain} impossible : {e}"
        for liste, fichiers in ((self.listbox_fichiers_a_supprimer, presentes),
                                (self.listbox_fichiers_a_restaurer, retirees), (self.listbox_mods, mods)):
            liste.delete(0, tk.END)
            for fichier in fichiers:
                liste.insert(tk.END, fichier)
        self.frame_fiches.config(text=f"Cartes de {terrain}" if terrain else "Cartes du terrain")
        self.label_presentes.config(text=f"Cartes DCS ({len(presentes)})")
        self.label_retirees.config(text=f"Retirées ({len(retirees)})")
        self.label_mods.config(text=f"Cartes des mods ({len(mods)})")
        self.mettre_a_jour_boutons()

        if terrain:
            erreur = erreur or self.erreur_config
            self.afficher_message(erreur, erreur=bool(erreur))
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

    # Terrains du dossier de DCS. Un dossier illisible n'arrête pas l'application :
    # l'utilisateur doit pouvoir en choisir un autre.
    def charger_terrains(self):
        self.erreur_terrains = ""
        try:
            self.terrains = lister_terrains(self.base_dir)
        except OSError as e:
            self.terrains = []
            self.erreur_terrains = str(e)

    def message_aucun_terrain(self):
        if not self.dossier_dcs:
            return "Dossier de DCS World non trouvé.\nCliquez sur « Changer de dossier… » pour le choisir."
        if not os.path.isdir(self.dossier_dcs):
            return f"Dossier introuvable : {self.dossier_dcs}\nCliquez sur « Changer de dossier… »."
        if not os.path.isdir(self.base_dir):
            return (f"Pas de dossier Mods\\terrains dans {self.dossier_dcs}\n"
                    "Choisissez le dossier d'installation de DCS World, par exemple S:\\DCS World.")
        if self.erreur_terrains:
            return f"Lecture des terrains impossible : {self.erreur_terrains}\nCliquez sur « Changer de dossier… »."
        if not self.terrains:
            return f"Aucun terrain dans {self.base_dir}"
        return (f"Aucun terrain avec des kneeboards dans {self.base_dir}\n"
                "Vérifiez le dossier ou décochez « Masquer les terrains sans rien à gérer ».")

    # À l'ouverture, sans dossier utilisable : le demander. Si aucun dossier n'est mémorisé
    # ni trouvé dans le registre, une erreur explique d'abord pourquoi.
    def demander_dossier(self):
        if not self.dossier_dcs:
            messagebox.showerror("Dossier de DCS World non trouvé",
                                 "L'installation de DCS World n'a pas été trouvée sur ce PC.\n\n"
                                 "Choisissez vous-même son dossier d'installation, celui qui contient Mods\\terrains.",
                                 parent=self.root)
        self.choisir_dossier()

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
            messagebox.showwarning("Dossier non mémorisé",
                                   f"Le dossier sera à choisir de nouveau au prochain lancement.\n\n{e}")

    def changer_dossier(self, dossier_dcs):
        self.dossier_dcs = dossier_dcs
        self.base_dir = dossier_terrains(dossier_dcs)
        self.charger_terrains()
        self.label_dossier.config(text=dossier_dcs)
        self.afficher_etat_dossier()
        self.mettre_a_jour_listes()

    # Vérifie le dossier de DCS : renvoie le texte affiché à côté du chemin, et s'il est valide
    def etat_dossier(self):
        if not self.dossier_dcs:
            return "✖ Aucun dossier choisi", False
        if not os.path.isdir(self.dossier_dcs):
            return "✖ Dossier introuvable", False
        if not os.path.isdir(self.base_dir):
            return "✖ Mods\\terrains introuvable : ce n'est pas un dossier DCS", False
        if self.erreur_terrains:
            return "✖ Mods\\terrains ne peut pas être lu", False
        pluriel = "s" if len(self.terrains) > 1 else ""
        texte = f"✔ {len(self.terrains)} terrain{pluriel} trouvé{pluriel}"
        if self.terrains:
            # Terrains avec des cartes de DCS, présentes ou retirées
            avec_cartes = sum(compter(self.base_dir, t).statut not in (RIEN_A_GERER, ILLISIBLE) for t in self.terrains)
            texte += f", {avec_cartes or 'aucun'} avec des cartes"
        return texte, True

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
            arbre.item(t, text=f" {t}", image=self.icones.get(c.statut, ""), tags=(c.statut,),
                       values=("?", "?", "?") if c.erreur else (c.presentes, c.retirees, c.mods))
        for statut, nombre in totaux(self.compteurs).items():
            self.labels_totaux[statut].config(text=f"{LIBELLES[statut]} : {nombre}", image=self.icones.get(statut, ""))
        # Cas rare : le total des terrains illisibles n'est affiché que s'il y en a
        if any(c.erreur for c in self.compteurs.values()):
            self.labels_totaux[ILLISIBLE].grid()
        else:
            self.labels_totaux[ILLISIBLE].grid_remove()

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

    def afficher_message(self, message, erreur=False):
        self.message_erreur = erreur
        self.label_message.config(text=message, fg=self.palette()["erreur" if erreur else "succes"])
        self.agrandir_si_besoin()

    # Le message passe à la ligne à la largeur de sa colonne
    def ajuster_largeur_message(self, event):
        largeur = max(event.width - 4, 100)
        if int(self.label_message.cget("wraplength")) != largeur:
            self.label_message.config(wraplength=largeur)

    # Une fois la fenêtre ouverte, sa taille est fixée : un message sur plusieurs lignes
    # serait coupé. La fenêtre s'agrandit alors en hauteur pour qu'il soit lu en entier.
    def agrandir_si_besoin(self):
        if not self.root.winfo_ismapped():
            return
        self.root.update_idletasks()
        besoin = self.root.winfo_reqheight()
        if besoin > self.root.winfo_height():
            self.root.geometry(f"{self.root.winfo_width()}x{besoin}")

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
        ttk.Style(self.root).configure("Treeview", rowheight=HAUTEUR_LIGNE)
        self.combo_themes.set(nom)
        self.afficher_logo(THEMES[nom].logo)
        self.dessiner_icones()

    # Icônes des statuts : la coche dans la couleur de réussite, la croix dans celle des erreurs,
    # les autres dans celle du texte
    def dessiner_icones(self):
        palette = self.palette()
        for statut in LIBELLES:
            couleur = palette[{NETTOYE: "succes", ILLISIBLE: "erreur"}.get(statut, "texte")]
            rvb = tuple(c // 257 for c in self.root.winfo_rgb(couleur))
            self.icones[statut] = ImageTk.PhotoImage(dessiner_icone(statut, rvb))
        for terrain in self.arbre_terrains.get_children():
            self.arbre_terrains.item(terrain, image=self.icones[self.compteurs[terrain].statut])
        for statut, label in self.labels_totaux.items():
            label.config(image=self.icones[statut])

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


# Ouvre l'application, et rend la main à sa fermeture
def lancer():
    # Création de la fenêtre principale
    root = tk.Tk()
    root.report_callback_exception = SignalerErreur(root)
    try:
        completer_config()
    except OSError as e:
        print(f"config.json non complété : {e}")
    prefixes, erreur_config = charger_prefixes()
    definir_prefixes_conserves(prefixes)
    app = Application(root, charger_dossier(), charger_theme(), erreur_config)

    # Centrer la fenêtre principale
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")

    # Dossier absent : le demander dès l'ouverture de la fenêtre
    if not os.path.isdir(app.base_dir):
        root.after(200, app.demander_dossier)

    root.mainloop()
