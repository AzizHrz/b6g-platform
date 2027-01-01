#!/usr/bin/env bash
# Crée l'environnement Sionna séparé (hors dépôt) pour les expériences handover, sensing et digital-twin. Réalisme : SIMULÉ.
# Sionna 2.2.1 (backend PyTorch). Le tracé de rayons RT tourne en CPU (variante Mitsuba llvm_ad_mono_polarized)
# si le GPU n'expose pas OptiX.
set -euo pipefail
VENV="${B6G_SIONNA_VENV:-$HOME/b6g-sim/sionna-venv}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$(dirname "$VENV")"
if command -v uv >/dev/null 2>&1; then
  uv venv --python 3.13 "$VENV"
  uv pip install --python "$VENV/bin/python" -r "$REPO/intelligence/requirements-sionna.txt"
  uv pip install --python "$VENV/bin/python" -e "$REPO/libs/b6g_common"
else
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install -r "$REPO/intelligence/requirements-sionna.txt"
  "$VENV/bin/pip" install -e "$REPO/libs/b6g_common"
fi
"$VENV/bin/python" -c "import sionna, sionna.rt; print('sionna', sionna.__version__, 'OK')"
echo "Environnement Sionna prêt : $VENV"
