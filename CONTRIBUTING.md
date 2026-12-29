# Contribuer à clean_kneeboard

Ce document s'adresse à ceux qui veulent modifier l'application. Son utilisation est décrite dans le [README](README.md).

## Proposer une modification

1. Pour un bug ou une idée, vérifier d'abord qu'une [issue](../../issues) n'existe pas déjà, sinon en ouvrir une.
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
| `lancement.py` | ouverture de l'application |
| `affichage.py` | classe `Application` : réunit les parties de l'interface et met à jour les listes |
| `fenetre.py` | création des widgets et zone des messages |
| `apparence.py` | application du thème, logo et icônes des statuts |
| `apercu.py` | aperçu de la fiche sélectionnée |
| `choix_dossier.py` | choix et vérification du dossier de DCS |
| `actions.py` | actions pour retirer et remettre les fiches |
| `images.py` | emplacement, tailles et dessin des images |
| `infobulle.py` | bulles d'aide des boutons |
| `signalement.py` | message et journal des erreurs imprévues |
| `config.py` | lecture et écriture de `config.json`, journal des erreurs |
| `detection.py` | recherche du dossier de DCS dans le registre de Windows |
| `themes.py` | couleurs et logos des thèmes |
| `version.py` | numéro de version affiché |
| `ressources/` | icône et logos, livrés dans l'exe |

Le reste du dépôt :

| Emplacement | Rôle |
|---|---|
| `tests/` | tests `pytest` |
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
2. Dans `src/clean_kneeboard/themes.py`, définir sa palette sombre et/ou claire, sur le modèle de `VFA_103_DARK`, puis l'ajouter à `ESCADRONS`. Ses thèmes s'appellent `<nom> Dark` et `<nom> Light`.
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

Le dossier de destination se change avec la variable `CLEAN_KNEEBOARD_DIR`.
