# SPDX-License-Identifier: GPL-3.0-or-later
"""Rendert je Ansicht das Grundbild und alle Zustandsbilder der Bedienelemente.

Aufruf:  python build/render.py [Ansicht ...] [--samples 192] [--pct 100] [--only en]
Ansichten: wand, motor, regler, sender (Schalttafel), halle (Maschinenhalle) und antenne (Außenansicht). Ohne Angabe: alle.

Je Ansicht entstehen in out/<Ansicht>/:
  base.png            Grundbild ohne Instrumentengläser (die Zeiger zeichnet der Browser darunter)
  <id>_<k>.png        Ausschnitt des Bedienelements id im Zustand k
  <id>_g0.png, _g1    Ausschnitt eines Instruments ohne und mit Glas (daraus wird die Spiegelung)
  geo.json            Lage aller Elemente in Bildpunkten
  en_<i>.png, en.json Ausschnitt je Schild mit englischer Fassung und seine Lage
  en_<id>_<k>.png     Zustandsbilder neben einem Schild, englisch
pack.py setzt daraus die Bilder und Daten für den Browser zusammen.

--only en rendert nur die englischen Schilder nach und lässt alles andere in out/<Ansicht>/ stehen."""
import os, sys, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib
from lib import proj, proj_box, corners, show

NEEDLE = ('ge', 'nick', 'gauge')


def crop(rect, fn):
    x, y, w, h = rect
    r = lib.S.render
    r.use_border, r.use_crop_to_border = True, True
    r.border_min_x, r.border_max_x = x / lib.RX, (x + w) / lib.RX
    r.border_min_y, r.border_max_y = 1 - (y + h) / lib.RY, 1 - y / lib.RY
    r.filepath = fn
    bpy.ops.render.render(write_still=True)


def cam_matrix():
    """3x4-Matrix Weltpunkt (x, y, z, 1) -> (u, v, w) mit Bildpunkt (u/w, v/w): damit zeichnet der Browser in die Szene."""
    cam = lib.S.camera
    dg = bpy.context.evaluated_depsgraph_get()
    m = cam.calc_matrix_camera(dg, x=lib.RX, y=lib.RY) @ cam.matrix_world.inverted()
    P = [[(m[0][i] + m[3][i]) * lib.RX / 2 for i in range(4)], [(m[3][i] - m[1][i]) * lib.RY / 2 for i in range(4)], [m[3][i] for i in range(4)]]
    for q in ((0, 0, 0), (300, 40, 127), (1900, -200, 0)):       # Gegenprobe mit lib.proj
        u, v, w = (sum(P[r][i] * c for i, c in enumerate((*q, 1))) for r in range(3))
        a = proj(*q)
        assert w <= 0 or math.dist((u / w, v / w), a) < 1.5, (q, u / w, v / w, a)
    return P


def run(view, samples, pct, only=None):
    t0 = time.time()
    if view == 'halle':
        import hall as mod
        info = mod.build()
    elif view == 'antenne':
        import antenna as mod
        info = mod.build(samples)
    else:
        import wall as mod
        info = mod.build(view, samples=samples)
    S = lib.S
    S.cycles.samples = samples
    lib.RX, lib.RY = round(lib.RX * pct / 100), round(lib.RY * pct / 100)
    S.render.resolution_x, S.render.resolution_y = lib.RX, lib.RY
    S.render.resolution_percentage = 100
    S.render.use_persistent_data = False         # mit dauerhaften Renderdaten kippt in der Halle nach dem ersten Zustandswechsel die Beleuchtung
    S.cycles.use_auto_tile = True
    S.cycles.tile_size = 1024                    # 8K in Kacheln: sonst reicht der Grafikspeicher nicht
    S.render.image_settings.color_depth = '8'
    out = lib.OUT + view + '/'
    os.makedirs(out, exist_ok=True)
    glass = [o for o in S.objects if o.name.startswith('glass')]
    for o in glass:
        o.hide_render = True
    show(mod.DEF)
    if only != 'en':
        elements(view, mod, info, out, glass, t0)
    if hasattr(mod, 'english'):
        english(view, mod, out)
    print(view, 'fertig:', len(os.listdir(out)), 'Dateien,', round(time.time() - t0), 's', flush=True)


def english(view, mod, out):
    """Englische Schilder: Szene umstellen, je sichtbarem Schild einen Ausschnitt rendern. Der Browser legt sie über das Original.
    Zustandsbilder, deren Rahmen ein Schild berührt (Lichtschein einer Lampe, Schatten eines Hebels), kommen englisch dazu."""
    for f in os.listdir(out):
        if f.startswith('en_') or f == 'en.json':
            os.remove(out + f)
    en = []
    quads = mod.english()
    bpy.context.view_layer.update()              # ohne das steht die Kamera beim ersten Schild noch am Ursprung (--only en rendert vorher nichts)
    for q in quads:
        c = proj(*(sum(p[i] for p in q) / len(q) for i in range(3)))
        r = proj_box(q, 6)
        if not (8 < c[0] < lib.RX - 8 and 8 < c[1] < lib.RY - 8) or r[2] < 10 or r[3] < 8:
            continue
        crop(r, out + f'en_{len(en)}.png')
        en.append(dict(rect=r, quad=[proj(*p) for p in q]))
    json.dump(en, open(out + 'en.json', 'w'))
    hit = lambda a, b: a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
    n = 0
    for id, g in json.load(open(out + 'geo.json'))['items'].items():
        if g.get('n') and 'rect' in g and g['kind'] != 'rot' and any(hit(g['rect'], e['rect']) for e in en):
            for kk in range(g['n']):
                show({**mod.DEF, id: kk})
                crop(g['rect'], out + f'en_{id}_{kk}.png')
                n += 1
            show(mod.DEF)
    print(view, len(en), 'englische Schilder,', n, 'englische Zustandsbilder', flush=True)


def elements(view, mod, info, out, glass, t0):
    """Grundbild, Zustandsbilder und Gläser; schreibt geo.json."""
    S = lib.S
    for f in os.listdir(out):
        os.remove(out + f)
    S.render.use_border = False
    S.render.filepath = out + 'base.png'
    bpy.ops.render.render(write_still=True)
    print(view, 'Grundbild', round(time.time() - t0), 's', flush=True)
    geo = {}
    full = lambda lo, hi, pad=0: proj_box(corners(lo, hi), pad)

    def visible(lo, hi):
        """Mitte des Elements im Bild?"""
        c = proj((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)
        return 8 < c[0] < lib.RX - 8 and 8 < c[1] < lib.RY - 8

    for id, e in info.items():
        lo, hi = e['box']
        if not visible(lo, hi):
            continue
        k = e['kind']
        g = dict(kind=k, hit=full(lo, hi, 4))
        if view == 'wand':                       # Übersicht: nur Flächen zum Springen
            if id.startswith('sec_'):
                geo[id] = g
            continue
        if id.startswith('sec_'):
            continue
        if k in NEEDLE:
            p, a = proj(*e['pivot']), proj(*e['tip0'])
            g.update(x=p[0], y=p[1], r=round(math.dist(p, a), 1), a0=round(math.degrees(math.atan2(a[0] - p[0], p[1] - a[1])), 2), sw=e.get('sweep', 270))
            if e.get('win'):
                g['clip'] = [proj(*q) for q in e['win']]
        elif k == 'edge':
            g.update(a=proj(*e['a']), b=proj(*e['b']), y0=proj(*e['top'])[1], y1=proj(*e['bot'])[1])
        elif k == 'led':
            g['quad'] = [proj(*q) for q in e['quad']]
        elif k == 'level':
            g.update(a=proj(*e['a']), b=proj(*e['b']))
        if k in NEEDLE or k == 'edge':            # Glas: ohne und mit
            gl = e.get('glass') or (lo, hi)
            r = full(gl[0], gl[1], 6)
            if r[2] > 8 and r[3] > 8:
                g['ov'] = r
                crop(r, out + id + '_g0.png')
                for o in glass:
                    o.hide_render = False
                crop(r, out + id + '_g1.png')
                for o in glass:
                    o.hide_render = True
        if e.get('n'):
            r = full(lo, hi, 14)
            if r[2] > 8 and r[3] > 8:
                g.update(n=e['n'], rect=r, d=mod.DEF.get(id, 0))
                for kk in range(e['n']):
                    show({**mod.DEF, id: kk})
                    crop(r, out + f'{id}_{kk}.png')
                show(mod.DEF)
        for key in ('col', 'absolute', 'min', 'max'):
            if key in e:
                g[key] = e[key]
        geo[id] = g
    extra = dict(P=cam_matrix(), world=mod.WORLD) if view == 'antenne' else {}
    json.dump(dict(w=lib.RX, h=lib.RY, items=geo, **extra), open(out + 'geo.json', 'w'))
    print(view, len(geo), 'Elemente', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = {a[i][2:]: a[i + 1] for i in range(len(a) - 1) if a[i].startswith('--')}
    views = [v for i, v in enumerate(a) if not v.startswith('--') and (i == 0 or not a[i - 1].startswith('--'))] or ['wand', 'motor', 'regler', 'sender', 'halle', 'antenne']
    if len(views) > 1:                            # je Ansicht ein eigener Lauf: sauberer Speicher
        import subprocess
        for v in views:
            subprocess.run([sys.executable, os.path.abspath(__file__), v] + [x for k, w in opt.items() for x in ('--' + k, w)], check=True)
    else:
        run(views[0], int(opt.get('samples', 192)), float(opt.get('pct', 100)), opt.get('only'))
