# Règles pour les agents

Ces règles s'appliquent à tout agent (Claude Code, Codex, Copilot…) qui travaille sur ce dépôt.

## Le projet

Application Tkinter pour Windows qui nettoie et restaure les kneeboards des terrains de DCS World.

Le code est dans le paquet `src/clean_kneeboard/` :

- `metier.py` : opérations sur les fichiers, sans dépendance à Tkinter
- `detection.py` : recherche du dossier de DCS dans le registre de Windows, en lecture seule
- `mods.py` : mods connus et conversion de l'ancienne liste de préfixes, sans dépendance à Tkinter
- `config.py` : lecture et écriture de `config.json`, journal des erreurs
- `installation.py` : dossier de DCS, ses terrains et les textes qui décrivent son état, sans dépendance à Tkinter
- `chemins.py` : emplacement des images
- `lancement.py` : ouverture de l'application, appelée par `__main__.py`
- `interface/` : interface Tkinter
  - `application.py` : assemble les panneaux et relie leurs actions à `metier.py`
  - `entete.py`, `panneau_terrains.py`, `panneau_cartes.py`, `apercu.py`, `logo.py`, `messages.py`, `panneau_dossier.py`, `fenetre_mods.py` : un panneau par module
  - `apparence.py`, `themes.py`, `icones.py`, `infobulle.py` : couleurs, dessin et bulles d'aide
  - `resultats.py`, `signalement.py` : texte du résultat d'une action, erreurs imprévues
- `ressources/` : images livrées dans l'exe

Les panneaux ne se connaissent pas entre eux et n'utilisent pas `Application` : ils reçoivent à leur création les fonctions à appeler. Une nouvelle partie de l'interface suit ce modèle, avec un fichier de test à son nom.

Le reste du dépôt :

- `tests/` : tests `pytest`
- `scripts/` : génération de l'exe, téléchargement d'une release, numéro de version et icône
- `distribution/CleanKneeboard.spec` : seule configuration PyInstaller, utilisée par `scripts/build.bat` et par GitHub Actions
- `pyproject.toml` : configuration de `pytest` et de `ruff`

Le développement se fait sous Linux/WSL. L'exe Windows est généré uniquement par GitHub Actions (`.github/workflows/build.yml`).

`README.md` s'adresse aux utilisateurs de l'exe, `CONTRIBUTING.md` à ceux qui modifient le code : ne pas mettre d'information de développement dans le README.

## Langue

Tout est en français : identifiants, commentaires, messages de l'interface, messages de commit, issues et pull requests.

## Sécurité des fichiers de l'utilisateur

L'application agit sur l'installation DCS réelle de l'utilisateur. Une erreur peut faire perdre des fichiers.

- Ne jamais supprimer un fichier de `Kneeboard` sans l'avoir sauvegardé dans `Kneeboard_origin`.
- Une carte présente dans `Kneeboard` fait foi : DCS gère ses cartes. Ne jamais la remplacer par sa sauvegarde, qui est alors périmée. Aucun historique des versions n'est conservé.
- N'écraser une sauvegarde de `Kneeboard_origin` que si elle est périmée, une fois la nouvelle copie vérifiée identique.
- Ne supprimer une sauvegarde de `Kneeboard_origin` qu'après sa restauration, une fois la copie dans `Kneeboard` vérifiée identique, ou si elle est périmée. Le dossier `Kneeboard_origin` n'est supprimé que s'il est vide.
- Ne jamais lancer l'application ni un test sur un vrai dossier DCS : les tests utilisent `tmp_path`.
- Les fiches des mods, dont le nom commence par le préfixe d'un mod actif de la liste `mods` (`config.json`), sont conservées lors de la suppression. Seule la liste livrée, `MODS_LIVRES` dans `mods.py`, contient des préfixes : elle est écrite dans `config.json` s'il n'a pas de liste, sans aucun mod actif, et un mod que l'utilisateur en retire ne revient pas. Si aucun mod n'est actif, la ligne du haut de la fenêtre le signale en rouge, sans bloquer les actions.

## Tests

- `python -m pytest` et `ruff check .` doivent passer avant tout commit.
- Chaque correction de bug s'accompagne d'un test qui échoue sans la correction.
- Les tests de l'interface sont ignorés sans affichage graphique ; ils tournent sous Windows dans GitHub Actions. Sous Windows et dans GitHub Actions, une fenêtre Tk qui ne s'ouvre pas fait échouer le test au lieu de l'ignorer.
- Ce qui n'a pas été vérifié sous Windows est signalé comme tel dans la pull request.

## Git et GitHub

- Ne jamais commiter directement sur `main` : créer une branche (`fix/…`, `feat/…`, `build/…`, `docs/…`) et ouvrir une pull request.
- Traiter une seule pull request à la fois : ne pas commencer la suivante tant que l'utilisateur n'a pas fusionné ou fermé celle en cours. Si deux pull requests doivent malgré tout coexister, créer chaque branche à partir de `origin/main` à jour, jamais à partir de l'autre branche.
- Avant de fusionner une pull request, si `main` a avancé depuis la création de sa branche : `git fetch origin`, `git rebase origin/main`, résoudre les conflits, relancer les tests, puis `git push --force-with-lease`. Attendre la réussite de GitHub Actions sur le nouveau dernier commit.
- Une pull request référence ses issues (`Fixes #n`) et porte les mêmes labels.
- Le titre d'une pull request commence par son numéro : `#14 : Ajouter les règles pour les agents`. Après `gh pr create`, ajouter le préfixe avec `gh api -X PATCH repos/tueur-a-gage/clean_kneeboard/pulls/<n> -f title="#<n> : …"` (`gh pr edit` échoue sur ce dépôt).
- Les messages de commit suivent le même format, `#<numéro de la PR> : texte`. Avant le premier commit d'une branche, prévoir le numéro de la future PR : le dernier numéro d'issue ou de PR du dépôt, plus un.
- Ne pas regrouper ni réécrire les commits d'une branche déjà poussée : ils gardent l'historique du travail sur la PR. Deux exceptions : le rebase sur `origin/main` avant la fusion, et renommer le premier commit si le numéro prévu n'est pas celui de la PR.
- Fusionner en « squash » avec `gh pr merge <n> --squash --subject "#<n> : titre de la PR" --match-head-commit <sha>`, la seule méthode autorisée sur le dépôt, après la réussite de GitHub Actions sur le dernier commit. La PR arrive sur `main` en un seul commit, sans commit de merge, qui liste les commits de la branche. `--subject` est indispensable : sans lui, GitHub ajoute « (#<n>) » à la fin du titre.
- Ne pas supprimer les branches, ni locales ni distantes : l'utilisateur s'en charge.
- Ne jamais réécrire l'historique de `main`. Les commits déjà présents, y compris les anciens commits de merge, restent tels quels.
- Ne fusionner une pull request, créer un tag ou publier une release qu'à la demande explicite de l'utilisateur.
- Tout problème trouvé et non corrigé immédiatement devient une issue, avec un label de type (`bug`, `enhancement`, `documentation`), un label de priorité (`priorité: haute`, `priorité: moyenne`, `priorité: basse`) et, si besoin, un label de domaine (`perte de données`, `interface`, `qualité`, `build`).
- Avant de créer une issue, vérifier qu'elle n'existe pas déjà.
- `gh` n'applique pas les modèles de `.github/` quand le texte est fourni : en reprendre les rubriques.

## Fichiers

- Les fichiers de texte sont en LF, sauf les `.bat`, en CRLF : `.gitattributes` s'en charge.
- Les dépendances ont des versions fixées : celles de l'application dans `requirements.txt`, les outils de développement dans `requirements-dev.txt`.
- Dans les workflows, chaque action est fixée par l'empreinte de son commit, avec sa version en commentaire. Dependabot propose les mises à jour ; renommer ses pull requests au format du dépôt.
- `pip-audit` cherche les vulnérabilités des dépendances (`.github/workflows/securite.yml`). N'ignorer une alerte que si l'application n'est pas concernée, avec la raison en commentaire et une issue. Dans le même workflow, CodeQL analyse le code et les workflows ; la même règle vaut pour ses alertes, affichées dans l'onglet Security.

## Versions

- `CHANGELOG.md` est organisé par version. Chaque pull request ajoute sa ligne dans « Non publié », avec un lien vers ses issues et vers elle-même, dans les mots de l'utilisateur.
- Avant de créer un tag, une pull request renomme « Non publié » avec le numéro et la date de la version, puis ouvre une nouvelle section « Non publié » vide.
- Une version se publie en poussant un tag `vX.Y.Z` sur un commit de `main` ; ailleurs, GitHub Actions refuse de la publier. GitHub Actions reporte le numéro dans l'exe et publie la release.
- `./scripts/update-exe.sh` télécharge l'exe d'une release dans le dossier Windows de l'utilisateur, désigné par le lien symbolique `windows-folder`. Ce lien n'est pas commité : ne jamais écrire le chemin de ce dossier dans le dépôt.
