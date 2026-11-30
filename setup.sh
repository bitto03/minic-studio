#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
fi
.venv/bin/python -c "import sys; assert sys.version_info >= (3, 9), 'Python 3.9+ required'; print(sys.version)"
.venv/bin/python -m pip install --no-index -r requirements.txt
printf '%s\n' 'Setup complete. Run sh run.sh or activate with: . .venv/bin/activate'
