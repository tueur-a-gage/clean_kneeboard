"""Signalement des erreurs imprévues : message à l'utilisateur et journal."""
import sys
import tkinter as tk
import traceback
from tkinter import messagebox

from clean_kneeboard.config import chemin_journal, journaliser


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
