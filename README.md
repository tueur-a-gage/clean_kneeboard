# clean_kneeboard

Gère les kneeboards propres à chaque terrain de DCS World.

Un mod manager peut ajouter dans DCS des kneeboards qui remplacent ceux des terrains, par exemple les fiches du [mod de Minsk](https://www.digitalcombatsimulator.com/en/files/3312200/). Il sait ajouter des fichiers mais pas en retirer : les fiches d'origine de DCS restent mélangées aux nouvelles. clean_kneeboard retire les fiches de DCS, en les sauvegardant, et conserve celles des mods.

## Utilisation

Lancer `CleanKneeboard.exe`, téléchargé depuis la page [Releases](../../releases) du dépôt. Les changements de chaque version sont dans le [journal des modifications](CHANGELOG.md).

Tant qu'aucun dossier n'a été choisi, l'application cherche à chaque lancement le dossier d'installation de DCS dans le registre de Windows, pour la version d'Eagle Dynamics et celle de Steam. Elle y trouve les terrains, dans `Mods\terrains`. Si rien n'est détecté, un message d'erreur le signale et l'utilisateur choisit lui-même le dossier. Il se change ensuite avec **Changer de dossier…**. Sous le chemin, l'application indique le nombre de terrains trouvés et combien ont des cartes de DCS, présentes ou retirées, par exemple « ✔ 13 terrains trouvés, 7 avec des cartes ». Sinon, elle signale que le dossier n'est pas une installation de DCS. Le choix est mémorisé dans `%APPDATA%\CleanKneeboard\config.json` ; un dossier `Mods\terrains` mémorisé par les versions 1.x est converti en dossier de DCS.

Le numéro de version s'affiche en haut à droite de la fenêtre, sur la ligne du titre : « by Tag, version 1.3.0 ».

La fenêtre a trois colonnes.

**À gauche, les terrains.** La liste en montre au moins quinze sans ascenseur, et descend jusqu'au logo. Chaque terrain affiche son statut et trois compteurs : les cartes de DCS encore présentes dans `Kneeboard` (**DCS**), celles qui ont été retirées et sont sauvegardées dans `Kneeboard_origin` (**Retirées**), et celles des mods, conservées (**Mods**).

| Statut | Signification |
|---|---|
| ✔ Nettoyé | aucune carte de DCS présente, au moins une retirée |
| ● D'origine | des cartes de DCS présentes, aucune retirée |
| ◐ Partiel | des cartes de DCS présentes, d'autres retirées |
| – Rien à gérer | aucune carte de DCS, ni présente ni retirée |
| ✖ Illisible | un dossier du terrain ne peut pas être lu ; les autres terrains restent utilisables |

Sous la liste, le nombre de terrains de chaque statut. **Masquer les terrains sans rien à gérer** cache les terrains « – ». Puis deux boutons agissent sur tous les terrains :

- **Nettoyer tout** retire les cartes de DCS de tous les terrains, sauf celles des mods définis dans `config.json` (voir [Définir les mods à conserver](#définir-les-mods-à-conserver)). Chaque carte est d'abord sauvegardée dans `Kneeboard_origin` ; si une sauvegarde échoue, rien n'est retiré de ce terrain, et les autres terrains sont nettoyés.
- **Restaurer tout** remet toutes les cartes d'origine sur tous les terrains, et vide `Kneeboard_origin`.

**Au milieu, les cartes du terrain choisi.** En haut, les cartes de DCS présentes ; en dessous, les cartes retirées. Une carte apparaît dans une seule des deux listes. Tout en bas, sur cinq lignes, les cartes des mods installées dans `Kneeboard`, qui sont conservées : on peut les afficher, mais aucun bouton ne s'y applique. Entre les deux, quatre boutons, expliqués par une bulle d'aide au survol :

- **▼** retire les cartes sélectionnées, **▼▼** toutes les cartes de DCS du terrain, après les avoir sauvegardées ;
- **▲** remet les cartes sélectionnées, **▲▲** toutes les cartes retirées du terrain.

**À droite, l'aperçu** de la carte sélectionnée. Sélectionner une carte dans une liste désélectionne les autres. En bas à droite, sous l'aperçu et au niveau du logo, le dossier de DCS, puis le résultat de sa vérification et le bouton **Changer de dossier…**. Les messages s'affichent en bas, sous les cartes : un message long passe à la ligne, et la fenêtre s'agrandit si besoin pour qu'il soit lu en entier.

Les boutons des actions impossibles sont grisés : rien de sélectionné, liste vide, aucun terrain à nettoyer ou à restaurer.

La liste **Thème**, en haut, au-dessus de la colonne des cartes, change les couleurs de la fenêtre et le logo affiché en bas à gauche, centré sous les terrains :

- **Windows Light** (couleurs du système, thème par défaut) et **Windows Dark**, avec le logo de la 3rd Wing ;
- un thème par escadron de la 3rd Wing, à ses couleurs et avec son logo :

| Escadron | Avion | Couleurs | Thèmes |
|---|---|---|---|
| VFA-103 | F/A-18C | noir et jaune | Dark, Light |
| GCM (13F et 433) | F/A-18C et Mirage 2000C | bleu, blanc, rouge | Dark, Light |
| 1vSQN | F-16C | jaune et rouge | Dark, Light |
| 4th MEG | AV-8B | rouge et gris | Dark, Light |
| 75th vFS | A-10C | rouge et noir | Dark, Light |
| 389th | F-15E | bleu et jaune | Dark, Light |
| VF-31 | F-14 | orange et noir | Dark, Light |

Le choix est mémorisé dans `config.json`, avec le dossier de DCS.

### Ajouter un escadron

1. Placer son logo dans le dossier `logos`, par exemple `logos/VMA-231.png`.
2. Dans `themes.py`, définir sa palette sombre et/ou claire, sur le modèle de `VFA_103_DARK`, puis l'ajouter à `ESCADRONS`. Ses thèmes s'appellent « <nom> Dark » et « <nom> Light ».
3. Lancer `python -m pytest` : les tests vérifient que le logo existe, que la palette est complète et que chaque texte a un contraste d'au moins 4.5:1 avec son fond.

## Vérifier l'exe téléchargé

L'exe n'est pas signé : Windows peut afficher un avertissement au premier lancement. Chaque release donne son empreinte SHA-256, dans ses notes et dans le fichier `CleanKneeboard.exe.sha256`. Pour vérifier qu'un exe est bien celui de la release, par exemple s'il a été transmis par quelqu'un d'autre, ouvrir PowerShell dans son dossier et comparer le résultat à l'empreinte :

```powershell
Get-FileHash .\CleanKneeboard.exe
```

Majuscules et minuscules ne comptent pas. Si l'empreinte diffère, ne pas lancer l'exe et le télécharger à nouveau depuis la page [Releases](../../releases).

L'exe est généré par GitHub Actions à partir du code de ce dépôt, jamais sur un PC. Avant chaque publication, les tests et une analyse du code sont lancés. Les vulnérabilités connues des dépendances sont recherchées à chaque modification et chaque semaine.

On peut aussi soumettre l'exe à un service comme [VirusTotal](https://www.virustotal.com). Une ou deux alertes isolées sont fréquentes avec les programmes générés par PyInstaller ; en cas de doute, ouvrir une issue.

## Le dossier `Kneeboard_origin`

Chaque terrain a un dossier `Kneeboard`, que DCS lit, et un dossier `Kneeboard_origin`, créé par l'application à côté du premier. Avant d'être supprimée de `Kneeboard`, une fiche est copiée dans `Kneeboard_origin`, et la copie est vérifiée identique. C'est la seule copie des fiches d'origine de DCS : il ne faut pas supprimer ce dossier.

Restaurer une fiche la déplace dans l'autre sens : elle est copiée dans `Kneeboard`, puis, une fois la copie vérifiée identique, sa sauvegarde est supprimée de `Kneeboard_origin`. Quand ce dossier est vide, il est supprimé. Si la sauvegarde ne peut pas être supprimée, la fiche reste restaurée et l'échec est signalé.

DCS gère ses cartes : s'il réinstalle ou met à jour une fiche déjà retirée, celle de `Kneeboard` fait foi, et l'ancienne sauvegarde est périmée. Elle n'est jamais restaurée. Retirer à nouveau la fiche remplace la sauvegarde par la nouvelle version ; restaurer des fiches du terrain, ou tous les terrains, supprime les sauvegardes périmées. L'application ne garde pas d'historique des versions.

## Définir les mods à conserver

Les cartes d'un mod sont reconnues au début de leur nom. L'application n'en connaît aucun d'avance : chaque mod se déclare à la main dans `config.json`, y compris celui de Minsk. Tant qu'aucun mod n'est défini, la zone des messages indique « Pas de mods configurés » ; les boutons fonctionnent normalement.

1. Lancer l'application une fois : elle crée `%APPDATA%\CleanKneeboard\config.json` s'il n'existe pas, et y ajoute les réglages absents. Puis la fermer.
2. Ouvrir ce fichier avec le Bloc-notes et compléter la liste `prefixes_conserves`. Par exemple, pour les cartes de jour du [mod de Minsk](https://www.digitalcombatsimulator.com/en/files/3312200/), qui commencent par `04_AD_Day` :

   ```json
   {
     "theme": "Windows Light",
     "prefixes_conserves": ["04_AD_Day"]
   }
   ```

   Pour plusieurs mods : `["04_AD_Day", "AUTRE_MOD_"]`.
3. Relancer l'application : les cartes concernées passent dans la liste des cartes des mods.

**Sans son préfixe, un mod n'est pas protégé** : ses cartes sont retirées comme celles de DCS, après avoir été sauvegardées dans `Kneeboard_origin`. Pour les remettre, définir le préfixe puis les restaurer.

Les majuscules et les minuscules ne comptent pas. Choisir un préfixe assez long pour ne pas correspondre aussi à des cartes de DCS.

Si le fichier contient une erreur, la zone des messages le signale : ne pas nettoyer les terrains avant de l'avoir corrigée. Si un réglage est enregistré entre-temps, le fichier invalide est gardé sous le nom `config.invalide.json`.

## En cas d'erreur

Une erreur imprévue affiche un message, et son détail est ajouté à `%APPDATA%\CleanKneeboard\erreurs.log`. Joindre ce fichier au signalement d'un bug, après l'avoir relu : il peut contenir des chemins de l'ordinateur.

## Lancer depuis les sources

Sous Windows, avec Python 3 et les dépendances installées (`py -3 -m pip install -r requirements.txt`), `CleanKneeboard.bat` lance l'application.

## Développement

Le développement se fait sous Linux ou WSL. L'exe Windows est généré par GitHub Actions.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
ruff check .
```

Les tests de l'interface sont ignorés s'il n'y a pas d'affichage graphique. Sous Windows et dans GitHub Actions (variable `CI`), ils échouent si Tk n'ouvre pas de fenêtre après trois essais.

## Générer l'exe

### Avec GitHub Actions

Chaque pull request et chaque commit sur `main` lancent les tests et génèrent l'exe sous Windows. Il se télécharge dans l'onglet **Actions**, dans la section **Artifacts** du run.

Pour publier une version, créer un tag sur un commit de `main` (ailleurs, rien n'est publié) :

```bash
git tag v1.0.0
git push origin v1.0.0
```

L'action reporte le numéro dans les propriétés de l'exe et dans `version.py`, affiché en haut à droite de la fenêtre, puis publie une release contenant `CleanKneeboard.exe`.

Pour copier l'exe d'une release dans le dossier Windows, lancer depuis WSL :

```bash
./update-exe.sh          # dernière release
./update-exe.sh v1.0.0   # release précise
```

Le dossier de destination se change avec la variable `CLEAN_KNEEBOARD_DIR`.

### Sous Windows

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
build.bat
```

L'exe est généré dans `dist\CleanKneeboard.exe`. Sous PowerShell, l'activation se fait avec `.venv\Scripts\Activate.ps1`, après avoir autorisé les scripts une fois avec `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser`.

`python scripts/icone.py` régénère `icone.ico`, l'icône de l'exe et de la fenêtre, à partir du logo de la 3rd Wing.
