#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Alle Bilder neu rendern: 8K-Master je Ansicht, danach packen. Dauert auf einem Apple M4 mehrere Stunden.
# PY=venv/bin/python build/all.sh     (ohne PY: python3)
set -e
cd "$(dirname "$0")/.."
PY="${PY:-python3}"
"$PY" build/tex.py
"$PY" build/render.py wand motor regler sender halle antenne --samples "${SAMPLES:-128}" --pct "${PCT:-100}"
"$PY" build/pack.py
