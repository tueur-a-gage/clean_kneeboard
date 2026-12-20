# clean_kneeboard
This project aims to manage Kneeboard dedicated to terrains in DCS World

## Préparation de l'environnement

### Installation python

Utiliser la version fournie via Windows Store, lancer la commande `python` dans  une fenêtre `cmd` donne directement accès à la fenêtre.

Créer ensuite un environnement virtuel python nommé `.venv`

```bash
python -m venv .venv
```

### Activer le venv sous Windows / cmd

```bash
.venv\Scripts\activate
```

### Activer le venv sous Windows / Powershell

Si vous travaillez avec **Powershell** (sous **VSCode** par exemple), par défaut l'activation via `.venv\Scripts\Activate.ps1` ne fonctionne pas car les scripts **ps1** sont désactivés par défaut.

Lister les droits :
```bash
Get-ExecutionPolicy
```

la valeur par défaut sous Win10/11 : `Restricted`

Il faut changer au moins pour `RemoteSigned` si on veut pouvoir activer le venv:

```bash 
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Puis activer le venv :

```bash
.venv\Scripts\Activate.ps1
```

### Mettre à jour pip

```bash
python.exe -m pip install --upgrade pip
```

### Installer les requirements

```bash
pip install -r requirements.txt
```

pour vérifier :

```bash
pip list
```

## Générer le fichier exécutable

```bash
pyinstaller --onefile --noconsole --add-data "metier.py;." --add-data "logo3rd.png;." gui_console.py
copy config.ini .\dist\config.ini
```

Le fichier généré se trouve dans `./dist/
