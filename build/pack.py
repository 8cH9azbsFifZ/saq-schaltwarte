# SPDX-License-Identifier: GPL-3.0-or-later
"""Setzt aus den Renderbildern in out/ die Bilder und Daten für den Browser zusammen.

Aufruf:  python build/pack.py [Ansicht ...]
Aus dem 8K-Master je Ansicht entstehen in docs/img/:
  <ansicht>.webp              Grundbild in 4K (antenne_k.webp: kleine Vorschau)
  <ansicht>_z<i>.webp         16 Kacheln des 8K-Bildes zum Hineinzoomen
  <ansicht>_<id>_<k>.webp     Bedienelement id im Zustand k, freigestellt mit weichem Rand
  <ansicht>_<id>_g.webp       Spiegelung im Glas eines Instruments (wird über den Zeiger gelegt)
und docs/geo.js mit der Lage aller Elemente im 4K-Bild sowie docs/tags.json für den Server."""
import os, sys, json, glob, math
import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, 'build')
import spec

DST = 'docs/img/'
DW = 3840                                      # Breite des Bildes, das der Browser zuerst lädt
ORDER = ['wand', 'motor', 'regler', 'sender', 'halle', 'antenne']


def grain(h, w, seed, sigma):
    return np.random.default_rng(seed).normal(0, sigma, (h, w, 1)).astype(np.float32)


def finish(a, x0, y0, W, H, g):
    """Leichte Randabdunklung und Filmkorn, nach der Lage im Gesamtbild: Grundbild und Ausschnitte passen zusammen."""
    h, w = a.shape[:2]
    yy, xx = np.mgrid[y0:y0 + h, x0:x0 + w].astype(np.float32)
    r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) / math.sqrt(2)
    out = a.astype(np.float32) * (1 - .22 * r ** 2.6)[..., None] + g[y0:y0 + h, x0:x0 + w]
    return np.clip(out + .5, 0, 255).astype(np.uint8)


def load(fn):
    return np.asarray(Image.open(fn).convert('RGB'))


def down(img, f):
    return img if f == 1 else img.resize((round(img.width / f), round(img.height / f)), Image.LANCZOS)


def aligned(a, x, y, f):
    """Bettet einen Ausschnitt so ein, dass seine Kanten auf dem groben Raster liegen. Gibt (Bild, x, y) im groben Raster zurück."""
    f = int(f)
    if f == 1:
        return a, x, y
    px, py = x % f, y % f
    h, w = a.shape[:2]
    H, Wd = -(-(h + py) // f) * f, -(-(w + px) // f) * f
    b = np.zeros((H, Wd, a.shape[2]), a.dtype)
    b[py:py + h, px:px + w] = a
    return b, x // f, y // f


def sc(v, f):
    if isinstance(v, (list, tuple)):
        return [sc(x, f) for x in v]
    return round(v / f, 2)


def view(v, geo_all):
    src = f'out/{v}/'
    G = json.load(open(src + 'geo.json'))
    MW, MH = G['w'], G['h']
    f = max(1, MW // DW) if MW % DW == 0 else 1
    W, H = MW // f, MH // f
    g_d = grain(H, W, 7, 1.5)
    base = Image.fromarray(load(src + 'base.png'))
    bd = finish(np.asarray(down(base, f)), 0, 0, W, H, g_d)
    Image.fromarray(bd).save(f'{DST}{v}.webp', quality=86, method=6)
    if v == 'antenne':                          # kleines Bild für die Vorschau in der Schaltwarte und für Linkvorschauen
        Image.fromarray(bd).resize((1280, round(1280 * H / W)), Image.LANCZOS).save(f'{DST}{v}_k.webp', quality=84, method=6)
    tiles = 0
    if f > 1:                                   # Zoom-Kacheln aus dem Master
        g_m = grain(MH, MW, 11, 2.0)
        bm = finish(np.asarray(base), 0, 0, MW, MH, g_m)
        tiles, tw, th = 4, MW // 4, MH // 4
        for j in range(4):
            for i in range(4):
                Image.fromarray(bm[j * th:(j + 1) * th, i * tw:(i + 1) * tw]).save(f'{DST}{v}_z{j * 4 + i}.webp', quality=84, method=6)
        del bm, g_m
    items = {}
    for id, e in G['items'].items():
        o = dict(kind=e['kind'], hit=sc(e['hit'], f))
        for k in ('x', 'y', 'r', 'clip', 'a', 'b', 'y0', 'y1', 'quad'):
            if k in e:
                o[k] = sc(e[k], f)
        for k in ('a0', 'sw', 'col', 'absolute', 'n', 'd'):
            if k in e:
                o[k] = e[k]
        if 'ov' in e and os.path.exists(src + id + '_g1.png'):
            x, y, w, h = e['ov']
            d = np.clip(load(src + id + '_g1.png').astype(np.int16) - load(src + id + '_g0.png').astype(np.int16), 0, 255).astype(np.uint8)
            if d.max() > 6:
                d, x2, y2 = aligned(d, x, y, f)
                im = down(Image.fromarray(d), f)
                im.save(f'{DST}{v}_{id}_g.webp', quality=84, method=6)
                o['ov'] = [x2, y2, im.width, im.height]
        if e.get('n') and 'rect' in e:
            x, y, w, h = e['rect']
            d0 = load(src + f'{id}_{e["d"]}.png').astype(np.int16)
            o['s'] = {}
            for k in range(e['n']):
                if k == e['d']:
                    continue
                c = load(src + f'{id}_{k}.png')
                diff = np.abs(c.astype(np.int16) - d0).max(axis=2)
                m = Image.fromarray(((diff > 5) * 255).astype(np.uint8))
                m = m.filter(ImageFilter.MaxFilter(2 * int(3 * f) + 1)).filter(ImageFilter.GaussianBlur(2.2 * f))
                al = np.asarray(m).astype(np.float32)
                al = np.clip(al * 1.6, 0, 255)
                edge = int(2 * f)                # Rand des Ausschnitts immer durchsichtig
                al[:edge], al[-edge:], al[:, :edge], al[:, -edge:] = 0, 0, 0, 0
                rgba = np.dstack([c, al.astype(np.uint8)])
                rgba, x2, y2 = aligned(rgba, x, y, f)
                im = down(Image.fromarray(rgba, 'RGBA'), f)
                a2 = np.asarray(im)
                ys, xs = np.nonzero(a2[..., 3] > 2)
                if not len(xs):
                    continue
                bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
                cut = a2[by0:by1, bx0:bx1].copy()
                cut[..., :3] = finish(cut[..., :3], x2 + bx0, y2 + by0, W, H, g_d)
                Image.fromarray(cut, 'RGBA').save(f'{DST}{v}_{id}_{k}.webp', quality=88, method=6, exact=False)
                o['s'][k] = [int(x2 + bx0), int(y2 + by0), int(bx1 - bx0), int(by1 - by0)]
        items[id] = o
    geo_all[v] = dict(w=W, h=H, tiles=tiles, items=items)
    if 'P' in G:                                # Kamera und Weltpunkte der Außenansicht, Bildpunkte auf die Anzeigegröße umgerechnet
        geo_all[v].update(P=[[c / f for c in G['P'][0]], [c / f for c in G['P'][1]], G['P'][2]], world=G['world'])
    print(v, f'{W}x{H}', len(items), 'Elemente', 'mit Zoom' if tiles else '')


if __name__ == '__main__':
    os.makedirs(DST, exist_ok=True)
    want = sys.argv[1:] or [v for v in ORDER if os.path.exists(f'out/{v}/geo.json')]
    old = json.load(open('out/geo_all.json')) if os.path.exists('out/geo_all.json') else {}
    for v in want:
        for fn in glob.glob(f'{DST}{v}.webp') + glob.glob(f'{DST}{v}_*.webp'):
            os.remove(fn)
        view(v, old)
    json.dump(old, open('out/geo_all.json', 'w'))
    views = {v: old[v] for v in ORDER if v in old}
    keep = ('id', 'min', 'max', 'law', 'pts', 'mark', 'kind')
    meters = [{k: m[k] for k in keep if k in m} for m in spec.meters]
    for v in views.values():                    # Zeigerinstrumente der Halle
        for id, e in v['items'].items():
            if e['kind'] == 'gauge' and not any(m['id'] == id for m in meters):
                meters.append(dict(id=id, min=0, max=60, kind='gauge'))
    data = dict(views=views, meters=meters, switches=spec.SWITCHES, wheels=spec.WHEELS, push=spec.PUSH, lamps=spec.LAMPS, nwheel=spec.NWHEEL, ndial=spec.NDIAL)
    open('docs/geo.js', 'w').write('// erzeugt von build/pack.py: Lage aller Elemente in den Bildern und Skalen der Instrumente\nconst GEO=' + json.dumps(data, separators=(',', ':')) + ';\nif(typeof module!=="undefined")module.exports=GEO;\n')
    # Namen und Bereiche für den Anzeigeserver
    kinds = {}
    for v in views.values():
        for id, e in v['items'].items():
            kinds.setdefault(e['kind'], set()).add(id)
    sw = sorted((set(spec.SWITCHES) | kinds.get('switch', set())) - {'sw_stop'})
    extra = sorted(set(spec.LAMPS) | kinds.get('lamp', set()) | {'key', 'down', 'bell', 'f', 'w1', 'w2', 'wvar', 'tank1', 'tank2', 'ngen'})
    tags = dict(meters=[{k: m[k] for k in ('id', 'min', 'max', 'mark') if k in m} for m in meters], switches=sw, wheels=spec.WHEELS, extra=extra)
    json.dump(tags, open('docs/tags.json', 'w'), indent=1)
    used = {os.path.basename(p) for p in glob.glob(DST + '*.webp')}
    print(len(used), 'Bilder,', round(sum(os.path.getsize(DST + p) for p in used) / 1e6, 1), 'MB')
