#!/usr/bin/env bash
# Starts EEG Studio. The first start installs its Python packages into software/app/.venv.
#   ./run.sh            start
#   ./run.sh --sim      start with the simulated board
#   ./run.sh --install  add EEG Studio to the application menu
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

if [ "${1:-}" = "--install" ]; then
  target="${XDG_DATA_HOME:-$HOME/.local/share}/applications/eeg-studio.desktop"
  mkdir -p "$(dirname "$target")"
  printf '[Desktop Entry]\nType=Application\nName=EEG Studio\nComment=Guide, live view and recording for the EEG board\nExec="%s"\nIcon=utilities-system-monitor\nCategories=Science;\n' "$PWD/run.sh" > "$target"
  echo "added: $target"
  exit 0
fi

if ! cmp -s requirements.txt .venv/installed.txt; then
  echo "Installing the Python packages, this happens only once..."
  python3 -m venv .venv
  .venv/bin/pip install --quiet -r requirements.txt
  cp requirements.txt .venv/installed.txt
fi
exec .venv/bin/python -m eegstudio "$@"
