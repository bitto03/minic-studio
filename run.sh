#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || sh setup.sh
exec .venv/bin/python web_app.py
