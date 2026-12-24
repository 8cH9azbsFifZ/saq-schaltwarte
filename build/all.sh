#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Alle Bilder neu rendern. Dauert auf 2 CPU-Kernen rund 40 Minuten.
set -e
cd "$(dirname "$0")/.."
python3 build/tex.py
for s in tafel omf rel hf; do python3 build/render.py $s 28; done
python3 build/render_hall.py 28 100
python3 build/pack.py
