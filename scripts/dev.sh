#!/usr/bin/env bash
# Run a local Home Assistant with this repo's MowSense and a simulated garden, on Linux
# or WSL: dev.sh [run|reset]. Running it again replaces the one that is running.
# On Windows, use scripts\dev.cmd, which also builds the panel.
# Everything is kept in ~/.mowsense-dev: the repo may be on a Windows drive, where Home
# Assistant starts slowly and its database is not safe. "reset" deletes its data only.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
ROOT="$PWD"
HOME_DIR="${MOWSENSE_DEV_DIR:-$HOME/.mowsense-dev}"
CONFIG="$HOME_DIR/config"
VENV="$HOME_DIR/venv"
PID="$HOME_DIR/pid"
export UV_CACHE_DIR="$HOME_DIR/uv-cache" UV_PYTHON_INSTALL_DIR="$HOME_DIR/python"
export UV_PYTHON_PREFERENCE="only-managed"
export PYTHONPYCACHEPREFIX="$HOME_DIR/pycache" # none in the repo

# The process with the PID must really be ours, because numbers are used again.
running() {
  [[ -f "$PID" ]] && ps -o args= -p "$(cat "$PID")" 2>/dev/null | grep -qF -- "$CONFIG"
}

stop() {
  running || return 0
  echo "Stopping the one that is running..."
  kill "$(cat "$PID")"
  for _ in {1..60}; do running || return 0; sleep 0.5; done
  echo "It did not stop. End process $(cat "$PID") yourself." >&2
  exit 1
}

# The same versions as in the tests.
locked() { awk -v n="$1" '$0 == "name = \"" n "\"" { getline; gsub(/version = |"/, ""); print; exit }' uv.lock; }

install() {
  local version
  version="$(locked homeassistant)"
  [[ -f "$HOME_DIR/version" && "$(cat "$HOME_DIR/version")" == "$version" ]] && return
  local uv
  uv="$(ls "$ROOT"/.tools/uv-*/uv 2>/dev/null | tail -1 || true)"
  [[ -x "$uv" ]] || { echo "Run scripts/check.sh setup first." >&2; exit 1; }
  echo "Installing Home Assistant $version. This happens once per version..."
  "$uv" venv --clear --quiet --python 3.14 "$VENV"
  "$uv" pip install --quiet --python "$VENV/bin/python" "homeassistant==$version"
  echo "$version" > "$HOME_DIR/version"
}

case "${1:-run}" in
  reset)
    stop
    rm -rf "$CONFIG"
    echo "Deleted the data of the local Home Assistant."
    ;;
  run)
    mkdir -p "$CONFIG/custom_components"
    stop
    install
    ln -sfn "$ROOT/dev/configuration.yaml" "$CONFIG/configuration.yaml"
    ln -sfn "$ROOT/custom_components/mowsense" "$CONFIG/custom_components/mowsense"
    ln -sfn "$ROOT/dev/mowsense_sim" "$CONFIG/custom_components/mowsense_sim"
    cd "$CONFIG" # Python would find the custom_components of the repo first
    child=""
    trap '[[ -z "$child" ]] || kill "$child" 2>/dev/null || true' INT TERM HUP
    echo "Home Assistant: http://localhost:8123  (Ctrl+C stops it)"
    while true; do
      PATH="$VENV/bin:$PATH" "$VENV/bin/python" -m homeassistant -c "$CONFIG" &
      child=$!
      echo "$child" > "$PID"
      code=0
      wait "$child" || code=$?
      # After a signal, wait until it has really ended.
      while kill -0 "$child" 2>/dev/null; do code=0; wait "$child" || true; done
      [[ "$code" == 100 ]] || break # 100: a restart was asked for in Home Assistant
    done
    ;;
  *)
    echo "Usage: dev.sh [run|reset]" >&2
    exit 2
    ;;
esac
