"""Construction de la fenêtre principale : colonnes, listes, boutons et zone des messages."""
import tkinter as tk
from tkinter import ttk

from clean_kneeboard.images import TAILLE_CADRE_APERCU, TAILLE_LOGO
from clean_kneeboard.infobulle import InfoBulle
from clean_kneeboard.metier import D_ORIGINE, ILLISIBLE, NETTOYE, PARTIEL, RIEN_A_GERER
from clean_kneeboard.themes import THEMES
from clean_kneeboard.version import VERSION

TITRE = "Gestion des kneeboards de terrain"

# Statuts des terrains : dans l'ordre des totaux, avec leur nom au pluriel.
# Leur icône est dessinée par dessiner_icone : les symboles ✔ ● ◐ – de la police
# sont trop petits sous Windows.
LIBELLES = {NETTOYE: "Nettoyés", D_ORIGINE: "D'origine", PARTIEL: "Partiels", RIEN_A_GERER: "Rien à gérer",
            ILLISIBLE: "Illisibles"}
# Largeur des messages avant que la fenêtre soit affichée : ensuite, celle de leur colonne
LARGEUR_MESSAGE = 400
# Lignes visibles sans ascenseur : au moins dans la liste des terrains, qui s'étire jusqu'au logo,
# et dans celle des cartes des mods
LIGNES_TERRAINS = 15
LIGNES_MODS = 5


# Numéro de version affiché en haut à droite
def texte_version():
    return "by Tag, " + ("version de développement" if VERSION == "dev" else f"version {VERSION}")


class Fenetre:
    """Partie d'Application qui crée les widgets et affiche les messages."""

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
