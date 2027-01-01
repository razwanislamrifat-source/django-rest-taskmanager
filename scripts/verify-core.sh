set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPOSITORY_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
PYTHON="${PYTHON:-python3}"

if ! command -v "$PYTHON" >/dev/null 2>&1; then
    printf 'Python executable not found: %s\n' "$PYTHON" >&2
    exit 1
fi

if ! "$PYTHON" -c 'import django, flake8, pytest' >/dev/null 2>&1; then
    printf 'Install project dependencies first: %s -m pip install -r requirements.txt\n' "$PYTHON" >&2
    exit 1
fi

export DJANGO_SECRET_KEY="${DJANGO_SECRET_KEY:-$("$PYTHON" -c 'import secrets; print(secrets.token_urlsafe(50))')}"
export DATABASE_URL="${DATABASE_URL:-sqlite:////tmp/taskmanager-verify-$$.sqlite3}"

cd "$REPOSITORY_ROOT"
"$PYTHON" -m unittest discover -s scripts -p 'test_*.py' -v
"$PYTHON" -m flake8 app --count --select=E9,F63,F7,F82 --show-source --statistics

cd "$REPOSITORY_ROOT/app"
"$PYTHON" manage.py check
"$PYTHON" manage.py makemigrations --check --dry-run
"$PYTHON" -m pytest -q
