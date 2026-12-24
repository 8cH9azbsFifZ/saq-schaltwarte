# SPDX-License-Identifier: GPL-3.0-or-later
"""Zifferblätter und Schilder als PNG. Gezeichnet als SVG, gerastert mit Chrome (Playwright).

Aufruf: python3 build/tex.py
        CHROME=/pfad/zu/chrome python3 build/tex.py
"""
import os, sys, math, json, base64, hashlib
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, 'build')
os.makedirs('tex', exist_ok=True)
from spec import *

FONT = ''
for fam, pat in (('S', 'sofia-sans-condensed-latin-%d-normal.woff2'), ('T', 'sofia-sans-latin-%d-normal.woff2')):
    for w in (400, 600, 700):
        p = 'docs/fonts/' + pat % w
        if os.path.exists(p):
            FONT += f"@font-face{{font-family:{fam};font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode(open(p, 'rb').read()).decode()})}}"
INK = '#14110d'
PAPER = '#ece7d8'


def key(t):
    return hashlib.md5(t.encode()).hexdigest()[:10]


def ge_dial(m):
    """Rundinstrument: Textur über das Quadrat 2R x 2R, Einheit 1000 = R. Drehpunkt bei (0, +pivot)."""
    py, ra, sw = GE['pivot'] * 1000, GE['scale_r'] * 1000, GE['sweep']
    P = lambda f, r: (r * math.sin(math.radians(-sw + 2 * sw * f)), py - r * math.cos(math.radians(-sw + 2 * sw * f)))
    o = []

    def tick(v, l, w, r0=ra):
        f = frac(m, v)
        a, b = P(f, r0), P(f, r0 + l)
        o.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" stroke-width="{w}"/>')

    a, b = P(0, ra), P(1, ra)
    o.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}A{ra} {ra} 0 0 1 {b[0]:.1f} {b[1]:.1f}" stroke-width="5" fill="none"/>')
    if m.get('band'):      # Doppellinie wie bei manchen GE-Skalen
        a, b = P(0, ra + 40), P(1, ra + 40)
        o.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}A{ra + 40} {ra + 40} 0 0 1 {b[0]:.1f} {b[1]:.1f}" stroke-width="3" fill="none"/>')
    for v in m.get('minor', []):
        tick(v, 40, 4)
    for v in m.get('mid', []):
        tick(v, 54, 5)
    for v, lab in m['major']:
        tick(v, 72, 8)
        if lab is None:
            continue
        t = P(frac(m, v), ra + 132)
        fs = 98 if len(lab) < 4 else 80
        o.append(f'<text x="{t[0]:.1f}" y="{t[1] + fs * .34:.1f}" font-size="{fs}" font-weight="600" transform="skewX(-9)" style="transform-box:fill-box;transform-origin:center">{lab}</text>')
    for v, lab in m.get('inner', []):
        t = P(frac(m, v), ra - 70)
        o.append(f'<text x="{t[0]:.1f}" y="{t[1] + 20:.1f}" font-size="56" font-weight="600">{lab}</text>')
        tick(v, -26, 5)
    ty = py - (ra + 268)
    o.append(f'<text x="0" y="{ty:.0f}" font-size="62" font-weight="700" letter-spacing="7">{m["unit"]}</text>')
    if m.get('brand'):
        o.append(f'<text x="0" y="{ty - 74:.0f}" font-size="74" font-weight="600" font-style="italic" font-family="Snell Roundhand,Apple Chancery,cursive">{m["brand"]}</text>')
    if m.get('mid_text'):
        o.append(f'<text x="0" y="{py - ra + 122:.0f}" font-size="92" font-weight="700" letter-spacing="34">{m["mid_text"]}</text>')
    mk = m.get('maker', 'GENERAL ELECTRIC CO. U.S.A.')
    o.append(f'<text x="0" y="{py - ra + 205:.0f}" font-size="27" font-weight="600" letter-spacing="4">{mk}</text>')
    body = ''.join(o).replace('<text', f'<text stroke="none" fill="{INK}"')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1000 -1000 2000 2000" width="1024" height="1024" text-anchor="middle" font-family="S" stroke="{INK}" fill="none">'
            f'<rect x="-1000" y="-1000" width="2000" height="2000" fill="{PAPER}" stroke="none"/>{body}</svg>')


def nick_dial(m):
    """Vernickeltes Rundinstrument: Zeiger hängt vom Drehpunkt oben, Skala unten. Einheit 1000 = R."""
    py, ra, sw = -NICK['pivot'] * 1000, NICK['scale_r'] * 1000, NICK['sweep']
    P = lambda f, r: (r * math.sin(math.radians(-sw + 2 * sw * f)), py + r * math.cos(math.radians(-sw + 2 * sw * f)))
    o = []
    a, b = P(0, ra), P(1, ra)
    o.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}A{ra} {ra} 0 0 0 {b[0]:.1f} {b[1]:.1f}" stroke-width="5" fill="none"/>')
    for v in m.get('minor', []):
        a, b = P(frac(m, v), ra), P(frac(m, v), ra - 38)
        o.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" stroke-width="4"/>')
    for v, lab in m['major']:
        a, b = P(frac(m, v), ra), P(frac(m, v), ra - 70)
        o.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" stroke-width="8"/>')
        t = P(frac(m, v), ra - 125)
        o.append(f'<text x="{t[0]:.1f}" y="{t[1] + 26:.1f}" font-size="74" font-weight="600" stroke="none" fill="{INK}">{lab}</text>')
    o.append(f'<text x="0" y="60" font-size="330" font-weight="400" stroke="none" fill="{INK}" font-family="T">{m["unit"]}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1000 -1000 2000 2000" width="1024" height="1024" text-anchor="middle" font-family="S" stroke="{INK}" fill="none">'
            f'<rect x="-1000" y="-1000" width="2000" height="2000" fill="#efe9d6" stroke="none"/>{"".join(o)}</svg>')


def edge_dial(m):
    """Profilinstrument: waagrechte Skala über einem dunklen Schlitz, der Zeiger läuft seitlich. Textur 4:1."""
    W, H = 1600, 400
    o = []
    X = lambda v: EDGE['x0'] * W + (EDGE['x1'] - EDGE['x0']) * W * frac(m, v)
    for v in m.get('minor', []):
        o.append(f'<path d="M{X(v):.1f} 168L{X(v):.1f} 196" stroke-width="3"/>')
    for v, lab in m['major']:
        o.append(f'<path d="M{X(v):.1f} 146L{X(v):.1f} 196" stroke-width="6"/>')
        if lab:
            fs = 76 if len(lab) < 4 else 62
            o.append(f'<text x="{X(v):.1f}" y="122" font-size="{fs}" font-weight="600" stroke="none" fill="{INK}" transform="skewX(-8)" style="transform-box:fill-box;transform-origin:center">{lab}</text>')
    if m.get('diamond'):
        x = X(m['diamond'])
        o.append(f'<path d="M{x:.1f} 318l16 26l-16 26l-16 -26z" fill="{INK}" stroke="none"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" text-anchor="middle" font-family="S" stroke="{INK}" fill="none">'
            f'<rect width="{W}" height="{H}" fill="{PAPER}" stroke="none"/><rect x="50" y="206" width="{W - 100}" height="96" fill="#0b0a09" stroke="none"/>{"".join(o)}</svg>')


SERIF = 'Copperplate,"Copperplate Gothic Bold",Baskerville,S'


def plate(lines, style='ivory'):
    """Bezeichnungsschild mit gravierter Schrift. Gibt (Breite in m, Höhe in m, SVG) zurück."""
    n = len(lines)
    longest = max(len(l) for l in lines)
    fs = 44
    wpx = max(240, int(longest * fs * .72 + 70))
    hpx = int(n * fs * 1.12 + 36)
    bg, fg = {'ivory': ('#e9e2cd', '#14110d'), 'brass': ('#000', '#fff'), 'black': ('#000', '#fff')}[style]
    t = ''.join(f'<text x="50%" y="{18 + fs * .82 + i * fs * 1.12:.0f}" font-size="{fs}" font-weight="700" letter-spacing="1.5" text-anchor="middle" fill="{fg}">{l}</text>' for i, l in enumerate(lines))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{wpx}" height="{hpx}" font-family=\'{SERIF}\'><rect width="100%" height="100%" fill="{bg}"/>{t}</svg>'
    scale = PLATE_MM_PER_PX / 1000
    return wpx * scale, hpx * scale, svg


def chart():
    """Papier des Linienschreibers: Raster und eine rote Kurve."""
    import random
    r = random.Random(7)
    g = ''.join(f'<path d="M{x} 0V1200" stroke="#9ab" stroke-width="{2 if x % 150 == 0 else 1}"/>' for x in range(30, 600, 30))
    g += ''.join(f'<path d="M0 {y}H600" stroke="#9ab" stroke-width="1"/>' for y in range(0, 1200, 40))
    x, pts = 300.0, []
    for y in range(0, 1200, 6):
        x += r.uniform(-5, 5) + (300 - x) * .04
        pts.append(f'{x:.0f} {y}')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="1200"><rect width="600" height="1200" fill="#f3efe2"/>{g}'
            f'<path d="M{" L".join(pts)}" fill="none" stroke="#b02a22" stroke-width="3"/></svg>')


def sign():
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="600" height="360" font-family="T" text-anchor="middle"><rect width="600" height="360" fill="#f4f1ea"/>'
            '<text x="300" y="150" font-size="52" font-weight="700" fill="#c0306a">ANVÄND LIVLINA OCH</text><text x="300" y="235" font-size="52" font-weight="700" fill="#c0306a">BÄLTE VID GÅNG I STEGEN</text></svg>')


def all_plates():
    return dict(PLATES)


if __name__ == '__main__':
    from playwright.sync_api import sync_playwright
    W = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=['--no-sandbox'])
        g = b.new_page(viewport={'width': 1700, 'height': 1100}, device_scale_factor=1)
        g.set_content(f'<style>{FONT}*{{margin:0}}svg{{display:block}}</style><div id=d></div>')
        g.evaluate('()=>Promise.all(["S","T"].flatMap(f=>[400,600,700].map(w=>document.fonts.load(w+" 20px "+f,"ÅÄÖ1"))))')

        def shot(svg, fn):
            g.evaluate('s=>{d.innerHTML=s;return document.fonts.ready}', svg)
            g.locator('svg').screenshot(path=fn)

        for m in meters:
            shot({'edge': edge_dial, 'nick': nick_dial, 'ge': ge_dial}[m['kind']](m), f'tex/d_{m["id"]}.png')
        shot(chart(), 'tex/x_chart.png')
        shot(sign(), 'tex/x_sign.png')
        for lines, st in all_plates().items():
            w, h, s = plate(list(lines), st)
            k = key('|'.join(lines) + st)
            W[k] = [w, h]
            shot(s, f'tex/p_{k}.png')
        for name, svg in EXTRA_SVG.items():
            shot(svg, f'tex/x_{name}.png')
        b.close()
    json.dump(W, open('tex/w.json', 'w'))
    print(len(meters), 'Zifferblätter,', len(W), 'Schilder')
