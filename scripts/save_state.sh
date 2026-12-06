#!/usr/bin/env bash
# Publie state.json sur la branche orpheline « state » (jamais sur main).
# Commit seulement si le fichier a changé. En cas de course au push, on
# rejoue notre fichier complet sur la pointe distante et on réessaie.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"

export GIT_TERMINAL_PROMPT=0

STATE_SRC="$ROOT/state.json"
if [[ ! -f "$STATE_SRC" ]]; then
  echo "Pas de state.json produit, rien à publier."
  exit 0
fi

AUTHOR_NAME="github-actions[bot]"
AUTHOR_EMAIL="41898282+github-actions[bot]@users.noreply.github.com"

# Sous-shell : set -e y reste local, et un push refusé (code 1) peut être retenté.
publish_once() {
  local attempt="$1"
  (
    set -euo pipefail
    local wt="" orphan=""
    cleanup_wt() {
      # Détache seulement le worktree, jamais la copie de travail du dépôt.
      if [[ -n "$wt" && -e "$wt/.git" ]]; then
        git -C "$wt" checkout --detach >/dev/null 2>&1 || true
      fi
      if [[ -n "$orphan" ]]; then
        git branch -D "$orphan" >/dev/null 2>&1 || true
      fi
      if [[ -n "$wt" ]]; then
        git worktree remove --force "$wt" >/dev/null 2>&1 || true
        rm -rf "$wt"
      fi
    }
    trap cleanup_wt EXIT

    git fetch --depth=1 origin state:refs/remotes/origin/state >/dev/null 2>&1 || true

    wt=$(mktemp -d)
    rmdir "$wt"
    if git rev-parse --verify --quiet refs/remotes/origin/state >/dev/null; then
      git worktree add --detach "$wt" origin/state >/dev/null
    else
      orphan="state-orphan-${attempt}-$$"
      git worktree add --detach "$wt" HEAD >/dev/null
      git -C "$wt" checkout --orphan "$orphan" >/dev/null
      git -C "$wt" rm -rf . >/dev/null 2>&1 || true
      find "$wt" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
    fi

    cp "$STATE_SRC" "$wt/state.json"
    git -C "$wt" add -f state.json
    if git -C "$wt" diff --cached --quiet; then
      echo "state.json inchangé, pas de commit."
      exit 0
    fi

    git -C "$wt" \
      -c "user.name=${AUTHOR_NAME}" \
      -c "user.email=${AUTHOR_EMAIL}" \
      -c commit.gpgsign=false \
      commit --no-gpg-sign -m "Mise à jour de l'état de surveillance" >/dev/null

    if ! git -C "$wt" push origin HEAD:refs/heads/state >/dev/null; then
      echo "Push refusé." >&2
      exit 1
    fi
    echo "Branche state publiée."
  )
}

attempt=1
max=5
while (( attempt <= max )); do
  set +e
  publish_once "$attempt"
  rc=$?
  set -e
  if [[ "$rc" -eq 0 ]]; then
    exit 0
  fi
  echo "Nouvelle tentative ${attempt}/${max} sur la pointe distante."
  sleep $((attempt * 2))
  attempt=$((attempt + 1))
done

echo "Impossible de publier la branche state." >&2
exit 1
