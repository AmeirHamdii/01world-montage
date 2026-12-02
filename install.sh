#!/usr/bin/env bash
# Linux / macOS installer. Creates .venv in this folder and installs everything (all free).
set -e
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
$PY -c 'import sys; assert sys.version_info >= (3, 9), "Python 3.9+ required"'
$PY -m venv .venv
. .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-optional.txt
pip install -e . --no-deps
cat > 01world-montage <<'LAUNCH'
#!/usr/bin/env bash
DIR="$(cd "$(dirname "$0")" && pwd)"
exec "$DIR/.venv/bin/python" -m o1montage "$@"
LAUNCH
chmod +x 01world-montage
echo
echo "Installed. Check it with:  ./01world-montage doctor"
echo "Note: raqm (HarfBuzz) must be present for Arabic joining. If doctor complains: sudo apt install libraqm0 (Linux) or brew install libraqm (macOS)."
