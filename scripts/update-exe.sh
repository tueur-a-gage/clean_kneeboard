#!/usr/bin/env bash
# Télécharge CleanKneeboard.exe depuis une release GitHub vers le dossier Windows.
#
# Usage : ./scripts/update-exe.sh [version]
#   ./scripts/update-exe.sh          dernière release
#   ./scripts/update-exe.sh v1.0.0   release précise
#
# La variable CLEAN_KNEEBOARD_DIR remplace le dossier de destination.
set -euo pipefail

DEPOT="tueur-a-gage/clean_kneeboard"
DESTINATION="${CLEAN_KNEEBOARD_DIR:-/mnt/h/ISO/DCS World/99 - 3rd Wing/clean-kneeboard-v2}"
VERSION="${1:-}"

if ! command -v gh >/dev/null; then
    echo "Erreur : la commande gh (GitHub CLI) est introuvable." >&2
    exit 1
fi
if [[ ! -d "$DESTINATION" ]]; then
    echo "Erreur : le dossier de destination n'existe pas : $DESTINATION" >&2
    exit 1
fi
if [[ -z "$VERSION" ]]; then
    VERSION=$(gh release view -R "$DEPOT" --json tagName -q .tagName)
fi

echo "Téléchargement de CleanKneeboard.exe $VERSION vers $DESTINATION"
# -R indique le dépôt : la commande fonctionne depuis n'importe quel dossier
gh release download "$VERSION" -R "$DEPOT" -p CleanKneeboard.exe --clobber -D "$DESTINATION"
echo "CleanKneeboard.exe mis à jour en $VERSION."
