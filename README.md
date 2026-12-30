# clean_kneeboard

Gère les kneeboards propres à chaque terrain de DCS World.

Un mod manager peut ajouter dans DCS des kneeboards qui remplacent ceux des terrains, par exemple les fiches du [mod Minsky](https://www.digitalcombatsimulator.com/en/files/3312200/). Il sait ajouter des fichiers mais pas en retirer : les fiches d'origine de DCS restent mélangées aux nouvelles. clean_kneeboard retire les fiches de DCS, en les sauvegardant, et conserve celles des mods.

## Démarrage rapide

1. Télécharger `CleanKneeboard.exe` depuis la page [Releases](../../releases), et si besoin [le vérifier](#vérifier-lexe-téléchargé).
2. Lancer l'application. Elle cherche le dossier de DCS World, et demande de le choisir si elle ne le trouve pas.
3. Avec un mod de kneeboards, comme Minsky, cliquer sur **Mods…** et [cocher le mod](#définir-les-mods-à-conserver) **avant de nettoyer**. Sinon, ses cartes sont retirées avec celles de DCS.
4. Cliquer sur **Nettoyer tout**. Les cartes de DCS sont sauvegardées, puis retirées. **Restaurer tout** les remet.

Les changements de chaque version sont dans le [journal des modifications](CHANGELOG.md).

## Définir les mods à conserver

Les cartes d'un mod sont reconnues au début de leur nom. Le bouton **Mods…**, en haut de la fenêtre, ouvre la liste des mods connus : cocher ceux dont les cartes doivent être conservées. Le choix est pris en compte et mémorisé tout de suite, sans relancer l'application.

L'application est livrée avec les deux versions du [mod Minsky](https://www.digitalcombatsimulator.com/en/files/3312200/), non cochées :

| Mod | Début du nom des cartes |
|---|---|
| Minsky Day | `04_AD_Day` |
| Minsky Night | `04_AD_Night` |

Tant qu'aucun mod n'est coché, « Pas de mods configurés » reste affiché en rouge en haut de la fenêtre ; les boutons fonctionnent normalement.

**Un mod qui n'est pas coché n'est pas protégé** : ses cartes sont retirées comme celles de DCS, après avoir été sauvegardées dans `Kneeboard_origin`. Pour les remettre, cocher le mod puis les restaurer. Décocher un mod ne retire aucune carte : elles passent dans la liste des cartes de DCS, et le prochain nettoyage les retire.

### Ajouter ou retirer un mod de la liste

La liste est dans `%APPDATA%\CleanKneeboard\config.json`, que l'application crée à son premier lancement.

1. Fermer l'application et ouvrir ce fichier avec le Bloc-notes.
2. Modifier la liste `mods`. Chaque mod a un nom, le début du nom de ses cartes, et `actif`, qui vaut `true` s'il est coché et `false` sinon :

   ```json
   {
     "theme": "Windows Light",
     "mods": [
       {"nom": "Minsky Day", "prefixe": "04_AD_Day", "actif": true},
       {"nom": "Minsky Night", "prefixe": "04_AD_Night", "actif": false},
       {"nom": "Autre mod", "prefixe": "AUTRE_MOD_", "actif": true}
     ]
   }
   ```

   L'application peut écrire un mod sur plusieurs lignes : cela ne change rien. Pour retirer un mod, supprimer tout son bloc, de `{` à `}`, et veiller à garder une virgule entre deux mods, mais pas après le dernier. Pour les retirer tous, laisser une liste vide : `"mods": []`. Si `mods` est absent du fichier, la liste livrée est remise.
3. Relancer l'application.

Les majuscules et les minuscules ne comptent pas. Choisir un préfixe assez long pour ne pas correspondre aussi à des cartes de DCS.

La liste `prefixes_conserves` des versions précédentes est convertie au lancement : ses mods restent conservés.

Si le fichier contient une erreur, la zone des messages le signale : ne pas nettoyer les terrains avant de l'avoir corrigée. Si un réglage est enregistré alors que le fichier est invalide, l'original est gardé sous le nom `config.invalide.json`.

## Utilisation

### Le dossier de DCS

Tant qu'aucun dossier n'a été choisi, l'application cherche à chaque lancement le dossier d'installation de DCS dans le registre de Windows, pour la version d'Eagle Dynamics et celle de Steam. Elle y trouve les terrains, dans `Mods\terrains`. Si rien n'est détecté, un message d'erreur le signale et l'utilisateur choisit lui-même le dossier.

Le dossier se change ensuite avec **Changer de dossier…**.

Sous le chemin, l'application indique le nombre de terrains trouvés et combien ont des cartes de DCS, présentes ou retirées, par exemple « ✔ 13 terrains trouvés, 7 avec des cartes ». Sinon, elle signale que le dossier n'est pas une installation de DCS.

Le choix est mémorisé dans `%APPDATA%\CleanKneeboard\config.json` ; un dossier `Mods\terrains` mémorisé par les versions 1.x est converti en dossier de DCS.

### La fenêtre

Le numéro de version s'affiche en haut à droite de la fenêtre, sur la ligne du titre : « version 1.3.0 ».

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

- **Nettoyer tout** retire les cartes de DCS de tous les terrains, sauf celles des mods cochés (voir [Définir les mods à conserver](#définir-les-mods-à-conserver)). Chaque carte est d'abord sauvegardée dans `Kneeboard_origin` ; si une sauvegarde échoue, rien n'est retiré de ce terrain, et les autres terrains sont nettoyés.
- **Restaurer tout** remet toutes les cartes d'origine sur tous les terrains, et vide `Kneeboard_origin`.

**Au milieu, les cartes du terrain choisi.** En haut, les cartes de DCS présentes ; en dessous, les cartes retirées. Une carte apparaît dans une seule des deux listes. Tout en bas, sur cinq lignes, les cartes des mods installées dans `Kneeboard`, qui sont conservées : on peut les afficher, mais aucun bouton ne s'y applique. Entre les deux, quatre boutons, expliqués par une bulle d'aide au survol :

- **▼** retire les cartes sélectionnées, **▼▼** toutes les cartes de DCS du terrain, après les avoir sauvegardées ;
- **▲** remet les cartes sélectionnées, **▲▲** toutes les cartes retirées du terrain.

**À droite, l'aperçu** de la carte sélectionnée. Sélectionner une carte dans une liste désélectionne les autres. En bas à droite, sous l'aperçu et au niveau du logo, le dossier de DCS, puis le résultat de sa vérification et le bouton **Changer de dossier…**. Les messages s'affichent en bas, sous les cartes : un message long passe à la ligne, et la fenêtre s'agrandit si besoin pour qu'il soit lu en entier.

Les boutons des actions impossibles sont grisés : rien de sélectionné, liste vide, aucun terrain à nettoyer ou à restaurer.

### Les thèmes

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

## Le dossier `Kneeboard_origin`

Chaque terrain a un dossier `Kneeboard`, que DCS lit, et un dossier `Kneeboard_origin`, créé par l'application à côté du premier. Avant d'être supprimée de `Kneeboard`, une fiche est copiée dans `Kneeboard_origin`, et la copie est vérifiée identique. C'est la seule copie des fiches d'origine de DCS : il ne faut pas supprimer ce dossier.

Restaurer une fiche la déplace dans l'autre sens : elle est copiée dans `Kneeboard`, puis, une fois la copie vérifiée identique, sa sauvegarde est supprimée de `Kneeboard_origin`. Quand ce dossier est vide, il est supprimé. Si la sauvegarde ne peut pas être supprimée, la fiche reste restaurée et l'échec est signalé.

DCS gère ses cartes : s'il réinstalle ou met à jour une fiche déjà retirée, celle de `Kneeboard` fait foi, et l'ancienne sauvegarde est périmée. Elle n'est jamais restaurée. Retirer à nouveau la fiche remplace la sauvegarde par la nouvelle version ; restaurer des fiches du terrain, ou tous les terrains, supprime les sauvegardes périmées. L'application ne garde pas d'historique des versions.

## En cas d'erreur

Une erreur imprévue affiche un message, et son détail est ajouté à `%APPDATA%\CleanKneeboard\erreurs.log`. Pour signaler un bug, ouvrir une [issue](../../issues) et y joindre ce fichier. Le relire avant de l'envoyer : il peut contenir des chemins de l'ordinateur.

## Vérifier l'exe téléchargé

### L'avertissement de Windows au premier lancement

L'exe n'est pas signé. Windows peut donc afficher « Windows a protégé votre ordinateur », avec un éditeur inconnu. Cela veut dire que Windows ne connaît pas ce fichier, pas qu'il y a trouvé un virus. Après avoir vérifié l'empreinte ci-dessous, cliquer sur **Informations complémentaires**, puis sur **Exécuter quand même**.

### L'empreinte

Chaque release publiée après la v1.4.0 donne son empreinte SHA-256, dans ses notes et dans le fichier `CleanKneeboard.exe.sha256`. Pour vérifier qu'un exe est bien celui de la release, par exemple s'il a été transmis par quelqu'un d'autre, ouvrir PowerShell dans son dossier et comparer le résultat à l'empreinte :

```powershell
Get-FileHash .\CleanKneeboard.exe
```

Majuscules et minuscules ne comptent pas. Si l'empreinte diffère, ne pas lancer l'exe et le télécharger à nouveau depuis la page [Releases](../../releases).

### L'origine de l'exe

L'exe est généré par GitHub Actions à partir du code de ce dépôt, jamais sur un PC. Avant chaque publication, les tests et une analyse du code sont lancés, et le démarrage de l'exe est vérifié. Les failles du code et les vulnérabilités connues des dépendances sont recherchées à chaque modification et chaque semaine.

Chaque release publiée après la v1.4.1 a une attestation de provenance, signée, qui prouve cette origine. Pour la vérifier, installer une version récente de [GitHub CLI](https://cli.github.com), se connecter à un compte GitHub avec `gh auth login`, puis lancer dans le dossier de l'exe :

```powershell
gh attestation verify .\CleanKneeboard.exe --repo tueur-a-gage/clean_kneeboard
```

La commande échoue si l'exe ne vient pas de ce dépôt ou s'il a été modifié. L'attestation prouve d'où vient l'exe ; elle n'empêche pas l'avertissement de Windows.

### Les alertes des antivirus

Des antivirus peuvent signaler l'exe à tort, car il est généré par PyInstaller, un outil que des programmes malveillants utilisent aussi. Sur [VirusTotal](https://www.virustotal.com), qui réunit plusieurs dizaines d'antivirus, quelques-uns le signalent, parfois celui de Microsoft (`Wacatac.B!ml`). Ces alertes portent des noms génériques et changent d'une version à l'autre. Elles sont considérées comme fausses, sans que cela puisse être garanti : le suivi est dans l'[issue #50](https://github.com/tueur-a-gage/clean_kneeboard/issues/50).

Si l'antivirus du PC bloque l'exe, ne pas le désactiver : ouvrir une [issue](../../issues) avec le nom de l'alerte et la version de l'application.

## Participer

Pour lancer l'application depuis les sources, corriger un problème ou ajouter un escadron, voir [CONTRIBUTING.md](CONTRIBUTING.md).

Le projet est distribué sous licence [Apache 2.0](LICENSE).
