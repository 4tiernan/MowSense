#!/usr/bin/env bash
# Run the Python checks on Linux or WSL: check.sh {setup|test|lint|docs|all} [args]
# Every check has a time limit and reads nothing from the terminal. Set CHECK_TIMEOUT_S
# to change the limit, and PYTEST_WORKERS (0 for none) to change how many tests run at
# once. Of 4 and 8 workers, 8 was faster on /mnt/c (115 s and 146 s, see docs/PLAN.md).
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
  curl -fsSL --max-time 300 -o "$tmp/$name.tar.gz" "$url/$name.tar.gz"
  curl -fsSL --max-time 300 -o "$tmp/$name.tar.gz.sha256" "$url/$name.tar.gz.sha256"
  (cd "$tmp" && sha256sum -c "$name.tar.gz.sha256")
  tar -xzf "$tmp/$name.tar.gz" -C "$tmp"
  mv "$tmp/$name/uv" "$UV"
  rm -rf "$tmp"
}

limited() { timeout -k 10 "${CHECK_TIMEOUT_S:-900}" "$@" </dev/null; }
run() { limited "$UV" run --locked --no-progress "$@"; }
run_tests() { run pytest -p no:cacheprovider -n "${PYTEST_WORKERS:-8}" "$@"; }

# Not the zensical command itself: its start script fails if the repo path has a space.
build_docs() { run python -m zensical build --strict "$@"; }

command="${1:-all}"
shift || true
ensure_uv

case "$command" in
  setup) limited "$UV" sync --locked --no-progress ;;
  lock) limited "$UV" lock --no-progress "$@" ;;
  test) run_tests "$@" ;;
  lint) run ruff check . "$@" ;;
  docs) build_docs "$@" ;;
  all)
    run ruff check .
    run_tests
    build_docs
    ;;
  *)
    echo "Usage: check.sh {setup|lock|test|lint|docs|all} [args]" >&2
    exit 2
    ;;
esac
