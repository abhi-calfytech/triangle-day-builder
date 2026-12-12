#!/usr/bin/env bash
# Start Triangle Day Builder on http://localhost:8502
cd "$(dirname "$0")"
PY=python3; [ -x ../.venv/bin/python ] && PY=../.venv/bin/python; [ -x .venv/bin/python ] && PY=.venv/bin/python
exec "$PY" -m streamlit run app.py
