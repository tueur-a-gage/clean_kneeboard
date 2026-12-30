#!/usr/bin/env bash
# Télécharge CleanKneeboard.exe depuis une release GitHub vers le dossier Windows.
#
# Usage : ./scripts/update-exe.sh [version]
#   ./scripts/update-exe.sh          dernière release
#   ./scripts/update-exe.sh v1.0.0   release précise
#
# Le dossier de destination est donné par le lien symbolique windows-folder, à créer une fois
# à la racine du dépôt. Il est propre à chaque poste et n'est pas commité.
set -euo pipefail

DEPOT="tueur-a-gage/clean_kneeboard"
# Chemin complet : le script fonctionne depuis n'importe quel dossier
DESTINATION="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/windows-folder"
VERSION="${1:-}"

if ! command -v gh >/dev/null; then
    echo "Erreur : la commande gh (GitHub CLI) est introuvable." >&2
    exit 1
fi
if [[ ! -d "$DESTINATION" ]]; then
    if [[ -L "$DESTINATION" ]]; then
        echo "Erreur : le lien windows-folder pointe vers un dossier introuvable : $(readlink "$DESTINATION")" >&2
    else
        echo "Erreur : le lien symbolique windows-folder n'existe pas à la racine du dépôt." >&2
    fi
    echo "Le créer vers le dossier Windows où déposer l'exe, par exemple :" >&2
    echo "  ln -sfn \"/mnt/c/Users/<nom>/CleanKneeboard\" \"$DESTINATION\"" >&2
    exit 1
fi
if [[ -z "$VERSION" ]]; then
    VERSION=$(gh release view -R "$DEPOT" --json tagName -q .tagName)
fi

echo "Téléchargement de CleanKneeboard.exe $VERSION vers $(readlink -f "$DESTINATION")"
# -R indique le dépôt : la commande fonctionne depuis n'importe quel dossier
gh release download "$VERSION" -R "$DEPOT" -p CleanKneeboard.exe --clobber -D "$DESTINATION"
echo "CleanKneeboard.exe mis à jour en $VERSION."
