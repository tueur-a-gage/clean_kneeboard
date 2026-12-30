# Journal des modifications

Les changements de chaque version, de la plus récente à la plus ancienne. Chaque ligne renvoie à l'issue, qui décrit le besoin ou le problème, et à la pull request (PR), qui contient la modification.

Les numéros de version suivent `vX.Y.Z` : Z pour une correction, Y pour une nouveauté.

## Non publié

Rien pour l'instant.

## [v1.5.1](https://github.com/tueur-a-gage/clean_kneeboard/releases/tag/v1.5.1) — 30 décembre 2026

L'application ne change pas : inutile de la mettre à jour depuis la v1.5.0.

### Interne

- `update-exe.sh` dépose l'exe dans le dossier désigné par le lien symbolique `windows-folder`, propre à chaque poste, au lieu d'un chemin écrit dans le script. (PR [#85](https://github.com/tueur-a-gage/clean_kneeboard/pull/85))

## [v1.5.0](https://github.com/tueur-a-gage/clean_kneeboard/releases/tag/v1.5.0) — 30 décembre 2026

> **À savoir avant de revenir à une version précédente** : la liste des mods de `config.json` change de format. Les versions 1.4.3 et antérieures ne la reconnaissent pas : il faut y ajouter de nouveau `prefixes_conserves` avant de nettoyer.

### Nouveautés

- « Pas de mods configurés » s'affiche en rouge et en gras en haut de la fenêtre, et y reste tant qu'aucun mod n'est configuré. (issue [#78](https://github.com/tueur-a-gage/clean_kneeboard/issues/78), PR [#81](https://github.com/tueur-a-gage/clean_kneeboard/pull/81))
- Le numéro de version est affiché seul en haut à droite ; « by Tag » passe dans le coin en bas à gauche de la fenêtre. (issue [#79](https://github.com/tueur-a-gage/clean_kneeboard/issues/79), PR [#82](https://github.com/tueur-a-gage/clean_kneeboard/pull/82))
- Le bouton « Mods… » permet de choisir les mods dont les cartes sont conservées, sans ouvrir `config.json` ni relancer l'application. Minsky Day et Minsky Night sont proposés d'avance, sans être cochés ; d'autres mods s'ajoutent dans `config.json`. Les préfixes déjà définis sont repris automatiquement. (issue [#80](https://github.com/tueur-a-gage/clean_kneeboard/issues/80), PR [#83](https://github.com/tueur-a-gage/clean_kneeboard/pull/83))

## [v1.4.3](https://github.com/tueur-a-gage/clean_kneeboard/releases/tag/v1.4.3) — 29 décembre 2026

### Documentation

- Des formulaires guident le signalement d'un bug et la proposition d'une amélioration. Une politique de sécurité explique comment signaler une faille en privé. (issue [#70](https://github.com/tueur-a-gage/clean_kneeboard/issues/70), PR [#74](https://github.com/tueur-a-gage/clean_kneeboard/pull/74), [#75](https://github.com/tueur-a-gage/clean_kneeboard/pull/75))

### Interne

- Les fichiers du dépôt sont organisés selon les standards Python : code et images dans `src/`, configuration de l'exe dans `distribution/`, scripts dans `scripts/`. L'application ne change pas. (issue [#67](https://github.com/tueur-a-gage/clean_kneeboard/issues/67), PR [#68](https://github.com/tueur-a-gage/clean_kneeboard/pull/68))
- Le code de l'interface est réparti en panneaux indépendants, testés séparément. L'application ne change pas. (issue [#69](https://github.com/tueur-a-gage/clean_kneeboard/issues/69), PR [#71](https://github.com/tueur-a-gage/clean_kneeboard/pull/71))
- Tous les fichiers de texte ont les mêmes fins de ligne, fixées par `.gitattributes`. (issue [#72](https://github.com/tueur-a-gage/clean_kneeboard/issues/72), PR [#73](https://github.com/tueur-a-gage/clean_kneeboard/pull/73))
- Les règles pour les agents demandent de traiter une seule pull request à la fois et de mettre sa branche à jour avant la fusion. (PR [#76](https://github.com/tueur-a-gage/clean_kneeboard/pull/76))

## [v1.4.2](https://github.com/tueur-a-gage/clean_kneeboard/releases/tag/v1.4.2) — 29 décembre 2026

### Corrections

- L'application s'ouvre même si le dossier des terrains ne peut pas être lu, et permet d'en choisir un autre. (issue [#63](https://github.com/tueur-a-gage/clean_kneeboard/issues/63), PR [#65](https://github.com/tueur-a-gage/clean_kneeboard/pull/65))

### Sécurité

- Chaque release a une attestation de provenance, qui prouve que l'exe a été généré par ce dépôt ; le README explique comment la vérifier. Les failles du code sont recherchées à chaque modification et chaque semaine. (issue [#53](https://github.com/tueur-a-gage/clean_kneeboard/issues/53), PR [#60](https://github.com/tueur-a-gage/clean_kneeboard/pull/60))

### Documentation

- Le README explique l'avertissement de Windows au premier lancement et les alertes des antivirus. (issue [#50](https://github.com/tueur-a-gage/clean_kneeboard/issues/50), PR [#62](https://github.com/tueur-a-gage/clean_kneeboard/pull/62))

### Interne

- Le démarrage de l'exe sous Windows est vérifié à chaque modification. (issue [#50](https://github.com/tueur-a-gage/clean_kneeboard/issues/50), PR [#62](https://github.com/tueur-a-gage/clean_kneeboard/pull/62))
- Audit des tests : les boutons, le lancement, les échecs signalés et les fichiers verrouillés ou en lecture seule sont maintenant vérifiés. (issue [#52](https://github.com/tueur-a-gage/clean_kneeboard/issues/52), PR [#64](https://github.com/tueur-a-gage/clean_kneeboard/pull/64))

## [v1.4.1](https://github.com/tueur-a-gage/clean_kneeboard/releases/tag/v1.4.1) — 23 décembre 2026

### Nouveautés

- L'icône de l'application est le logo de la 3rd Wing, à la place de celui de DCS World. (PR [#57](https://github.com/tueur-a-gage/clean_kneeboard/pull/57))

### Sécurité

- Chaque release donne l'empreinte SHA-256 de l'exe, et le README explique comment la vérifier. Les vulnérabilités connues des dépendances sont recherchées chaque semaine. (issue [#53](https://github.com/tueur-a-gage/clean_kneeboard/issues/53), PR [#55](https://github.com/tueur-a-gage/clean_kneeboard/pull/55))

### Documentation

- Le README est réservé à l'utilisation, avec un démarrage rapide ; les informations de développement sont dans CONTRIBUTING. (issue [#51](https://github.com/tueur-a-gage/clean_kneeboard/issues/51), PR [#58](https://github.com/tueur-a-gage/clean_kneeboard/pull/58))
- Ajout de ce journal des modifications. (PR [#56](https://github.com/tueur-a-gage/clean_kneeboard/pull/56))

## [v1.4.0](https://github.com/tueur-a-gage/clean_kneeboard/releases/tag/v1.4.0) — 23 décembre 2026

> **À faire en venant d'une version précédente** : l'application ne connaît plus aucun mod d'avance. Pour conserver les cartes du mod de Minsk, ajouter `"prefixes_conserves": ["04_AD_Day"]` dans `config.json` avant de nettoyer.

### Nouveautés

- Le dossier de DCS World est détecté automatiquement. S'il n'est pas trouvé, l'application demande de le choisir. (issue [#40](https://github.com/tueur-a-gage/clean_kneeboard/issues/40), PR [#46](https://github.com/tueur-a-gage/clean_kneeboard/pull/46))
- Les mods à conserver se définissent dans `config.json`, créé au lancement s'il n'existe pas. (issue [#39](https://github.com/tueur-a-gage/clean_kneeboard/issues/39), PR [#49](https://github.com/tueur-a-gage/clean_kneeboard/pull/49))

### Interne

- Code inutilisé supprimé, commentaires corrigés et version de `pywin32` fixée. (issue [#41](https://github.com/tueur-a-gage/clean_kneeboard/issues/41), PR [#47](https://github.com/tueur-a-gage/clean_kneeboard/pull/47))
- Analyse du code avec `ruff`, et refus de publier un tag qui n'est pas sur `main`. (issue [#42](https://github.com/tueur-a-gage/clean_kneeboard/issues/42), PR [#48](https://github.com/tueur-a-gage/clean_kneeboard/pull/48))

## [v1.3.1](https://github.com/tueur-a-gage/clean_kneeboard/releases/tag/v1.3.1) — 23 décembre 2026

### Corrections

- Restaurer n'écrase plus une carte présente dans `Kneeboard`. (issue [#32](https://github.com/tueur-a-gage/clean_kneeboard/issues/32), PR [#43](https://github.com/tueur-a-gage/clean_kneeboard/pull/43))
- Chaque sauvegarde est vérifiée avant de retirer la carte. (issue [#33](https://github.com/tueur-a-gage/clean_kneeboard/issues/33), PR [#43](https://github.com/tueur-a-gage/clean_kneeboard/pull/43))
- Un dossier illisible n'interrompt plus les actions sur les autres terrains. (issue [#34](https://github.com/tueur-a-gage/clean_kneeboard/issues/34), PR [#43](https://github.com/tueur-a-gage/clean_kneeboard/pull/43))
- Un fichier temporaire laissé par un arrêt brutal n'est plus pris pour une carte. (issue [#35](https://github.com/tueur-a-gage/clean_kneeboard/issues/35), PR [#43](https://github.com/tueur-a-gage/clean_kneeboard/pull/43))
- Quand DCS met à jour une carte déjà retirée, seule la version la plus récente est gardée. (issue [#36](https://github.com/tueur-a-gage/clean_kneeboard/issues/36), PR [#45](https://github.com/tueur-a-gage/clean_kneeboard/pull/45))
- Les erreurs imprévues sont affichées et enregistrées dans `erreurs.log`. (issue [#37](https://github.com/tueur-a-gage/clean_kneeboard/issues/37), PR [#44](https://github.com/tueur-a-gage/clean_kneeboard/pull/44))

### Documentation

- Le README ne se contredit plus sur la suppression des sauvegardes. (issue [#38](https://github.com/tueur-a-gage/clean_kneeboard/issues/38), PR [#44](https://github.com/tueur-a-gage/clean_kneeboard/pull/44))

## [v1.3.0](https://github.com/tueur-a-gage/clean_kneeboard/releases/tag/v1.3.0) — 23 décembre 2026

### Nouveautés

- Titre, numéro de version et choix du dossier d'installation de DCS dans la fenêtre. (issue [#26](https://github.com/tueur-a-gage/clean_kneeboard/issues/26), PR [#28](https://github.com/tueur-a-gage/clean_kneeboard/pull/28))
- Nouvelle disposition : terrains et statuts à gauche, boutons grisés quand l'action est impossible, actions sur tous les terrains. (issue [#27](https://github.com/tueur-a-gage/clean_kneeboard/issues/27), PR [#29](https://github.com/tueur-a-gage/clean_kneeboard/pull/29))
- Restaurer une carte retire sa sauvegarde de `Kneeboard_origin`. (issue [#30](https://github.com/tueur-a-gage/clean_kneeboard/issues/30), PR [#31](https://github.com/tueur-a-gage/clean_kneeboard/pull/31))

## [v1.2.0](https://github.com/tueur-a-gage/clean_kneeboard/releases/tag/v1.2.0) — 23 décembre 2026

### Nouveautés

- Thèmes Windows clair et sombre, thème du VFA-103, et logo de chaque escadron. (issue [#20](https://github.com/tueur-a-gage/clean_kneeboard/issues/20), PR [#21](https://github.com/tueur-a-gage/clean_kneeboard/pull/21))
- Thèmes des autres escadrons de la 3rd Wing. (issue [#22](https://github.com/tueur-a-gage/clean_kneeboard/issues/22), PR [#23](https://github.com/tueur-a-gage/clean_kneeboard/pull/23))

### Interne

- Un test de l'interface ne peut plus être ignoré sans bruit dans GitHub Actions. (issue [#24](https://github.com/tueur-a-gage/clean_kneeboard/issues/24), PR [#25](https://github.com/tueur-a-gage/clean_kneeboard/pull/25))

## [v1.1.0](https://github.com/tueur-a-gage/clean_kneeboard/releases/tag/v1.1.0) — 22 décembre 2026

### Nouveautés

- Le dossier des terrains se choisit et il est mémorisé. (issue [#3](https://github.com/tueur-a-gage/clean_kneeboard/issues/3), PR [#15](https://github.com/tueur-a-gage/clean_kneeboard/pull/15))
- Les cartes des mods sont conservées selon une liste de préfixes. (issue [#16](https://github.com/tueur-a-gage/clean_kneeboard/issues/16), PR [#18](https://github.com/tueur-a-gage/clean_kneeboard/pull/18))

### Corrections

- Aperçu corrigé et boutons des listes complétés. (issue [#4](https://github.com/tueur-a-gage/clean_kneeboard/issues/4), PR [#17](https://github.com/tueur-a-gage/clean_kneeboard/pull/17))

### Interne

- Lanceur Windows, README et organisation du code. (issue [#5](https://github.com/tueur-a-gage/clean_kneeboard/issues/5), PR [#19](https://github.com/tueur-a-gage/clean_kneeboard/pull/19))
- Règles pour les agents et script `update-exe.sh`. (PR [#14](https://github.com/tueur-a-gage/clean_kneeboard/pull/14))

## [v1.0.0](https://github.com/tueur-a-gage/clean_kneeboard/releases/tag/v1.0.0) — 20 décembre 2026

Première version publiée, à partir de l'application commencée en avril 2025.

### Corrections

- Les cartes sont sauvegardées avant toute suppression. (issue [#1](https://github.com/tueur-a-gage/clean_kneeboard/issues/1), PR [#6](https://github.com/tueur-a-gage/clean_kneeboard/pull/6))
- Restauration et messages de résultat fiabilisés. (issue [#2](https://github.com/tueur-a-gage/clean_kneeboard/issues/2), PR [#6](https://github.com/tueur-a-gage/clean_kneeboard/pull/6))
- Le filtre des terrains vides ne peut plus faire supprimer les fichiers du mauvais terrain. (issue [#7](https://github.com/tueur-a-gage/clean_kneeboard/issues/7), PR [#12](https://github.com/tueur-a-gage/clean_kneeboard/pull/12))
- Le filtre des terrains vides ne masque plus de terrains à nettoyer. (issue [#8](https://github.com/tueur-a-gage/clean_kneeboard/issues/8), PR [#12](https://github.com/tueur-a-gage/clean_kneeboard/pull/12))

### Interne

- L'exe Windows est généré par GitHub Actions. (issues [#9](https://github.com/tueur-a-gage/clean_kneeboard/issues/9) et [#10](https://github.com/tueur-a-gage/clean_kneeboard/issues/10), PR [#13](https://github.com/tueur-a-gage/clean_kneeboard/pull/13))
- Version de travail Windows rapatriée dans le dépôt. (PR [#11](https://github.com/tueur-a-gage/clean_kneeboard/pull/11))
