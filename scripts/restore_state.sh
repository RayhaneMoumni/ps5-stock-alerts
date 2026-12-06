#!/usr/bin/env bash
# Récupère state.json depuis la branche orpheline « state ».
# Premier passage : le fichier n'existe pas, le moniteur initialise sans alerter le stock.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"

export GIT_TERMINAL_PROMPT=0

if git fetch --depth=1 origin state:refs/remotes/origin/state >/dev/null 2>&1 \
   && git cat-file -e origin/state:state.json 2>/dev/null; then
  git cat-file -p origin/state:state.json > state.json
  echo "state.json restauré depuis la branche state."
  exit 0
fi

rm -f state.json
echo "Pas d'état précédent : premier passage, initialisation silencieuse."
