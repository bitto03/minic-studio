#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || sh setup.sh
.venv/bin/python -m unittest -v
