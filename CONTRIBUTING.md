# Contribuer à clean_kneeboard

Ce document s'adresse à ceux qui veulent modifier l'application. Son utilisation est décrite dans le [README](README.md).

## Proposer une modification

1. Pour un bug ou une idée, vérifier d'abord qu'une [issue](../../issues) n'existe pas déjà, sinon en ouvrir une avec le modèle proposé. Pour une faille de sécurité, suivre la [politique de sécurité](SECURITY.md).
2. Créer une branche à partir de `main`.
3. Faire la modification, avec un test. Pour un bug, le test doit échouer sans la correction.
4. Vérifier que `python -m pytest` et `ruff check .` passent.
5. Ajouter une ligne dans la section « Non publié » du [journal des modifications](CHANGELOG.md).
6. Ouvrir une pull request vers `main`. GitHub Actions y relance les contrôles sous Windows.

Tout est en français : code, commentaires, messages de commit, issues et pull requests.

**Ne jamais essayer une modification sur une vraie installation de DCS** : l'application supprime des fichiers. Utiliser un dossier factice qui contient `Mods\terrains\<terrain>\Kneeboard`.

Les règles détaillées, notamment celles qui protègent les fichiers de l'utilisateur, sont dans [AGENTS.md](AGENTS.md). Elles s'appliquent aux personnes comme aux agents.

## Organisation du code

Le code est dans le paquet `src/clean_kneeboard/` :

| Fichier | Rôle |
|---|---|
| `__main__.py` | point d'entrée |
| `metier.py` | opérations sur les fichiers, sans dépendance à l'interface |
| `installation.py` | dossier de DCS, ses terrains et les textes qui décrivent son état |
| `chemins.py` | emplacement des images |
| `lancement.py` | ouverture de l'application |
| `interface/` | interface Tkinter, voir ci-dessous |
| `config.py` | lecture et écriture de `config.json`, journal des erreurs |
| `mods.py` | mods connus et conversion de l'ancienne liste de préfixes |
| `detection.py` | recherche du dossier de DCS dans le registre de Windows |
| `version.py` | numéro de version affiché |
| `ressources/` | icône et logos, livrés dans l'exe |

Dans `interface/`, `application.py` assemble les panneaux et relie leurs actions aux opérations de `metier.py`. Chaque panneau est un composant autonome : il ne connaît ni les autres panneaux ni `Application`, et reçoit à sa création les fonctions à appeler. Il se teste donc seul.

| Fichier | Rôle |
|---|---|
| `application.py` | fenêtre principale |
| `entete.py` | titre, choix du thème, bouton des mods, alerte sans mod configuré et version |
| `panneau_terrains.py` | liste des terrains, totaux, « Nettoyer tout » et « Restaurer tout » |
| `panneau_cartes.py` | listes des fiches du terrain et leurs boutons |
| `apercu.py` | aperçu de la fiche sélectionnée |
| `logo.py` | logo de l'escadron |
| `messages.py` | zone des messages |
| `panneau_dossier.py` | dossier de DCS et fenêtre pour le choisir |
| `fenetre_mods.py` | fenêtre pour choisir les mods à conserver |
| `apparence.py` | application du thème courant |
| `themes.py` | couleurs et logos des thèmes |
| `icones.py` | icônes des statuts |
| `infobulle.py` | bulles d'aide des boutons |
| `resultats.py` | texte du résultat d'une action |
| `signalement.py` | message et journal des erreurs imprévues |

Le reste du dépôt :

| Emplacement | Rôle |
|---|---|
| `tests/` | tests `pytest` : un fichier par module, `test_application_*.py` pour l'application entière, `outils.py` et `conftest.py` pour les éléments communs |
| `scripts/` | génération de l'exe, téléchargement d'une release, numéro de version et icône |
| `distribution/` | configuration PyInstaller et propriétés Windows de l'exe |
| `pyproject.toml` | configuration de `pytest` et de `ruff` |
| `requirements.txt`, `requirements-dev.txt` | dépendances de l'application et outils de développement |
| `CleanKneeboard.bat` | lancement depuis les sources sous Windows |

## Développer

Le développement se fait sous Linux ou WSL. L'exe Windows est généré par GitHub Actions.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
ruff check .
```

Les tests de l'interface sont ignorés s'il n'y a pas d'affichage graphique. Sous Windows et dans GitHub Actions (variable `CI`), ils échouent si Tk n'ouvre pas de fenêtre après trois essais.

## Lancer depuis les sources

Sous Windows, avec Python 3 et les dépendances installées (`py -3 -m pip install -r requirements.txt`), `CleanKneeboard.bat` lance l'application. L'équivalent est `python -m clean_kneeboard`, avec le dossier `src` dans la variable `PYTHONPATH`.

## Ajouter un escadron

1. Placer son logo dans le dossier `src/clean_kneeboard/ressources/logos`, par exemple `VMA-231.png`.
2. Dans `src/clean_kneeboard/interface/themes.py`, définir sa palette sombre et/ou claire, sur le modèle de `VFA_103_DARK`, puis l'ajouter à `ESCADRONS`. Ses thèmes s'appellent `<nom> Dark` et `<nom> Light`.
3. Lancer `python -m pytest` : les tests vérifient que le logo existe, que la palette est complète et que chaque texte a un contraste d'au moins 4.5:1 avec son fond.

## Changer l'icône

`python scripts/icone.py` régénère `icone.ico`, l'icône de l'exe et de la fenêtre, à partir du logo de la 3rd Wing.

## Générer l'exe

### Avec GitHub Actions

Chaque pull request et chaque commit sur `main` lancent les tests et génèrent l'exe sous Windows. Il se télécharge dans l'onglet **Actions**, dans la section **Artifacts** du run.

### Sous Windows

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
scripts\build.bat
```

L'exe est généré dans `dist\CleanKneeboard.exe`. Sous PowerShell, l'activation se fait avec `.venv\Scripts\Activate.ps1`, après avoir autorisé les scripts une fois avec `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser`.

## Publier une version

1. Par une pull request, renommer la section « Non publié » du journal des modifications avec le numéro et la date de la version, et ouvrir une nouvelle section « Non publié » vide.
2. Une fois la pull request fusionnée et GitHub Actions réussi, créer un tag sur un commit de `main` (ailleurs, rien n'est publié) :

   ```bash
   git tag v1.0.0
   git push origin v1.0.0
   ```

GitHub Actions reporte le numéro dans les propriétés de l'exe et dans `version.py`, affiché en haut à droite de la fenêtre. Puis il crée l'attestation de provenance de l'exe, et publie une release qui contient `CleanKneeboard.exe` et son empreinte SHA-256.

3. Télécharger l'exe de la release, le vérifier avec `gh attestation verify` (voir le [README](README.md#vérifier-lexe-téléchargé)), puis le soumettre à [VirusTotal](https://www.virustotal.com) et ajouter le lien du résultat aux notes de la release. Quelques alertes aux noms génériques sont probablement fausses : les signaler aux éditeurs concernés.

Pour copier l'exe d'une release dans le dossier Windows, lancer depuis WSL :

```bash
./scripts/update-exe.sh          # dernière release
./scripts/update-exe.sh v1.0.0   # release précise
```

Le dossier de destination est donné par le lien symbolique `windows-folder`, à créer une fois à la racine du dépôt. Il est propre à chaque poste et ignoré par Git. Sans lui, le script s'arrête et rappelle la commande :

```bash
ln -sfn "/mnt/c/Users/<nom>/CleanKneeboard" windows-folder
```
