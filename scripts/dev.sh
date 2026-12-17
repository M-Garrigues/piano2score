#!/usr/bin/env bash
# Dev local sans AWS : API + worker (moto en mémoire) sur :8787, Vite sur :5173 (proxy /api → :8787).
#   scripts/dev.sh            # chaîne factice (8 s, PDF vide) : interface et parcours complet
#   scripts/dev.sh --real     # vraie chaîne p2s du .venv (voir README, modèles ONNX exportés)
#   scripts/dev.sh --email    # mode e-mail : connexion dev@example.org (--allow pour d'autres), lien dans le terminal
# Par défaut, mode open : pas de connexion, identité anonyme par cookie (Turnstile factice en local).
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv-api ] || { uv venv -q --python 3.13 .venv-api && uv pip install -q -p .venv-api/bin/python -r requirements-dev.txt; }
.venv-api/bin/python -u scripts/dev_server.py "$@" &
API=$!
trap 'kill $API' EXIT
[ -d web/node_modules ] || npm --prefix web ci --ignore-scripts
npm --prefix web run dev
