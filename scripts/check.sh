#!/usr/bin/env bash
# Run the Python checks on Linux or WSL: check.sh {setup|test|lint|docs|all} [args]
# uv, Python, caches and the virtual environment stay in git-ignored repo folders.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
ROOT="$PWD"

UV_VERSION="0.14.0"
export UV_PYTHON_INSTALL_DIR="$ROOT/.tools/python"
export UV_PYTHON_BIN_DIR="$ROOT/.tools/python-bin"
export UV_CACHE_DIR="$ROOT/.tools/uv-cache"
export UV_PROJECT_ENVIRONMENT="$ROOT/.venv-wsl"
export UV_PYTHON_PREFERENCE="only-managed"
export XDG_CACHE_HOME="$ROOT/.tools/cache"
export PYTHONDONTWRITEBYTECODE=1
UV="$ROOT/.tools/uv-$UV_VERSION/uv"

ensure_uv() {
  [[ -x "$UV" ]] && return
  local name="uv-x86_64-unknown-linux-gnu" tmp
  local url="https://github.com/astral-sh/uv/releases/download/$UV_VERSION"
  tmp="$ROOT/.tools/download"
  rm -rf "$tmp"
  mkdir -p "$tmp" "$(dirname "$UV")"
  curl -fsSL -o "$tmp/$name.tar.gz" "$url/$name.tar.gz"
  curl -fsSL -o "$tmp/$name.tar.gz.sha256" "$url/$name.tar.gz.sha256"
  (cd "$tmp" && sha256sum -c "$name.tar.gz.sha256")
  tar -xzf "$tmp/$name.tar.gz" -C "$tmp"
  mv "$tmp/$name/uv" "$UV"
  rm -rf "$tmp"
}

run() { "$UV" run --locked --no-progress "$@"; }

command="${1:-all}"
shift || true
ensure_uv

case "$command" in
  setup) "$UV" sync --locked --no-progress ;;
  lock) "$UV" lock --no-progress "$@" ;;
  test) run pytest -p no:cacheprovider "$@" ;;
  lint) run ruff check . "$@" ;;
  docs) run mkdocs build --strict "$@" ;;
  all)
    run ruff check .
    run pytest -p no:cacheprovider
    run mkdocs build --strict
    ;;
  *)
    echo "Usage: check.sh {setup|lock|test|lint|docs|all} [args]" >&2
    exit 2
    ;;
esac
