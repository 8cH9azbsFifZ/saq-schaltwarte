# SPDX-License-Identifier: GPL-3.0-or-later
"""Prüft, dass die Bilddaten zusammenpassen: jedes in geo.js genannte Bild liegt in docs/img, jede Ansicht hat ihr kleines
Startbild, und jedes Elfenbeinschild hat eine englische Fassung oder ist als gleichlautend vermerkt."""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "docs", "img")
sys.path.insert(0, os.path.join(ROOT, "build"))
import spec

GEO = json.loads(subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(require('./docs/geo.js')))"], cwd=ROOT, capture_output=True, check=True).stdout)
da = set(os.listdir(IMG))
soll = set()
for v, g in GEO["views"].items():
    soll |= {f"{v}.webp", f"{v}_m.webp"} | {f"{v}_z{i}.webp" for i in range(g["tiles"] ** 2)} | {f"{v}_en{i}.webp" for i in range(len(g.get("en", [])))}
    assert g["m"] <= 1920 and g["lq"].startswith("data:image/webp;base64,"), f"{v}: Startbild oder Vorschau fehlt"
    gross, klein = (os.path.getsize(os.path.join(IMG, f"{v}{e}.webp")) for e in ("", "_m"))
    assert klein < 220_000 and klein < gross / 2, f"{v}: Startbild zu groß ({klein} Bytes)"
    for id, e in g["items"].items():
        soll |= {f"{v}_{id}_{k}.webp" for k in e.get("s", {})} | {f"{v}_{id}_{k}_e.webp" for k in e.get("se", {})}
        assert set(e.get("se", {})) <= set(e.get("s", {})), f"{v} {id}: englisches Zustandsbild ohne schwedisches"
        if "ov" in e:
            soll.add(f"{v}_{id}_g.webp")
fehlt = sorted(soll - da)
assert not fehlt, f"Bilder fehlen: {fehlt[:8]}"
for v in ("wand", "motor", "regler", "sender", "halle"):
    assert GEO["views"][v].get("en"), f"{v}: keine englischen Schilder"

# Jedes Elfenbeinschild: englische Fassung oder ausdrücklich gleichlautend, nie beides und nichts Verwaistes
elf = {z for z, st in spec.PLATES.items() if st == "ivory"}
ohne = sorted(elf - set(spec.EN) - spec.SAME)
assert not ohne, f"Schilder ohne englische Fassung: {ohne}"
assert not set(spec.EN) & spec.SAME, "Schild zugleich übersetzt und gleichlautend"
assert set(spec.EN) | spec.SAME <= elf, f"Übersetzung ohne Schild: {sorted((set(spec.EN) | spec.SAME) - elf)}"
for sv, en in spec.EN.items():
    assert en and all(z == z.upper() and z.strip() for z in en), f"englisches Schild {en}"
print(f"Bilder: {len(soll)} genannt, alle vorhanden; {len(spec.EN)} Schilder englisch, {len(spec.SAME)} gleichlautend")
