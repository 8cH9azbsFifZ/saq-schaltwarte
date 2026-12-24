# SPDX-License-Identifier: GPL-3.0-or-later
"""Antennenanlage von SAQ Grimeton als Außenszene: sechs Gittertürme, Dachdrähte, Niederführungen,
Abstimmspulen und das Sendergebäude an einem Wintermorgen.

Weltkoordinaten in Metern, z nach oben, Boden bei z = 0. Turm 1 steht im Ursprung, die Turmreihe läuft
entlang +x, die Querarme liegen längs y. Die Kamera steht erhöht auf der Sonnenseite (+y) und blickt
schräg über die Reihe.

Belegte Maße (Quellen im Kopf der jeweiligen Konstante), alles andere ist nach Fotos nachgebaut:
  * sechs Türme, je 127 m hoch, Querarm 46 m, Abstand rund 380 m
  * acht Dachdrähte aus Phosphorbronze (ursprünglich zwölf), Durchhang rund 17 m, Isolatoren 2,9 m lang
  * an Turm 1 und 6 laufen die Dachdrähte schräg zur Spule hinunter (rund 180 m), an Turm 2 bis 5 führt
    ein Käfig aus sechs Drähten fast senkrecht zur Spule
  * Abstimmspulen 2,7 m Durchmesser, 1,8 m hoch, auf Betonsockel

Bewusst unmaßstäblich sind nur die Drähte: Das echte Seil ist rund 7,5 mm dick und wäre im Bild unsichtbar.
Die Dachdrähte sind hier mindestens achtmal so dick (WIRE_F) und wachsen mit der Entfernung zur Kamera, so
dass sie im fertigen Bild nirgends schmaler als WIRE_PX Bildpunkte sind (an Turm 6 rund 0,38 m).

Der Dunst ist kein Volumen, sondern ein Tiefennebel im Material (nebel()): schnell, rauschfrei, und es gibt
keine Nachbearbeitung außerhalb von Blender.

Alle Materialien sind prozedural; es gibt keine fremden Texturen, Modelle, Himmelsbilder oder Bildzeichen.

    python build/antenna.py <samples> <prozent> [x0,y0,x1,y1] [name]
        Probebild nach out/probe_antenne/test.png und world.json daneben.
        Der dritte Wert rendert nur einen Bildausschnitt (Anteile 0..1, Ursprung links oben).
        ANT_CPU=1 rechnet auf der CPU (wenn ein anderes Bild den Grafikspeicher belegt),
        ANT_EXPOSURE=<Wert> überschreibt die Belichtung.

Schnittstelle für render.py: VIEW, DEF, WORLD, build() -> INFO.
"""
import os
import sys
import math
import random
import json
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, noise as mnoise
import lib
from lib import N

VIEW = 'antenne'
DEF = {}
WORLD = {}
SCRATCH = lib.OUT + 'probe_antenne/'

# ---------------------------------------------------------------- Maße der Anlage
# Spannfelder 380/382/382/382/380 m: Schemazeichnung des Vereins Alexander (Vortrag CWRF26, Folie "The Antenna")
TX = (0.0, 380.0, 762.0, 1144.0, 1526.0, 1906.0)
TH = 127.0                      # Turmhöhe (UNESCO-Nominierung 1134, alexander.n.se)
ARM = 46.0                      # Länge des Querarms (alexander.n.se/radiostationen)
BASE = 24.0                     # Fußbreite: aus Fotos geschätzt
ZARM = 121.0                    # Unterkante des Querarms: geschätzt
INS = 2.9                       # Länge der Isolatorketten (alexander.n.se, Forum "antenna conductor details")
ZW = ZARM - INS                 # Höhe der Dachdrähte am Turm
SAG = 17.0                      # Durchhang je Spannfeld (ebd.)
WY = tuple(-21.0 + 6.0 * k for k in range(8))       # acht Dachdrähte, gleichmäßig über den Querarm verteilt
COILX = (-140.0, TX[1] - 42, TX[2] - 42, TX[3] - 42, TX[4] - 42, TX[5] + 138.0)     # Spulen: 181/179 m Schrägseil an den Enden
BUS = 13.0                      # Abgang der Niederführung vor Turm 2..5 (aus der Schemazeichnung)
ZSP, SPR = 10.5, 3.0            # Höhe und halbe Breite des Sammelbalkens über den Endspulen
COIL_Z = 3.4                    # Mitte der Spulenwicklung über dem Boden
WIRE_F = 8.0                    # Dickenfaktor der Drähte gegenüber dem echten Seil (7 x 2,5 mm, rund 7,5 mm)
R_TOP = .0075 / 2 * WIRE_F      # Halbmesser der Dachdrähte im Modell
WIRE_PX = 1.15                  # Mindestbreite der Drähte im fertigen Bild in Bildpunkten (macht ferne Drähte dicker)
R_CAGE, R_CW = .25, .03         # Käfig der Niederführung: Halbmesser (echt 0,125 m) und Draht
HOUSE = (-120.0, 78.0)          # Mitte des Sendergebäudes
FEEDX = -140.0                  # hier tritt die Speiseleitung aus der Rückwand

SKY = .2                        # Stärke des Himmels (die Sky-Textur liefert sehr große Werte)
NEBEL = ((1.4e-3, 10.0), (6e-5, 200.0))     # Tiefennebel: (Dichte am Boden je m, Skalenhöhe in m) für Bodennebel und Dunst
NEBEL_HELL = 1.0                # Helligkeit des Nebels gegenüber dem Horizonthimmel
# Sonne: Richtung gegen +x (nach +y gedreht) und Höhe in Grad; frei gewählt für das Bild
SUN_B, SUN_E = 52.0, 5.5
# Kamera: Ort, Blickrichtung gegen +x (negativ = nach -y), Neigung, Brennweite (Kleinbild)
CAM = dict(loc=(-330.0, 200.0, 85.0), bearing=-26.0, pitch=-6.0, lens=32.0)

SIEDLUNG = ((70, 162, .24), (128, 176, .18), (186, 190, .26), (250, 198, .15))     # Häuser der Funker an der Zufahrt (x, y, Drehung)
ROADS = []                      # (Punkte, Breite) für die Freihaltung beim Pflanzen
BLOCKS = []                     # Rechtecke (x0, x1, y0, y1), die frei bleiben


# ---------------------------------------------------------------- kleine Vektorhilfen (Tupel, schneller als Vector)
def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def _norm(a):
    l = _len(a) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _mid(a, b):
    return _lerp(a, b, .5)


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _perp(d):
    """Zwei Einheitsvektoren senkrecht zu d."""
    e1 = _norm(_cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)))
    return e1, _cross(d, e1)


def _tilt(d, e1, e2, az, t):
    """Richtung d um den Winkel t zur Seite az gekippt."""
    ca, sa, ct, st = math.cos(az), math.sin(az), math.cos(t), math.sin(t)
    return _norm(tuple(d[i] * ct + (e1[i] * ca + e2[i] * sa) * st for i in range(3)))


def span(a, b, sag, n):
    """Seil zwischen a und b als Parabel mit Durchhang sag, n Teilstücke."""
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, a[2] + (b[2] - a[2]) * i / n - 4 * sag * (i / n) * (1 - i / n))
            for i in range(n + 1)]


# ---------------------------------------------------------------- Netzsammler
class Geo:
    """Sammelt Stäbe, Quader und Rundkörper in einem einzigen Netz. So bleibt ein Turm ein Objekt,
    das für die übrigen fünf nur noch als Instanz gezeichnet wird."""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def _frame(self, a, b, nrm=None):
        d = _norm(_sub(b, a))
        u = _cross(d, nrm if nrm else ((0, 0, 1) if abs(d[2]) < .95 else (1, 0, 0)))
        if _len(u) < 1e-6:
            u = _cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0))
        u = _norm(u)
        return d, u, _cross(u, d)

    def beam(self, a, b, wu, wv=None, nrm=None, mat=0, caps=True):
        """Kantstab von a nach b; wv liegt in Richtung nrm (sonst nach oben)."""
        wv = wu if wv is None else wv
        d, u, v = self._frame(a, b, nrm)
        hu, hv, i = wu / 2, wv / 2, len(self.v)
        for p in (a, b):
            for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                self.v.append((p[0] + u[0] * hu * su + v[0] * hv * sv, p[1] + u[1] * hu * su + v[1] * hv * sv, p[2] + u[2] * hu * su + v[2] * hv * sv))
        for j in range(4):
            k = (j + 1) % 4
            self.f.append((i + j, i + 4 + j, i + 4 + k, i + k))
        self.m += [mat] * 4
        if caps:
            self.f += [(i, i + 1, i + 2, i + 3), (i + 7, i + 6, i + 5, i + 4)]
            self.m += [mat, mat]

    def lattice(self, a, b, w, nrm=None, mat=0, pitch=None):
        """Genieteter Gitterstab: vier Eckwinkel mit Zickzack-Vergitterung auf allen vier Seiten."""
        d, u, v = self._frame(a, b, nrm)
        L = _len(_sub(b, a))
        c = max(.05, .16 * w)
        o = (w - c) / 2
        cor = ((-o, -o), (o, -o), (o, o), (-o, o))
        ends = []
        for su, sv in cor:
            off = (u[0] * su + v[0] * sv, u[1] * su + v[1] * sv, u[2] * su + v[2] * sv)
            pa, pb = _add(a, off), _add(b, off)
            self.beam(pa, pb, c, c, v, mat, False)
            ends.append((pa, pb))
        n = max(1, round(L / (pitch or 1.25 * w)))
        bw = .10 * w + .03
        for j in range(4):
            k = (j + 1) % 4
            (a0, b0), (a1, b1) = ends[j], ends[k]
            mu, mv = cor[j][0] + cor[k][0], cor[j][1] + cor[k][1]
            fn = _norm((u[0] * mu + v[0] * mv, u[1] * mu + v[1] * mv, u[2] * mu + v[2] * mv))
            for i in range(n):
                even = (i + j) % 2 == 0
                p = _lerp(a0, b0, i / n) if even else _lerp(a1, b1, i / n)
                q = _lerp(a1, b1, (i + 1) / n) if even else _lerp(a0, b0, (i + 1) / n)
                self.beam(p, q, bw, .025, fn, mat, False)

    def box(self, x0, x1, y0, y1, z0, z1, mat=0):
        i = len(self.v)
        self.v += [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        self.f += [tuple(i + k for k in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
        self.m += [mat] * 6

    def frustum(self, a, b, ra, rb, n=6, mat=0, caps=False, rot=0.0):
        """Rundstab oder Kegelstumpf von a (Halbmesser ra) nach b (rb)."""
        d, u, v = self._frame(a, b)
        i = len(self.v)
        for p, r in ((a, ra), (b, rb)):
            for j in range(n):
                t = 2 * math.pi * (j + rot) / n
                c, s = math.cos(t) * r, math.sin(t) * r
                self.v.append((p[0] + u[0] * c + v[0] * s, p[1] + u[1] * c + v[1] * s, p[2] + u[2] * c + v[2] * s))
        for j in range(n):
            k = (j + 1) % n
            self.f.append((i + j, i + n + j, i + n + k, i + k))
        self.m += [mat] * n
        if caps:
            self.f += [tuple(i + j for j in range(n)), tuple(i + n + j for j in reversed(range(n)))]
            self.m += [mat, mat]

    def poly(self, pts, mat=0):
        i = len(self.v)
        self.v += list(pts)
        self.f.append(tuple(range(i, i + len(pts))))
        self.m.append(mat)

    def add(self, other, loc=(0, 0, 0), rot=0.0, s=1.0):
        """Übernimmt ein anderes Netz, um z gedreht, skaliert und verschoben."""
        i, c, sn = len(self.v), math.cos(rot) * s, math.sin(rot) * s
        self.v += [(loc[0] + x * c - y * sn, loc[1] + x * sn + y * c, loc[2] + z * s) for x, y, z in other.v]
        self.f += [tuple(i + k for k in q) for q in other.f]
        self.m += other.m

    def obj(self, name, mats, smooth=False, loc=(0, 0, 0), link=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in mats:
            me.materials.append(m)
        if len(mats) > 1:
            me.polygons.foreach_set('material_index', self.m)
        if smooth:
            me.shade_smooth()
        me.update()
        o = bpy.data.objects.new(name, me)
        o.location = loc
        if link:
            lib.S.collection.objects.link(o)
        return o


def inst(src, loc, rot=0.0, s=1.0, name=None):
    """Weitere Aufstellung desselben Netzes (Cycles zeichnet sie als Instanz)."""
    o = bpy.data.objects.new(name or src.name, src.data)
    o.location = loc
    o.rotation_euler = (0, 0, rot)
    o.scale = (s, s, s) if not isinstance(s, tuple) else s
    lib.S.collection.objects.link(o)
    return o


def wires(name, lines, r, m, res=1, cyc=(), px=0.0):
    """Mehrere Drähte als ein Kurvenobjekt; lines: Punktlisten, cyc: Nummern geschlossener Züge.

    px > 0: Der Draht wird mit der Entfernung zur Kamera dicker, so dass er im fertigen Bild (lib.RX breit)
    nirgends schmaler als px Bildpunkte ist. Sonst wären die Drähte ab dem zweiten Turm nicht mehr zu sehen."""
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions = '3D'
    c.bevel_depth = 1.0
    c.bevel_resolution = res
    c.use_fill_caps = True
    k_px = px / 2 / (lib.RX * CAM['lens'] / 36.0)
    for k, pts in enumerate(lines):
        s = c.splines.new('POLY')
        s.points.add(len(pts) - 1)
        s.points.foreach_set('co', [x for p in pts for x in (p[0], p[1], p[2], 1.0)])
        s.points.foreach_set('radius', [max(r, k_px * _len(_sub(p, CAM['loc']))) for p in pts])
        s.use_cyclic_u = k in cyc
    c.materials.append(m)
    o = bpy.data.objects.new(name, c)
    lib.S.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- Materialien
def cached(fn):
    """Wie lib.cached, aber auch mit benannten Argumenten; lib.reset() leert den Speicher."""
    def w(*a, **k):
        key = fn.__name__ + repr(a) + repr(sorted(k.items()))
        if key not in lib.MATS:
            lib.MATS[key] = fn(*a, **k)
        return lib.MATS[key]
    return w


def frost(n, col, amount=.6, scale=.8, lo=.15, hi=.9):
    """Legt Raureif auf alles, was nach oben zeigt; gibt Farbe und Maske zurück."""
    geo = n.new('NewGeometry')
    sep = n.new('SeparateXYZ')
    n.link(geo.outputs['Normal'], sep.inputs[0])
    top = n.ramp(sep.outputs['Z'], [(lo, 0.0), (hi, 1.0)])
    k = n.math('MULTIPLY', n.math('MULTIPLY', top, n.ramp(n.noise(scale, 4, .7), [(.25, .4), (.75, 1.0)])), amount)
    return n.mix(k, col, (.80, .84, .90)), k


@cached
def m_stahl():
    """Turmanstrich: grüngraue Ölfarbe, Rostfahnen, dünner Reif auf den Oberseiten."""
    n = N('turmstahl')
    d, f = n.noise(.3, 5, .65), n.noise(5, 4, .6)
    rust = n.ramp(n.math('ADD', n.math('MULTIPLY', d, .6), n.math('MULTIPLY', f, .4)), [(.55, 0.0), (.72, 1.0)])
    col = n.mix(n.ramp(f, [(.3, 0.0), (.7, 1.0)]), (.105, .125, .11), (.17, .19, .165))
    col = n.mix(n.math('MULTIPLY', rust, .75), col, (.23, .10, .045))
    col, k = frost(n, col, .3, 1.5)
    n.to(col, 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', rust, .3), .5), 'Roughness')
    n.set(spec=.4)
    return n.m


@cached
def m_bronze():
    """Phosphorbronze der Antennendrähte: warm, leicht angelaufen, glänzt im Streiflicht."""
    n = N('bronze')
    k = n.ramp(n.noise(.4, 4, .6), [(.3, 0.0), (.8, 1.0)])
    n.to(n.mix(k, (.80, .50, .25), (.50, .29, .14)), 'Base Color')
    n.set(metal=.9)
    n.to(n.math('ADD', n.math('MULTIPLY', k, .12), .42), 'Roughness')
    return n.m


@cached
def m_matt(name, col, rough=.8, fr=.0, scale=1.0, var=.25, metal=0.0, spec=.3, bump=0.0):
    """Einfache matte Oberfläche mit fleckiger Farbe und wahlweise Raureif."""
    n = N(name)
    d = n.noise(scale, 5, .65)
    c = n.mix(d, tuple(x * (1 - var) for x in col), tuple(min(1, x * (1 + var)) for x in col))
    if fr:
        c, k = frost(n, c, fr, scale * 1.7)
    n.to(c, 'Base Color')
    n.set(rough=rough, metal=metal, spec=spec)
    if bump:
        n.to(n.bump(n.noise(scale * 8, 4, .6), bump, .02), 'Normal')
    return n.m


@cached
def m_fenster(glow=1.2):
    """Fensterglas: spiegelt den Himmel, dahinter warmes Licht aus dem Maschinensaal."""
    n = N('fenster%.1f' % glow)
    d = n.noise(.6, 3, .6)
    n.set(col=(.03, .035, .04), rough=.06, spec=.8, emit=(1.0, .58, .25), es=glow)
    n.to(n.math('MULTIPLY', n.ramp(d, [(.3, .55), (.75, 1.0)]), glow), 'Emission Strength')
    return n.m


@cached
def m_zweig():
    """Feines Astwerk mit Raureif."""
    n = N('zweig')
    d = n.noise(.7, 3, .6)
    c = n.mix(d, (.12, .09, .075), (.22, .18, .15))
    geo = n.new('NewGeometry')
    sep = n.new('SeparateXYZ')
    n.link(geo.outputs['Normal'], sep.inputs[0])
    k = n.math('MULTIPLY', n.ramp(sep.outputs['Z'], [(-.3, 0.15), (.6, 1.0)]), n.ramp(n.noise(.25, 3, .6), [(.3, .45), (.7, .9)]))
    n.to(n.mix(k, c, (.78, .80, .84)), 'Base Color')
    n.set(rough=.85, spec=.25)
    return n.m


@cached
def m_nadel(col=(.028, .06, .03), fr=.5):
    """Nadelbäume: dunkles Grün, obenauf bereift."""
    n = N('nadel%r%r' % (col, fr))
    info = n.new('ObjectInfo')
    d = n.noise(.9, 4, .7)
    c = n.mix(d, tuple(x * .6 for x in col), tuple(x * 1.5 for x in col))
    c = n.mix(n.math('MULTIPLY', info.outputs['Random'], .5), c, (.05, .065, .03))
    c, k = frost(n, c, fr, 1.4, -.1, .75)
    n.to(c, 'Base Color')
    n.set(rough=.75, spec=.2)
    n.to(n.bump(n.noise(3.5, 4, .7), .9, .25), 'Normal')
    return n.m


def _sstep(n, x, a, b):
    m = n.new('MapRange')
    m.interpolation_type = 'SMOOTHSTEP'
    m.inputs['From Min'].default_value, m.inputs['From Max'].default_value = a, b
    n.link(x, m.inputs['Value'])
    return m.outputs[0]


def _cramp(n, src, stops):
    """Farbtreppe ohne Übergänge: jeder Wert gilt bis zur nächsten Stufe."""
    out = n.ramp(src, stops)
    out.node.color_ramp.interpolation = 'CONSTANT'
    return out


@cached
def m_boden():
    """Winterliches Ackerland: Feldstücke aus Voronoi-Zellen, je Feld eigene Frucht, Furchenrichtung und Farbe,
    Fahrgassen, Feldraine, Raureif. Unter der Antenne und um die Station liegt Weide. Die feinen Furchen
    blenden mit der Entfernung zur Kamera aus, damit in der Ferne nichts flimmert."""
    n = N('boden')
    P = n.tc.outputs['Object']
    sp = n.new('SeparateXYZ')
    n.link(P, sp.inputs[0])
    X, Y, Z = sp.outputs
    dist = n.new('CameraData').outputs['View Distance']
    # Feldzellen
    fc = n.coords((1 / 330, 1 / 210, 1))
    fc.node.inputs['Rotation'].default_value = (0, 0, .32)
    vor, edge = n.new('TexVoronoi'), n.new('TexVoronoi')
    for v in (vor, edge):
        v.voronoi_dimensions = '2D'
        v.inputs['Scale'].default_value = 1.0
        v.inputs['Randomness'].default_value = .82
        n.link(fc, v.inputs['Vector'])
    edge.feature = 'DISTANCE_TO_EDGE'
    rs = n.new('SeparateXYZ')
    n.link(vor.outputs['Color'], rs.inputs[0])
    r1, r2, r3 = rs.outputs
    n1, n2, n3 = n.noise(.006, 4, .6), n.noise(.05, 5, .65), n.noise(1.3, 4, .6)
    # Weide unter der Antenne und Rasen um die Station
    wob = n.math('MULTIPLY', n.math('SUBTRACT', n.noise(.011, 2, .5), .5), 9)
    yy = n.math('ABSOLUTE', n.math('ADD', Y, wob))
    cor = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, _sstep(n, yy, 64, 70)),
                 n.math('MULTIPLY', _sstep(n, X, -560, -550), n.math('SUBTRACT', 1.0, _sstep(n, X, 2330, 2340))))
    st = n.math('MULTIPLY', n.math('MULTIPLY', _sstep(n, X, -330, -322), n.math('SUBTRACT', 1.0, _sstep(n, n.math('ADD', X, wob), 300, 308))),
                n.math('MULTIPLY', _sstep(n, Y, -10, 0), n.math('SUBTRACT', 1.0, _sstep(n, n.math('ADD', Y, wob), 225, 232))))
    weide = n.math('GREATER_THAN', n.math('MAXIMUM', cor, st), .5)
    t = n.math('ADD', n.math('MULTIPLY', r1, n.math('SUBTRACT', 1.0, weide)), n.math('MULTIPLY', weide, .9))
    # Frucht je Feld: Pflugland, Wintersaat, Stoppel, Weide
    base = _cramp(n, t, [(0, (.105, .070, .046)), (.22, (.070, .150, .045)), (.44, (.34, .26, .125)), (.60, (.150, .170, .070)), (.80, (.21, .185, .095))])
    par = n.new('SeparateXYZ')       # x = Furchen, y = Reif, z = Fahrgassen
    n.link(_cramp(n, t, [(0, (1.0, .20, 0.0)), (.22, (.4, .20, 1.0)), (.44, (.6, .30, .7)), (.60, (0.0, .40, 0.0)), (.80, (0.0, .44, 0.0))]), par.inputs[0])
    # Furchen in der Richtung des Feldes
    rot = n.new('VectorRotate')
    rot.rotation_type = 'Z_AXIS'
    n.link(P, rot.inputs['Vector'])
    n.link(n.math('MULTIPLY', r2, math.pi), rot.inputs['Angle'])
    wave = n.new('TexWave', wave_type='BANDS', bands_direction='X', wave_profile='SIN')
    wave.inputs['Scale'].default_value = .314 / 1.6
    wave.inputs['Distortion'].default_value = 2.5
    wave.inputs['Detail'].default_value = 2.0
    wave.inputs['Detail Scale'].default_value = .12
    n.link(rot.outputs[0], wave.inputs['Vector'])
    near = n.math('SUBTRACT', 1.0, _sstep(n, dist, 260, 620))
    fur = n.math('MULTIPLY', n.math('MULTIPLY', n.math('SUBTRACT', wave.outputs[1], .5), par.outputs[0]), near)
    fur = n.math('MULTIPLY', fur, n.ramp(n.noise(.09, 3, .6), [(.3, .25), (.7, .8)]))               # Furchen ungleich tief
    rv = n.new('SeparateXYZ')
    n.link(rot.outputs[0], rv.inputs[0])
    tram = n.math('LESS_THAN', n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('MULTIPLY', rv.outputs[1], 1 / 21)), .5)), .04)
    tram = n.math('MULTIPLY', n.math('MULTIPLY', tram, par.outputs[2]), n.math('SUBTRACT', 1.0, _sstep(n, dist, 2200, 5000)))
    # Farbe
    tint = n.math('MULTIPLY', n.math('ADD', n.math('MULTIPLY', r3, .45), .78), n.math('ADD', n.math('MULTIPLY', n1, .5), .75))
    tint = n.math('MULTIPLY', tint, n.math('ADD', n.math('MULTIPLY', n2, .4), .8))
    tint = n.math('MULTIPLY', tint, n.math('ADD', n.math('MULTIPLY', fur, .9), 1.0))
    tint = n.math('MULTIPLY', tint, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', tram, .45)))
    col = n.mix(1.0, base, tint, 'MULTIPLY')
    col = n.mix(n.math('MULTIPLY', n.ramp(n2, [(.5, 0.0), (.72, 1.0)]), .45), col, (.26, .22, .12))      # dürres Gras
    rain = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, _sstep(n, edge.outputs['Distance'], .004, .014)), n.math('SUBTRACT', 1.0, weide))
    col = n.mix(n.math('MULTIPLY', rain, .85), col, (.115, .105, .06))
    fr = n.math('MULTIPLY', par.outputs[1], n.ramp(n.noise(.03, 4, .65), [(.3, .6), (.7, 1.3)]))
    fr = n.math('MULTIPLY', fr, n.ramp(n.noise(.0018, 3, .6), [(.3, .75), (.7, 1.3)]))          # Kälteseen: weite Flecken mit mehr Reif
    gras = n.noise(9.0, 3, .7)                                                                  # Grasbüschel und Schollen
    grasn = n.math('MULTIPLY', n.math('SUBTRACT', gras, .5), n.math('SUBTRACT', 1.0, _sstep(n, dist, 150, 420)))
    fr = n.math('MULTIPLY', fr, n.math('ADD', n.math('MULTIPLY', grasn, 1.6), 1.0))             # Reif sitzt auf den Halmspitzen
    fr = n.math('MULTIPLY', fr, n.math('ADD', n.math('MULTIPLY', fur, 1.3), 1.0))
    fr = n.math('MINIMUM', n.math('MAXIMUM', fr, 0.0), .8)
    col = n.mix(fr, col, (.80, .845, .91))
    wald = _sstep(n, n.math('ADD', Z, n.math('MULTIPLY', n.math('SUBTRACT', n1, .5), 10)), 4, 10)
    col = n.mix(wald, col, (.03, .04, .032))
    n.to(col, 'Base Color')
    n.set(rough=.9, spec=.25)
    n.to(n.bump(n.math('ADD', n.math('ADD', fur, n.math('MULTIPLY', n3, .3)), n.math('MULTIPLY', grasn, .5)), .8, .12), 'Normal')
    return n.m


# ---------------------------------------------------------------- Himmel und Dunst
def sky_node(nodes, disc):
    """Sky-Textur mit dem Sonnenstand der Szene; disc: mit Sonnenscheibe (nur für die Welt)."""
    sk = nodes.new('ShaderNodeTexSky')
    for typ in ('MULTIPLE_SCATTERING', 'NISHITA', 'HOSEK_WILKIE'):
        try:
            sk.sky_type = typ
            break
        except Exception:
            continue
    sk.sun_elevation = math.radians(SUN_E)
    sk.sun_rotation = math.radians(90 - SUN_B)        # 0 = Sonne über +y, wächst im Uhrzeigersinn nach +x
    for k, v in (('sun_disc', disc), ('sun_size', math.radians(.545)), ('sun_intensity', 1.0), ('air_density', 1.0), ('aerosol_density', 1.8), ('ozone_density', 1.0)):
        try:
            setattr(sk, k, v)
        except Exception:
            pass
    return sk


def himmel(strength=SKY):
    """Himmel aus der Sky-Textur (Mehrfachstreuung) mit Sonnenscheibe als einziger Lichtquelle,
    darüber dünne, von der tiefen Sonne angestrahlte Schleierwolken."""
    w = bpy.data.worlds.new('himmel')
    lib.S.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    L = nt.links.new
    bg = next(x for x in nt.nodes if x.type == 'BACKGROUND')
    sk = sky_node(nt.nodes, True)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    L(tc.outputs['Generated'], sp.inputs[0])

    def mth(op, a, b=None):
        m = nt.nodes.new('ShaderNodeMath')
        m.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                L(v, m.inputs[i])
        return m.outputs[0]

    # Blickrichtung auf eine Wolkenebene abbilden: zum Horizont hin rücken die Streifen zusammen
    zz = mth('ADD', mth('MAXIMUM', sp.outputs[2], 0.0), .09)
    cb = nt.nodes.new('ShaderNodeCombineXYZ')
    L(mth('DIVIDE', sp.outputs[0], zz), cb.inputs[0])
    L(mth('DIVIDE', sp.outputs[1], zz), cb.inputs[1])
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (.16, .55, 1)
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(SUN_B + 70))
    L(cb.outputs[0], mp.inputs[0])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 1.0
    nz.inputs['Detail'].default_value = 7
    nz.inputs['Roughness'].default_value = .62
    nz.inputs['Distortion'].default_value = .9
    L(mp.outputs[0], nz.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .47, .78
    L(nz.outputs[0], rp.inputs[0])
    hz = nt.nodes.new('ShaderNodeMapRange')
    hz.interpolation_type = 'SMOOTHSTEP'
    hz.inputs['From Min'].default_value, hz.inputs['From Max'].default_value = .02, .16
    L(sp.outputs[2], hz.inputs['Value'])
    mask = mth('MULTIPLY', mth('MULTIPLY', rp.outputs[0], hz.outputs[0]), .65)
    lit = nt.nodes.new('ShaderNodeMixRGB')
    lit.blend_type = 'MULTIPLY'
    lit.inputs[0].default_value = 1.0
    lit.inputs[2].default_value = (2.3, 1.75, 1.45, 1)
    L(sk.outputs[0], lit.inputs[1])
    mx = nt.nodes.new('ShaderNodeMixRGB')
    L(mask, mx.inputs[0])
    L(sk.outputs[0], mx.inputs[1])
    L(lit.outputs[0], mx.inputs[2])
    L(mx.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
    return w


def nebel():
    """Tiefennebel ohne Volumen: hinter jede Oberfläche kommt eine Mischung mit der Farbe des Horizonts.

    Der Anteil folgt aus der optischen Dicke zwischen Kamera und Bildpunkt für zwei Schichten, deren Dichte
    mit der Höhe exponentiell abnimmt (Bodennebel, Skalenhöhe NEBEL[0][1], und Dunst, NEBEL[1][1]); das
    Integral längs des Sehstrahls ist geschlossen lösbar. So liegt der Nebel in der Ferne dicht am Boden,
    die Turmspitzen ragen heraus, und das Bild bleibt frei von Volumenrauschen. Die Nebelfarbe ist der
    Himmel knapp über dem Horizont in Blickrichtung: zur Sonne hin hell und warm, ihr abgewandt kühl."""
    grp = bpy.data.node_groups.new('nebel', 'ShaderNodeTree')
    grp.interface.new_socket('Fac', in_out='OUTPUT', socket_type='NodeSocketFloat')
    grp.interface.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketColor')
    nd, L = grp.nodes, grp.links.new

    def mth(op, a, b=None):
        m = nd.new('ShaderNodeMath')
        m.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                L(v, m.inputs[i])
        return m.outputs[0]

    out = nd.new('NodeGroupOutput')
    geo = nd.new('ShaderNodeNewGeometry')
    dist = nd.new('ShaderNodeCameraData').outputs['View Distance']
    sp = nd.new('ShaderNodeSeparateXYZ')
    L(geo.outputs['Position'], sp.inputs[0])
    zp = mth('MAXIMUM', sp.outputs[2], 0.0)
    # Nebelbänke: die Dichte des Bodennebels schwankt über das Land
    nz = nd.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = .0011
    nz.inputs['Detail'].default_value = 3
    L(geo.outputs['Position'], nz.inputs['Vector'])
    bank = mth('ADD', mth('MULTIPLY', nz.outputs[0], 1.5), .25)
    tau = None
    for k, (rho, H) in enumerate(NEBEL):
        a = CAM['loc'][2] / H
        b = mth('DIVIDE', zp, H)
        den = mth('SUBTRACT', b, a)
        den = mth('ADD', den, mth('MULTIPLY', mth('LESS_THAN', mth('ABSOLUTE', den), 1e-3), 2e-3))
        f = mth('DIVIDE', mth('SUBTRACT', math.exp(-a), mth('EXPONENT', mth('MULTIPLY', b, -1.0))), den)
        t = mth('MULTIPLY', mth('MULTIPLY', dist, rho), f)
        if k == 0:
            t = mth('MULTIPLY', t, bank)
        tau = t if tau is None else mth('ADD', tau, t)
    fog = mth('SUBTRACT', 1.0, mth('EXPONENT', mth('MULTIPLY', tau, -1.0)))
    L(mth('MULTIPLY', fog, nd.new('ShaderNodeLightPath').outputs['Is Camera Ray']), out.inputs['Fac'])
    # Farbe: Himmel knapp über dem Horizont in Blickrichtung
    vm = nd.new('ShaderNodeVectorMath')
    vm.operation = 'MULTIPLY'
    vm.inputs[1].default_value = (-1, -1, 0)
    L(geo.outputs['Incoming'], vm.inputs[0])
    va = nd.new('ShaderNodeVectorMath')
    va.operation = 'ADD'
    va.inputs[1].default_value = (0, 0, .035)
    L(vm.outputs[0], va.inputs[0])
    vn = nd.new('ShaderNodeVectorMath')
    vn.operation = 'NORMALIZE'
    L(va.outputs[0], vn.inputs[0])
    sk = sky_node(nd, False)
    L(vn.outputs[0], sk.inputs[0])
    mx = nd.new('ShaderNodeMixRGB')
    mx.blend_type = 'MULTIPLY'
    mx.inputs[0].default_value = 1.0
    mx.inputs[2].default_value = (SKY * NEBEL_HELL,) * 3 + (1,)
    L(sk.outputs[0], mx.inputs[1])
    L(mx.outputs[0], out.inputs['Color'])
    for m in bpy.data.materials:
        nt = m.node_tree
        o = nt and next((x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL'), None)
        if not o or not o.inputs['Surface'].links:
            continue
        src = o.inputs['Surface'].links[0].from_socket
        g, em, mix = nt.nodes.new('ShaderNodeGroup'), nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeMixShader')
        g.node_tree = grp
        nt.links.new(g.outputs['Color'], em.inputs['Color'])
        nt.links.new(g.outputs['Fac'], mix.inputs[0])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], o.inputs['Surface'])


# ---------------------------------------------------------------- Gelände
def hill(x, y):
    """Höhe des Geländes: eben im Umkreis der Anlage, in der Ferne flache bewaldete Rücken."""
    px = min(max(x, 0.0), TX[-1])
    m = smooth(2600, 6500, math.hypot(x - px, y))
    if m <= 0:
        return 0.0
    v = mnoise.fractal(Vector((x / 5200, y / 5200, 3.7)), 1.0, 2.0, 4)
    return m * max(0.0, v * .5 + .42) ** 1.5 * 115


def gelaende():
    n, x0, y0, d = 281, -19000.0, -21000.0, 150.0
    v = [(x0 + i * d, y0 + j * d, hill(x0 + i * d, y0 + j * d)) for j in range(n) for i in range(n)]
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
    g = Geo()
    g.v, g.f, g.m = v, f, [0] * len(f)
    return g.obj('boden', [m_boden()], smooth=True)


def ribbon(g, pts, w, z=.04, mat=0):
    """Weg als flaches Band entlang eines Linienzugs."""
    k = len(pts)
    left, right = [], []
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, k - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / l * w / 2, dx / l * w / 2
        left.append((p[0] + nx, p[1] + ny, z))
        right.append((p[0] - nx, p[1] - ny, z))
    for i in range(k - 1):
        g.poly((right[i], right[i + 1], left[i + 1], left[i]), mat)
    ROADS.append((pts, w))


def dense(pts, step=40.0):
    """Verfeinert einen Linienzug zu einer weichen Kurve (Catmull-Rom)."""
    out = []
    k = len(pts)
    for i in range(k - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, k - 1)]
        m = max(1, round(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / step))
        for j in range(m):
            t = j / m
            out.append(tuple(.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
    out.append(pts[-1])
    return out


def wege():
    g = Geo()
    hx, hy = HOUSE
    # Hof um das Sendergebäude, Weg entlang der Türme, Zufahrt mit Allee, Landstraße hinter der Anlage
    g.poly(((hx - 52, hy + 8, .03), (hx + 62, hy + 8, .03), (hx + 62, hy + 27, .03), (hx - 52, hy + 27, .03)), 0)
    BLOCKS.append((hx - 54, hx + 64, hy - 14, hy + 29))
    ribbon(g, dense([(hx + 50, hy + 14), (-40, 60), (-10, 30), (40, 19), (200, 18)]) + [(x, 18.0) for x in range(260, 2100, 60)], 3.2, .04, 0)
    acc = dense([(hx + 62, hy + 20), (-20, 112), (120, 146), (420, 186), (900, 250), (1500, 300), (2700, 390)])
    ribbon(g, acc, 5.0, .05, 1)
    ribbon(g, dense([(-900, -250), (0, -355), (520, -470), (1100, -560), (1900, -610), (3000, -760), (5200, -900)], 60), 6.0, .05, 1)
    g.obj('wege', [m_matt('kies', (.27, .245, .21), .9, .35, .6, .2, bump=.4), m_matt('strasse', (.12, .12, .125), .8, .3, .5, .15)])
    return acc


def zaun(g, pts, step=3.2, close=False):
    """Koppelzaun: Holzpfosten mit zwei Latten entlang eines Linienzugs."""
    pts = list(pts) + ([pts[0]] if close else [])
    prev = None
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        for i in range(n + (1 if k == len(pts) - 2 else 0)):
            x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            g.box(x - .07, x + .07, y - .07, y + .07, -.2, 1.3, 0)
            if prev:
                for z in (.55, 1.05):
                    g.beam((prev[0], prev[1], z), (x, y, z), .04, .12, None, 0, False)
            prev = (x, y)


def umfeld():
    """Kleinteiliges im Vordergrund, das den Maßstab zeigt: Pferdekoppel mit Unterstand vor der Allee,
    Hecken um die Gärten der Funkersiedlung."""
    g = Geo()
    zaun(g, [(-95, 128), (35, 160), (12, 222), (-116, 186)], close=True)
    zaun(g, [(-37, 142), (-52, 204)])
    g.obj('koppelzaun', [m_matt('zaunholz', (.21, .18, .15), .9, .45, 3, .25)])
    haus(7, 4.5, 2.4, 22, ROT, 'blech', 77, (14, 198, 0), 1.2, 'unterstand')
    h = Geo()
    for x, y, rot in SIEDLUNG:
        c, sn = math.cos(rot), math.sin(rot)
        q = [(x + u * c - v * sn, y + u * sn + v * c) for u, v in ((-13, -9), (13, -9), (13, 13), (-13, 13), (-13, -3))]
        for a, b in zip(q, q[1:]):
            h.beam((a[0], a[1], .5), (b[0], b[1], .5), .8, 1.1, None, 0)
    h.obj('hecken', [m_nadel((.022, .036, .02), .5)])


def free(x, y, r=0.0):
    """Darf an (x, y) etwas stehen? Frei bleiben der Streifen unter den Drähten, Wege und Gebäude."""
    if abs(y) < 62 + r and -230 < x < TX[-1] + 230:
        return False
    for x0, x1, y0, y1 in BLOCKS:
        if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
            return False
    for pts, w in ROADS:
        for a, b in zip(pts, pts[1:]):
            if min(a[0], b[0]) - 20 > x or max(a[0], b[0]) + 20 < x or min(a[1], b[1]) - 20 > y or max(a[1], b[1]) + 20 < y:
                continue
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = min(1.0, max(0.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1.0)))
            if math.hypot(x - a[0] - dx * t, y - a[1] - dy * t) < w / 2 + 2.5 + r:
                return False
    return True


def in_view(x, y, left=22.0, right=8.0):
    """Liegt der Punkt im Blickkeil der Kamera (mit Rand in Grad)? Spart Objekte, die nie ins Bild kommen.
    Links kommt die Sonne her, dort bleibt mehr Rand für Schatten, die ins Bild fallen."""
    cx, cy = CAM['loc'][0], CAM['loc'][1]
    b = (math.degrees(math.atan2(y - cy, x - cx)) - CAM['bearing'] + 180) % 360 - 180
    h = math.degrees(math.atan(18 / CAM['lens']))
    return -h - right < b < h + left


def bild(x, y, z=0.0):
    """Bildkoordinaten (u nach rechts, v nach oben, Bildmitte 0, Ränder bei +-1) eines Punktes; None hinter der Kamera."""
    b, p = math.radians(CAM['bearing']), math.radians(CAM['pitch'])
    d = (math.cos(b) * math.cos(p), math.sin(b) * math.cos(p), math.sin(p))
    rt = (math.sin(b), -math.cos(b), 0.0)
    up = _cross(rt, d)
    q = _sub((x, y, z), CAM['loc'])
    w = sum(q[i] * d[i] for i in range(3))
    if w < 1:
        return None
    f = CAM['lens'] / 18.0
    return f * sum(q[i] * rt[i] for i in range(3)) / w, f * sum(q[i] * up[i] for i in range(3)) / w * 16 / 9


def angeschnitten(x, y, h):
    """Stünde ein Baum der Höhe h hier so, dass der untere Bildrand ihn abschneidet (Fuß draußen, Krone im Bild)?"""
    a, b = bild(x, y, 0.0), bild(x, y, h)
    return bool(a and b and abs(a[0]) < 1.1 and a[1] < -.97 and b[1] > -1.0)


# ---------------------------------------------------------------- Turm
def hw(z):
    """Halbe Breite des Turms (Achsmaß der Eckstiele) in der Höhe z: breiter Fuß, schlanker Schaft."""
    pts = ((0.0, BASE / 2), (12.0, 8.6), (23.0, 6.3), (33.64, 4.7), (ZARM, 1.9))
    for (z0, w0), (z1, w1) in zip(pts, pts[1:]):
        if z <= z1:
            return w0 + (w1 - w0) * (z - z0) / (z1 - z0)
    return pts[-1][1]


def turm():
    """Ein Gitterturm als Netz: vier Eckstiele als Gitterstäbe, unten drei gespreizte Geschosse mit K- und
    Kreuzverbänden, darüber der Schaft mit Kreuzverbänden, oben der 46 m lange Querarm als Fachwerk.
    Die Höhe +33,64 m (Übergang zum Schaft) nennt der Pflegeplan der UNESCO-Unterlagen."""
    g = Geo()
    lev = [1.0, 12.0, 23.0, 33.64]
    z = lev[-1]
    while z < ZARM - 2:
        z += .92 * 2 * hw(z)
        lev.append(z)
    k = (ZARM - 33.64) / (lev[-1] - 33.64)
    lev = lev[:4] + [33.64 + (q - 33.64) * k for q in lev[4:]]
    cs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    P = lambda c, q: (c[0] * hw(q), c[1] * hw(q), q)
    wl = lambda q: .66 - .42 * q / ZARM                 # Breite der Eckstiele
    wd = lambda q: .30 - .17 * q / ZARM                 # Breite der Streben
    for i, (z0, z1) in enumerate(zip(lev, lev[1:])):
        for c in cs:
            g.lattice(P(c, z0), P(c, z1), wl(z0), mat=0)
        for j in range(4):
            c0, c1 = cs[j], cs[(j + 1) % 4]
            fn = _norm((c0[0] + c1[0], c0[1] + c1[1], 0))
            A0, B0, A1, B1 = P(c0, z0), P(c1, z0), P(c0, z1), P(c1, z1)
            w = wd(z0)
            bar = (lambda a, b, ww: g.lattice(a, b, ww, fn)) if w > .2 else (lambda a, b, ww: g.beam(a, b, ww, ww * .6, fn))
            if i == 0:                                   # Fußgeschoss: K-Verband mit Hilfsstäben
                M = _mid(A1, B1)
                g.lattice(A0, M, .44, fn)
                g.lattice(B0, M, .44, fn)
                for F, T in ((A0, A1), (B0, B1)):
                    D, Lm = _mid(F, M), _mid(F, T)
                    g.beam(Lm, D, .18, .12, fn)
                    g.beam(D, T, .18, .12, fn)
                    g.beam(_lerp(F, T, .25), _lerp(F, M, .25), .14, .1, fn)
            else:                                        # Kreuzverband
                bar(A0, B1, w)
                bar(B0, A1, w)
                if i < 3:                                # Riegel durch den Kreuzungspunkt
                    g.beam(_mid(A0, A1), _mid(B0, B1), .18, .12, fn)
            (g.lattice if w > .2 else g.beam)(A1, B1, w if w > .2 else .16, nrm=(0, 0, 1))
        if i < 3 or i % 2 == 0:                          # waagrechte Aussteifung
            g.beam(P(cs[0], z1), P(cs[2], z1), .13, .09)
            g.beam(P(cs[1], z1), P(cs[3], z1), .13, .09)
    # Querarm: Untergurte waagrecht, Obergurte zur Mitte ansteigend, Breite zu den Enden abnehmend
    ys = [1.9 + (ARM / 2 - 1.9) * q / 7 for q in range(8)]
    bx = lambda y: 1.9 - 1.1 * max(0.0, abs(y) - 1.9) / (ARM / 2 - 1.9)
    zt = lambda y: ZARM + 4.7 - 3.6 * max(0.0, abs(y) - 1.9) / (ARM / 2 - 1.9)
    for sy in (-1, 1):
        for q in range(7):
            ya, yb = sy * ys[q], sy * ys[q + 1]
            for sx in (-1, 1):
                a, b = (sx * bx(ya), ya, ZARM), (sx * bx(yb), yb, ZARM)
                ta, tb = (sx * bx(ya) * .55, ya, zt(ya)), (sx * bx(yb) * .55, yb, zt(yb))
                g.beam(a, b, .22, .22)
                g.beam(ta, tb, .18, .18)
                g.beam(b, tb, .1, .1)
                g.beam(a, tb, .1, .1) if q % 2 == 0 else g.beam(ta, b, .1, .1)
            g.beam((-bx(yb), yb, ZARM), (bx(yb), yb, ZARM), .12, .12)
            g.beam((-bx(yb) * .55, yb, zt(yb)), (bx(yb) * .55, yb, zt(yb)), .1, .1)
            g.beam((-bx(ya), ya, ZARM), (bx(yb), yb, ZARM), .08, .08)
            g.beam((bx(ya), ya, ZARM), (-bx(yb), yb, ZARM), .08, .08)
        for sx in (-1, 1):                               # Kopfbänder vom Schaft unter den Arm
            g.lattice((sx * hw(lev[-3]), sy * hw(lev[-3]), lev[-3]), (sx * bx(ys[2]), sy * ys[2], ZARM), .22)
    for sx in (-1, 1):                                   # Mittelfeld und Spitze
        g.beam((sx * 1.9, -1.9, ZARM), (sx * 1.9, 1.9, ZARM), .22, .22)
        g.beam((sx * 1.045, -1.9, zt(0)), (sx * 1.045, 1.9, zt(0)), .18, .18)
        for sy in (-1, 1):
            g.beam((sx * 1.9, sy * 1.9, ZARM), (sx * 1.045, sy * 1.9, zt(0)), .14, .14)
            g.beam((sx * 1.045, sy * 1.9, zt(0)), (0, 0, TH - .6), .1, .1)
    for sy in (-1, 1):
        g.beam((-1.045, sy * 1.9, zt(0)), (1.045, sy * 1.9, zt(0)), .12, .12)
    g.frustum((0, 0, TH - .7), (0, 0, TH), .09, .02, 6)
    for y in WY:                                         # Traversen für die Isolatorketten
        g.beam((-bx(y), y, ZARM - .05), (bx(y), y, ZARM - .05), .16, .16)
    # Fundamente, Winde und Korb des Aufzugs
    for c in cs:
        g.frustum((c[0] * BASE / 2, c[1] * BASE / 2, -.3), (c[0] * BASE / 2, c[1] * BASE / 2, 1.25), 2.4, 1.5, 4, 1, True, .5)
    g.box(3.0, 6.2, -5.4, -3.2, .35, 2.3, 2)
    g.box(2.6, 6.6, -5.8, -2.8, -.2, .35, 1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.beam((sx * .9, sy * .9, .5), (sx * .9, sy * .9, 3.6), .07, .07, mat=2)
    for q in (.5, 1.6, 3.6):
        for a, b in (((-.9, -.9), (.9, -.9)), ((.9, -.9), (.9, .9)), ((.9, .9), (-.9, .9)), ((-.9, .9), (-.9, -.9))):
            g.beam((*a, q), (*b, q), .06, .06, mat=2)
    return g.obj('turm', [m_stahl(), m_matt('beton', (.42, .41, .38), .9, .5, .5, .2, bump=.3), m_matt('blech', (.36, .38, .37), .5, .3, .8, .1)], link=False)


def isolator():
    """Hängeisolator: Stab mit zwei Glocken aus braun glasiertem Porzellan."""
    g = Geo()
    g.frustum((0, 0, 0), (0, 0, -INS), .035, .035, 6, 0)
    for z in (-.7, -1.75):
        g.frustum((0, 0, z), (0, 0, z - .5), .07, .30, 12, 1)
        g.frustum((0, 0, z - .5), (0, 0, z - .56), .30, .22, 12, 1, True)
    g.frustum((0, 0, -INS), (0, 0, -INS + .12), .09, .09, 8, 0, True)
    return g.obj('isolator', [m_matt('eisen', (.07, .07, .07), .5, 0, 3, .2, .8), lib.m_plain('porzellan', (.16, .07, .04), 0.0, .15, .6)], smooth=True, link=False)


def spule():
    """Abstimmspule: achteckiger Betonsockel, darauf Holzständer auf Stützisolatoren mit zwölf Windungen
    aus dicker Litze (Wicklung 2,7 m Durchmesser, 1,8 m hoch)."""
    g = Geo()
    g.frustum((0, 0, -.2), (0, 0, 2.2), 2.1, 1.85, 8, 0, True, .5)
    g.frustum((0, 0, 2.2), (0, 0, 2.34), 1.98, 1.98, 8, 0, True, .5)
    R = 1.35
    for i in range(8):
        a = (i + .5) * math.pi / 4
        p = (1.22 * math.cos(a), 1.22 * math.sin(a))
        g.frustum((*p, 2.34), (*p, 2.6), .12, .07, 8, 3)
        g.beam((*p, 2.6), (*p, 4.62), .14, .14, mat=1)
        b = (i + 1.5) * math.pi / 4
        g.beam((*p, 4.55), (1.22 * math.cos(b), 1.22 * math.sin(b), 4.55), .1, .1, mat=1)
    for k in range(12):
        z = 2.72 + k * 1.8 / 11
        ring = [(R * math.cos((i + .5) * math.pi / 4), R * math.sin((i + .5) * math.pi / 4), z) for i in range(8)]
        for i in range(8):
            g.frustum(ring[i], ring[(i + 1) % 8], .048, .048, 6, 2)
    g.frustum((0, 0, 4.6), (0, 0, 5.2), .25, .06, 10, 3)
    # Lattenzaun um den Sockel
    for sx, sy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        a, b = (sx * 4.2 - sy * 4.2, sy * 4.2 + sx * 4.2), (sx * 4.2 + sy * 4.2, sy * 4.2 - sx * 4.2)
        for q in (.5, 1.1):
            g.beam((*a, q), (*b, q), .05, .1, mat=1)
        for i in range(5):
            p = (a[0] + (b[0] - a[0]) * i / 4, a[1] + (b[1] - a[1]) * i / 4)
            g.beam((*p, 0), (*p, 1.3), .1, .1, mat=1)
    mats = [m_matt('sockel', (.55, .54, .50), .9, .45, .6, .15, bump=.3), m_matt('holz', (.10, .075, .055), .8, .3, 2, .3),
            m_matt('litze', (.34, .17, .075), .45, 0, 6, .3, .7, .5), lib.m_plain('porzellan', (.16, .07, .04), 0.0, .15, .6)]
    return g.obj('spule', mats, link=False)


def mast_holz():
    """Holzmast mit Traverse und zwei Stützisolatoren (Erdungsnetz und Speiseleitung)."""
    g = Geo()
    g.frustum((0, 0, -.3), (0, 0, 5.6), .12, .085, 8, 0)
    g.beam((-.7, 0, 5.2), (.7, 0, 5.2), .1, .1, mat=0)
    for x in (-.6, .6):
        g.frustum((x, 0, 5.25), (x, 0, 5.5), .06, .035, 6, 1)
    return g.obj('holzmast', [m_matt('mastholz', (.13, .10, .075), .85, .35, 1.5, .3), lib.m_plain('porzellan', (.16, .07, .04), 0.0, .15, .6)], smooth=True, link=False)


def antenne():
    """Türme, Dachdrähte, Niederführungen, Spulen, Erdungsleitungen; füllt WORLD."""
    t = turm()
    for i, x in enumerate(TX):
        inst(t, (x, 0, 0), name='turm%d' % (i + 1))
    iso = isolator()
    for x in TX:
        for y in WY:
            inst(iso, (x, y, ZARM - .1))
    br = m_bronze()
    cx0, cx5 = COILX[0], COILX[5]
    lines, wworld, fans = [], [], [[], []]
    for y in WY:
        ys = y * SPR / 21.0
        a = [(x, y, ZW) for x in TX]
        f0 = span((cx0, ys, ZSP), a[0], 3.0, 10)
        f5 = span(a[5], (cx5, ys, ZSP), 3.0, 10)
        pts = f0[:]
        ww = [a[0]]
        for p, q in zip(a, a[1:]):
            pts += span(p, q, SAG, 24)[1:]
            ww += span(p, q, SAG, 12)[1:]
        lines.append(pts + f5[1:])
        wworld.append([tuple(round(c, 2) for c in p) for p in ww])
        fans[0].append([tuple(round(c, 2) for c in p) for p in reversed(f0)])
        fans[1].append([tuple(round(c, 2) for c in p) for p in f5])
    wires('dachdraehte', lines, R_TOP, br, px=WIRE_PX)
    # Niederführungen
    down, cage, rings, thin = [], [], [], []
    zb = ZW - 4 * SAG * (BUS / 382) * (1 - BUS / 382)
    for i in range(1, 5):
        xb = TX[i] - BUS
        top, bot = (xb, 0.0, zb), (COILX[i], 0.0, 5.3)
        mid = [(top[0] + (bot[0] - top[0]) * q / 12, 0.0, top[2] + (bot[2] - top[2]) * q / 12 - 6.0 * (q / 12) * (1 - q / 12)) for q in range(13)]
        down.append([tuple(round(c, 2) for c in p) for p in mid])
        for k in range(6):
            a = k * math.pi / 3
            cage.append([(p[0] + R_CAGE * math.cos(a), R_CAGE * math.sin(a), p[2]) for p in mid[:-1]] + [mid[-1]])
        for p in mid[1:-1]:
            rings.append([(p[0] + R_CAGE * math.cos(k * math.pi / 4), R_CAGE * math.sin(k * math.pi / 4), p[2]) for k in range(8)])
        lines2 = [(xb, WY[0], zb)] + [(xb, y, zb - .4) for y in WY[1:-1]] + [(xb, WY[-1], zb)]
        thin.append(lines2)
    for cx, sgn in ((cx0, -1), (cx5, 1)):                # Sammelbalken an den Endspulen, abgespannt nach außen
        thin.append([(cx, -SPR - .3, ZSP), (cx, SPR + .3, ZSP)])
        for sy in (-1, 1):
            thin.append([(cx, sy * SPR, ZSP), (cx + sgn * 17, sy * 5, .6)])
        cage.append([(cx, 0, ZSP), (cx + sgn * .4, 0, 7.5), (cx, 0, 5.3)])
    wires('niederfuehrung', cage, R_CW, br, px=WIRE_PX * .8)
    wires('kaefigringe', rings, .02, br, cyc=set(range(len(rings))))
    wires('querseile', thin, R_TOP * .8, br, px=WIRE_PX * .8)
    f0c = span((cx0, 0.0, ZSP), (TX[0], 0.0, ZW), 3.0, 10)
    f5c = span((TX[5], 0.0, ZW), (cx5, 0.0, ZSP), 3.0, 10)
    down = [[tuple(round(c, 2) for c in p) for p in reversed(f0c)] + [(cx0, 0.0, 5.3)]] + down + [[tuple(round(c, 2) for c in p) for p in f5c] + [(cx5, 0.0, 5.3)]]
    # Spulen, Ankerklötze, Erdungsleitungen auf Holzmasten (sieben Anschlüsse je Seite, 100 m neben der Achse)
    sp, mast = spule(), mast_holz()
    g = Geo()
    erd = []
    rnd = random.Random(7)
    for i, cx in enumerate(COILX):
        inst(sp, (cx, 0, 0), math.pi / 8)
        BLOCKS.append((cx - 6, cx + 6, -6, 6))
        if i in (0, 5):
            for sy in (-1, 1):
                g.box(cx + (-18 if i == 0 else 16), cx + (-16 if i == 0 else 18), sy * 5 - 1, sy * 5 + 1, -.2, .7)
        for sy in (-1, 1):
            for j in range(-3, 4):
                tx_, ty = cx + 54.0 * j, sy * 100.0
                pts = [(cx, sy * 1.6, 4.4)]
                for q in (1, 2, 3):
                    px, py = cx + (tx_ - cx) * q / 3, sy * 5 + (ty - sy * 5) * q / 3
                    if free_block(px, py):
                        inst(mast, (px, py, 0), rnd.uniform(0, 3))
                        pts.append((px, py, 5.45))
                if len(pts) > 1:
                    erd.append([p for a, b in zip(pts, pts[1:]) for p in span(a, b, .5, 4)[:-1]] + [pts[-1]])
    g.obj('ankerkloetze', [m_matt('beton', (.42, .41, .38), .9, .5, .5, .2, bump=.3)])
    wires('erdungsleitungen', erd, .02, m_matt('kupferalt', (.20, .13, .08), .6, 0, 3, .2, .6))
    # Speiseleitung: zwei Drähte auf Masten von der Rückwand des Gebäudes zur ersten Spule
    hy = HOUSE[1] - 10.0
    feed = [(FEEDX, hy, 6.2), (FEEDX, hy - 22, 5.6), (FEEDX, 24.0, 5.6), (FEEDX, 2.2, 3.0)]
    for p in feed[1:3]:
        inst(mast, (p[0], p[1], 0), 0)
    wires('speiseleitung', [[(p[0] + s * .6, p[1], p[2]) for p in feed] for s in (-1, 1)], .025, br)
    WORLD.update(
        towers=[dict(base=(x, 0.0, 0.0), top=(x, 0.0, TH), arm=((x, -ARM / 2, ZARM), (x, ARM / 2, ZARM))) for x in TX],
        wires=wworld, fans=fans, down=down, coils=[(x, 0.0, COIL_Z) for x in COILX],
        feed=feed, house=(HOUSE[0], HOUSE[1], 5.0))


def free_block(x, y):
    """Steht (x, y) außerhalb aller Gebäude und Höfe?"""
    return not any(x0 - 2 < x < x1 + 2 and y0 - 2 < y < y1 + 2 for x0, x1, y0, y1 in BLOCKS)


# ---------------------------------------------------------------- Gebäude
def satteldach(g, x0, x1, y0, y1, z, rh, mat, wall, over=.35, ridge='x'):
    """Flaches Satteldach mit Giebeldreiecken; ridge: Richtung des Firsts."""
    if ridge == 'x':
        ym = (y0 + y1) / 2
        g.poly(((x0 - over, y0 - over, z), (x1 + over, y0 - over, z), (x1 + over, ym, z + rh), (x0 - over, ym, z + rh)), mat)
        g.poly(((x1 + over, y1 + over, z), (x0 - over, y1 + over, z), (x0 - over, ym, z + rh), (x1 + over, ym, z + rh)), mat)
        g.poly(((x0, y1, z), (x0, y0, z), (x0, ym, z + rh)), wall)
        g.poly(((x1, y0, z), (x1, y1, z), (x1, ym, z + rh)), wall)
    else:
        xm = (x0 + x1) / 2
        g.poly(((x0 - over, y1 + over, z), (x0 - over, y0 - over, z), (xm, y0 - over, z + rh), (xm, y1 + over, z + rh)), mat)
        g.poly(((x1 + over, y0 - over, z), (x1 + over, y1 + over, z), (xm, y1 + over, z + rh), (xm, y0 - over, z + rh)), mat)
        g.poly(((x0, y0, z), (x1, y0, z), (xm, y0, z + rh)), wall)
        g.poly(((x1, y1, z), (x0, y1, z), (xm, y1, z + rh)), wall)


def fenster(g, c, f, s, z0, w, h, axis='y', nx=3, nz=4, glas=2, rahmen=3, sims=4):
    """Sprossenfenster in einer Wand. axis 'y': Wand bei y = f, Mitte bei x = c; s = Richtung nach außen."""
    def bx(a0, a1, d0, d1, q0, q1, m):
        d0, d1 = sorted((f + s * d0, f + s * d1))
        if axis == 'y':
            g.box(a0, a1, d0, d1, q0, q1, m)
        else:
            g.box(d0, d1, a0, a1, q0, q1, m)
    bx(c - w / 2, c + w / 2, -.02, .03, z0, z0 + h, glas)
    for i in range(nx + 1):
        a = c - w / 2 + w * i / nx
        bx(a - .05, a + .05, .03, .1, z0, z0 + h, rahmen)
    for j in range(nz + 1):
        q = z0 + h * j / nz
        bx(c - w / 2, c + w / 2, .03, .1, q - .05, q + .05, rahmen)
    bx(c - w / 2 - .18, c + w / 2 + .18, 0, .18, z0 - .16, z0, sims)
    bx(c - w / 2 - .28, c + w / 2 + .28, 0, .22, z0 + h + .28, z0 + h + .46, sims)


def station():
    """Sendergebäude nach den Fotos schlicht nachgebaut: langer Maschinensaal mit hohen Sprossenfenstern,
    höherer Mittelbau mit Eingang, niedriger Anbau, umlaufendes Gesims, flaches Blechdach, Schornstein."""
    g = Geo()
    PU, SO, GL, RA, GE, DA = 0, 1, 2, 3, 4, 5

    def block(x0, x1, y0, y1, h, rh, ridge='x'):
        g.box(x0 - .06, x1 + .06, y0 - .06, y1 + .06, -.2, .9, SO)
        g.box(x0, x1, y0, y1, .9, h, PU)
        g.box(x0 - .38, x1 + .38, y0 - .38, y1 + .38, h - .62, h - .3, GE)
        g.box(x0 - .2, x1 + .2, y0 - .2, y1 + .2, h - .3, h + .12, GE)
        satteldach(g, x0, x1, y0, y1, h + .12, rh, DA, GE, .25, ridge)

    block(-14, 39, -8.5, 8.5, 7.6, 1.5)                 # Maschinensaal
    block(-27, -14, -10, 10, 10.4, 1.3, 'y')            # Mittelbau
    block(-39, -27, -7.5, 7.5, 6.2, 1.2)                # Anbau
    g.box(-8, 30, -3.2, 3.2, 8.6, 10.5, PU)             # Dachaufbau mit Fensterband
    g.box(-8.3, 30.3, -3.5, 3.5, 10.5, 10.75, GE)
    satteldach(g, -8, 30, -3.2, 3.2, 10.75, .6, DA, GE, .3)
    for s in (-1, 1):
        for x in range(-6, 30, 3):
            fenster(g, x + .5, s * 3.2, s, 9.0, 2.2, 1.1, 'y', 3, 1)
    g.box(20, 21.7, -7.2, -5.5, 7.6, 14.2, PU)          # Schornstein
    g.box(19.85, 21.85, -7.35, -5.35, 14.2, 14.5, GE)
    for s, yf in ((1, 8.5), (-1, -8.5)):                # Saalfenster
        for i in range(9):
            fenster(g, -9.5 + 5.6 * i, yf, s, 1.7, 1.9, 4.2)
    for s, yf in ((1, 10.0), (-1, -10.0)):              # Mittelbau: Tür, Fenster, Lisenen
        for x in (-25.2, -15.8):
            fenster(g, x, yf, s, 1.7, 1.4, 4.0, 'y', 2, 4)
        for x in (-25.2, -20.5, -15.8):
            fenster(g, x, yf, s, 7.6, 1.1, 1.2, 'y', 2, 2)
        for x in (-27, -22.9, -18.1, -14):
            g.box(x - .35, x + .35, min(yf, yf + s * .18), max(yf, yf + s * .18), .9, 9.8, GE)
    fenster(g, -20.5, 10.0, 1, 4.1, 2.6, 1.5, 'y', 4, 2)
    g.box(-21.8, -19.2, 10.0, 10.1, .3, 3.9, RA)        # Tür
    g.box(-22.6, -18.4, 10.0, 11.4, 4.0, 4.2, GE)       # Vordach
    for s, yf in ((1, 7.5), (-1, -7.5)):
        for x in (-36, -30.5):
            fenster(g, x, yf, s, 1.6, 1.5, 3.2, 'y', 2, 3)
    for y in (-4.2, 4.2):
        fenster(g, y, 39.0, 1, 1.7, 1.9, 4.2, 'x')
        fenster(g, y, -39.0, -1, 1.6, 1.5, 3.2, 'x', 2, 3)
    hx, hy = HOUSE
    mats = [m_matt('putz', (.60, .555, .44), .9, 0, .5, .07, bump=.25), m_matt('sockelputz', (.30, .29, .27), .9, .2, .8, .15), m_fenster(1.6), m_matt('rahmen', (.55, .55, .52), .5, 0, 2, .05),
            m_matt('gesims', (.64, .61, .52), .8, .25, 1.2, .08), m_matt('blechdach', (.10, .105, .11), .45, .45, .5, .2, .3)]
    o = g.obj('sendergebaeude', mats, loc=(hx, hy, 0))
    # Nebengebäude: Enteisungstrafo an der ersten Spule, Garage mit Ziegeldach
    h = Geo()
    h.box(-3.5, 3.5, -2.6, 2.6, 0, 4.6, 0)
    satteldach(h, -3.5, 3.5, -2.6, 2.6, 4.6, .7, 5, 4, .3)
    fenster(h, 0, 2.6, 1, 1.4, 1.2, 1.8, 'y', 2, 2)
    h.obj('trafohaus', mats, loc=(COILX[0] - 19, 22, 0))
    BLOCKS.append((COILX[0] - 24, COILX[0] - 14, 18, 26))
    haus(12, 9, 3.3, 28, (.60, .555, .44), 'ziegel', seed=3, loc=(hx + 78, hy + 34, 0), rot=.25, name='garage')
    return o


HAUS = {}


def haus_netz(L, W, H, pitch, wall, roof, seed=0, lit=.35):
    """Einfaches Haus mit Satteldach, Schornstein und Fenstern; Längsseite entlang x."""
    key = (L, W, H, pitch, wall, roof, seed)
    if key in HAUS:
        return HAUS[key]
    r = random.Random(seed)
    g = Geo()
    rh = W / 2 * math.tan(math.radians(pitch))
    g.box(-L / 2, L / 2, -W / 2, W / 2, -.3, H, 0)
    satteldach(g, -L / 2, L / 2, -W / 2, W / 2, H, rh, 1, 0, .45)
    for sx in (-1, 1):                                    # Eckbretter
        for sy in (-1, 1):
            g.box(sx * L / 2 - .1, sx * L / 2 + .1, sy * W / 2 - .1, sy * W / 2 + .1, 0, H, 2)
    if L < 20:
        cx = r.uniform(-L / 5, L / 5)
        g.box(cx - .4, cx + .4, -.4, .4, H + rh - .6, H + rh + 1.0, 3)
        k = max(2, int(L / 3.2))
        for s in (-1, 1):
            for i in range(k):
                x = -L / 2 + L * (i + .5) / k
                y0, y1 = sorted((s * W / 2, s * (W / 2 + .04)))
                g.box(x - .5, x + .5, y0, y1, 1.0, 2.3, 5 if r.random() < lit else 4)
                y0, y1 = sorted((s * (W / 2 + .04), s * (W / 2 + .08)))
                for q in (x - .55, x + .47, x - .04):
                    g.box(q, q + .08, y0, y1, .95, 2.35, 2)
    else:                                                 # Scheunentor
        g.box(-1.9, 1.9, W / 2, W / 2 + .05, 0, 3.6, 4)
    roofm = {'ziegel': m_matt('ziegel', (.30, .09, .055), .8, .5, .5, .25, bump=.4), 'blech': m_matt('dachgrau', (.10, .10, .105), .6, .55, .5, .2)}[roof]
    mats = [m_matt('wand%r' % (wall,), wall, .85, .12, 1.0, .12), roofm, lib.m_whitepaint(), m_matt('kamin', (.25, .12, .09), .9, .3, 2, .2),
            lib.m_plain('scheibe', (.02, .025, .03), 0.0, .08), lib.m_plain('licht', (.03, .03, .03), 0.0, .1, 0.0, (1.0, .6, .28), 2.0)]
    HAUS[key] = g.obj('haus', mats, link=False)
    return HAUS[key]


def haus(L, W, H, pitch, wall, roof, seed=0, loc=(0, 0, 0), rot=0.0, name='haus'):
    o = inst(haus_netz(L, W, H, pitch, wall, roof, seed), loc, rot, name=name)
    r = max(L, W) / 2 + 3
    BLOCKS.append((loc[0] - r, loc[0] + r, loc[1] - r, loc[1] + r))
    return o


ROT, GELB, WEISS = (.30, .055, .04), (.55, .43, .21), (.60, .59, .54)


def hof(x, y, rnd, kind=0):
    """Gehöft: Wohnhaus, Scheune, Schuppen um einen Hof."""
    a = rnd.uniform(0, math.pi)
    c, s = math.cos(a), math.sin(a)
    P = lambda u, v: (x + u * c - v * s, y + u * s + v * c, hill(x, y))
    haus(12 + 2 * (kind % 2), 7.6, 3.3, 40, (ROT, GELB, WEISS, ROT)[kind % 4], 'ziegel', kind, P(0, 0), a)
    haus(24, 10.5, 5.0, 32, ROT, 'blech' if kind % 3 else 'ziegel', 10 + kind, P(6, 26), a + math.pi / 2 + rnd.uniform(-.1, .1), 'scheune')
    if kind % 2:
        haus(8, 5, 2.5, 30, ROT, 'blech', 20 + kind, P(-18, 14), a + rnd.uniform(-.2, .2), 'schuppen')


def kirche(x, y, rot):
    """Weiß verputzte Dorfkirche mit Turm und spitzem Helm, weit hinten als Maßstab."""
    g = Geo()
    g.box(-12, 10, -5.5, 5.5, 0, 7.5, 0)
    satteldach(g, -12, 10, -5.5, 5.5, 7.5, 5.5, 1, 0, .4)
    g.box(10, 16, -3, 3, 0, 20, 0)
    for a, b in (((10, -3), (16, -3)), ((16, -3), (16, 3)), ((16, 3), (10, 3)), ((10, 3), (10, -3))):
        g.poly(((a[0], a[1], 20), (b[0], b[1], 20), (13, 0, 33)), 1)
    o = g.obj('kirche', [m_matt('kirchputz', (.78, .77, .72), .85, .1, .8, .1), m_matt('kirchdach', (.07, .08, .08), .6, .7, .6, .2)], loc=(x, y, hill(x, y)))
    o.rotation_euler = (0, 0, rot)
    BLOCKS.append((x - 22, x + 22, y - 22, y + 22))


# ---------------------------------------------------------------- Bäume
def laubbaum(seed, H=18.0, trunk=.34, spread=.62, levels=7, lift=.10, droop=0.0, first=.3):
    """Kahler Laubbaum: Stamm und Äste verzweigen sich rekursiv; das feine Astwerk trägt Raureif."""
    r = random.Random(seed)
    g = Geo()

    def grow(p, d, rad, ln, lev):
        n = 3 if lev < 2 else 2
        q, ra = p, rad
        for i in range(n):
            e1, e2 = _perp(d)
            j1, j2 = r.gauss(0, .13), r.gauss(0, .13)
            up = lift if lev < 5 else -droop
            d = _norm((d[0] + e1[0] * j1 + e2[0] * j2, d[1] + e1[1] * j1 + e2[1] * j2, d[2] + e1[2] * j1 + e2[2] * j2 + up))
            q2 = _add(q, _mul(d, ln / n))
            rb = ra * (.9 if lev == 0 else .85)
            g.frustum(q, q2, max(ra, .012), max(rb, .01), 7 if lev < 2 else (4 if lev < 4 else 3), 0 if ra > .05 else 1)
            if lev >= 3:                                  # kurze Seitenzweige füllen die Krone
                for _ in range(3 if lev >= 4 else 2):
                    sd = _tilt(d, e1, e2, r.uniform(0, 6.283), r.uniform(.5, 1.1))
                    sl = ln * r.uniform(.35, .7)
                    s2 = _add(q2, _mul(sd, sl))
                    g.frustum(q2, s2, max(rb * .5, .016), max(rb * .25, .011), 3, 1)
                    e3, e4 = _perp(sd)
                    for _ in range(3):
                        s3 = _add(s2, _mul(_tilt(sd, e3, e4, r.uniform(0, 6.283), r.uniform(.3, .9)), sl * r.uniform(.45, .8)))
                        g.frustum(s2, s3, max(rb * .25, .011), .008, 3, 1)
                        g.frustum(_lerp(s2, s3, .5), _add(s3, (r.gauss(0, sl * .2), r.gauss(0, sl * .2), r.gauss(0, sl * .15))), .009, .007, 3, 1)
            q, ra = q2, rb
        if lev >= levels or ra < .012:
            return
        k = r.choice((3, 3, 4)) if lev == 0 else r.choice((2, 2, 3))
        a0 = r.uniform(0, 6.283)
        e1, e2 = _perp(d)
        for j in range(k):
            cd = _tilt(d, e1, e2, a0 + 6.283 * j / k + r.uniform(-.5, .5), spread * r.uniform(.55, 1.15) * (.8 if lev == 0 else 1.0))
            grow(q, cd, ra * (1.0 / k) ** .42 * r.uniform(.9, 1.1), ln * r.uniform(.68, .86), lev + 1)

    grow((0, 0, -.3), (0, 0, 1), trunk, H * first, 0)
    return g.obj('laubbaum', [m_matt('rinde', (.085, .07, .06), .9, .35, 2.5, .3, bump=.5), m_zweig()], smooth=True, link=False)


def fichte_netz(r, H=20.0, R=3.3, tiers=13, pts=11, fein=False):
    """Fichte aus Astquirlen. fein: jeder Ast ein eigener hängender Zweigfächer mit Mittelrippe (für nahe Bäume),
    sonst je Quirl ein gezackter Stern (für die Waldstücke in der Ferne)."""
    g = Geo()
    g.frustum((0, 0, -.3), (0, 0, H * .92), .24 * H / 20, .03, 5, 1)
    base = H * .1
    for k in range(tiers):
        t = k / (tiers - 1)
        z = base + (H - base) * t ** .95 * .93
        rr = R * (1 - t) ** .85 + .12
        a0 = r.uniform(0, 6.283)
        if fein:
            for j in range(pts):
                a = a0 + 6.283 * (j + r.uniform(-.35, .35)) / pts
                L = rr * r.uniform(.7, 1.15)
                w = L * r.uniform(.2, .3) + .12
                ca, sa = math.cos(a), math.sin(a)
                zr = z + r.uniform(-.3, .3)
                dz = L * r.uniform(.22, .42) * (1 - .6 * t)       # unten hängen die Äste stärker
                root, mid, tip = (.05 * ca, .05 * sa, zr + .25), (.55 * L * ca, .55 * L * sa, zr - .5 * dz + .1), (L * ca, L * sa, zr - dz + .12 * L)
                lf = (.6 * L * ca - w * sa, .6 * L * sa + w * ca, zr - .62 * dz - .14 * w)
                rt = (.6 * L * ca + w * sa, .6 * L * sa - w * ca, zr - .62 * dz - .14 * w)
                g.poly((root, lf, mid), 0)
                g.poly((root, mid, rt), 0)
                g.poly((mid, lf, tip), 0)
                g.poly((mid, tip, rt), 0)
            continue
        apex = (0, 0, z + (H - base) / tiers * 2.4)
        rim = []
        for j in range(pts):
            a = a0 + 6.283 * (j + r.uniform(-.25, .25)) / pts
            rad = rr * (1.0 if j % 2 == 0 else .58) * r.uniform(.82, 1.12)
            rim.append((rad * math.cos(a), rad * math.sin(a), z - .16 * rad + r.uniform(-.15, .15)))
        for j in range(pts):
            g.poly((apex, rim[j], rim[(j + 1) % pts]), 0)
    return g


def fichte(seed, **k):
    return fichte_netz(random.Random(seed), fein=True, **k).obj('fichte', [m_nadel(), m_matt('rinde', (.085, .07, .06), .9, .35, 2.5, .3, bump=.5)], link=False)


def kiefer(seed, H=17.0):
    """Kiefer: hoher, oben rötlicher Stamm, lichte Krone aus knorrigen Ästen mit Nadelbüscheln an den Zweigenden."""
    r = random.Random(seed)
    g = Geo()

    def tuft(c, dr, L):
        e1, e2 = _perp(dr)
        for _ in range(12):
            t = _tilt(dr, e1, e2, r.uniform(0, 6.283), r.uniform(.2, 1.3))
            tip = _add(c, _mul(t, L * r.uniform(.7, 1.1)))
            q = _mul(_norm(_cross(t, (r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))), L * .12)
            g.poly((_add(c, q), tip, _sub(c, q)), 0)

    def ast(a, dr, ln, rad, lev):
        b = _add(a, _mul(dr, ln))
        g.frustum(a, b, rad, rad * .6, 4, 1)
        if lev == 0:
            tuft(b, dr, .7)
            tuft(_lerp(a, b, .5), dr, .6)
            return
        e1, e2 = _perp(dr)
        for _ in range(3):
            nd = _tilt(dr, e1, e2, r.uniform(0, 6.283), r.uniform(.35, .9))
            ast(_lerp(a, b, r.uniform(.55, 1.0)), _norm((nd[0], nd[1], nd[2] + .25)), ln * r.uniform(.5, .75), rad * .55, lev - 1)

    p, d = (0, 0, -.3), (0, 0, 1)
    for i in range(5):
        d = _norm((d[0] + r.gauss(0, .05), d[1] + r.gauss(0, .05), 1))
        q = _add(p, _mul(d, H * .19))
        g.frustum(p, q, .27 - .04 * i, .27 - .04 * (i + 1), 7, 1)
        if i >= 2:                                         # Äste ab halber Höhe, oben dichter
            for b in range(3 + i):
                a = r.uniform(0, 6.283)
                ast(_lerp(p, q, r.random()), _norm((math.cos(a), math.sin(a), r.uniform(.15, .7))), r.uniform(1.7, 3.1) * (1.25 - .15 * i), .065, 2)
        p = q
    ast(p, _norm((r.gauss(0, .2), r.gauss(0, .2), 1)), 1.6, .05, 2)
    return g.obj('kiefer', [m_nadel((.03, .058, .032), .3), m_matt('kiefernrinde', (.17, .09, .055), .9, .25, 2.0, .3, bump=.5)], link=False)


def waldstueck(seed, n=26, size=46.0):
    """Ein Stück Fichtenwald als ein Netz, für die Wälder in der Ferne."""
    r = random.Random(seed)
    g = Geo()
    for _ in range(n):
        h = r.uniform(14, 25)
        g.add(fichte_netz(r, h, h * .16, 6, 7), (r.uniform(-size / 2, size / 2), r.uniform(-size / 2, size / 2), 0))
    return g.obj('waldstueck', [m_nadel(), m_matt('rinde', (.085, .07, .06), .9, .35, 2.5, .3, bump=.5)], link=False)


def bewuchs(allee):
    """Pflanzt Alleen, Hofbäume, Feldgehölze und Wälder. Nahe Wälder bestehen aus einzelnen Bäumen,
    ferne aus Waldstücken; alles sind Instanzen weniger Netze."""
    rnd = random.Random(1924)
    laub = [laubbaum(1, 19, .36, .62, 7), laubbaum(2, 22, .40, .50, 7, .14, 0, .32), laubbaum(3, 16, .26, .45, 7, .16, .12, .34),
            laubbaum(4, 9, .2, .75, 6, .06, 0, .22), laubbaum(5, 20, .42, .7, 7, .08)]
    fi = [fichte(11, H=20, R=3.3, tiers=22, pts=10), fichte(12, H=24, R=3.6, tiers=26, pts=11), fichte(13, H=16, R=2.9, tiers=18, pts=9)]
    ki = [kiefer(21), kiefer(22, 20)]
    wald = [waldstueck(31), waldstueck(32), waldstueck(33)]
    cx, cy = CAM['loc'][0], CAM['loc'][1]

    def put(src, x, y, s=1.0):
        s *= rnd.uniform(.8, 1.2)
        if not angeschnitten(x, y, 24 * s):
            inst(src, (x, y, hill(x, y)), rnd.uniform(0, 6.283), s)

    # Allee an der Zufahrt
    for i in range(2, len(allee) - 1):
        a, b = allee[i], allee[i + 1]
        if a[0] > 760:
            break
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        nx, ny = -(b[1] - a[1]) / l, (b[0] - a[0]) / l
        for q in range(max(1, round(l / 21))):
            for s in (-1, 1):
                x, y = a[0] + (b[0] - a[0]) * q / max(1, round(l / 21)) + s * nx * 6.5, a[1] + (b[1] - a[1]) * q / max(1, round(l / 21)) + s * ny * 6.5
                if free_block(x, y) and rnd.random() < .9:
                    put(laub[1], x, y, .85)
    # Park am Sendergebäude: Linden und Kiefern wie auf den Fotos, das Gebäude bleibt von der Kamera aus frei
    hx, hy = HOUSE
    for x, y, k in ((hx + 70, hy + 6, 1), (hx + 86, hy - 12, 0), (hx - 68, hy + 4, 4), (hx - 84, hy + 26, 1), (hx + 30, hy + 46, 0), (hx - 30, hy + 50, 4),
                    (hx + 104, hy + 18, 2), (hx - 100, hy - 14, 0)):
        put(laub[k], x, y)
    for x, y in ((hx + 96, hy - 2), (hx + 112, hy + 2), (hx - 76, hy - 10), (hx - 92, hy + 8), (hx - 110, hy + 30), (hx + 60, hy + 52)):
        put(ki[rnd.randint(0, 1)], x, y)
    # einzelne Feldbäume und Hecken
    n = 0
    while n < 420:
        d = math.sqrt(rnd.uniform(250 ** 2, 4200 ** 2))
        b = math.radians(CAM['bearing'] + rnd.uniform(-40, 52))
        x, y = cx + d * math.cos(b), cy + d * math.sin(b)
        if not (in_view(x, y) and free(x, y, 6) and hill(x, y) < 3):
            continue
        k = rnd.choice((0, 0, 2, 3, 3, 4))
        put(laub[k], x, y)
        for _ in range(rnd.randint(0, 5)):                 # kleine Gruppe drumherum
            x2, y2 = x + rnd.gauss(0, 14), y + rnd.gauss(0, 14)
            if free(x2, y2, 4):
                put(laub[rnd.choice((2, 3, 3))], x2, y2, .8)
        n += 1
    # Gehöfte
    farms = [(820, -265), (190, -440), (1640, -390), (1080, -720), (2350, -330), (560, 330), (1420, 420), (2900, -620), (2050, -1050), (3600, -300), (1300, -1250), (4300, -1500)]
    for i, (x, y) in enumerate(farms):
        hof(x, y, rnd, i)
        for _ in range(rnd.randint(6, 12)):
            x2, y2 = x + rnd.gauss(0, 28), y + rnd.gauss(0, 28)
            if free(x2, y2, 3):
                put(laub[rnd.choice((0, 1, 2, 3, 4))], x2, y2, .9)
    # Siedlung der Funker an der Zufahrt
    for i, (x, y, rot) in enumerate(SIEDLUNG):
        haus(11, 7.8, 3.4, 42, (GELB, WEISS, GELB, ROT)[i], 'ziegel', 40 + i, (x, y, 0), rot)
        put(laub[3], x + rnd.uniform(-9, 9), y + 13, .8)
    kirche(2500, -1450, .5)
    # Wälder: Ellipsen (Mitte, Halbachsen, Drehung)
    patches = [(430, -335, 215, 95, .15), (1260, -300, 270, 105, -.1), (930, 300, 250, 85, .12), (2300, -540, 430, 190, .1), (1750, -850, 380, 160, -.2),
               (640, -940, 320, 150, .3), (3050, -160, 520, 220, 0), (3400, -1250, 620, 260, .2), (1300, -1650, 520, 220, -.3), (2600, 430, 420, 150, .1)]
    for _ in range(70):
        d = math.sqrt(rnd.uniform(2000 ** 2, 7500 ** 2))
        b = math.radians(CAM['bearing'] + rnd.uniform(-34, 36))
        patches.append((cx + d * math.cos(b), cy + d * math.sin(b), rnd.uniform(140, 520), rnd.uniform(70, 230), rnd.uniform(-.6, .6)))
    for px, py, rx, ry, rot in patches:
        near = math.hypot(px - cx, py - cy) < 1750
        step = 7.5 if near else 40.0
        c, s = math.cos(rot), math.sin(rot)
        seedn = mnoise.noise(Vector((px * .01, py * .01, 0)))
        u = -rx
        while u < rx:
            v = -ry
            while v < ry:
                uu, vv = u + rnd.uniform(-.5, .5) * step, v + rnd.uniform(-.5, .5) * step
                edge = (uu / rx) ** 2 + (vv / ry) ** 2 + .35 * mnoise.noise(Vector((uu * .012 + seedn * 9, vv * .012, px * .001)))
                x, y = px + uu * c - vv * s, py + uu * s + vv * c
                if edge < 1 and free(x, y, 8 if near else 20) and in_view(x, y) and hill(x, y) < 6:
                    if not near:
                        inst(wald[rnd.randint(0, 2)], (x, y, 0), rnd.uniform(0, 6.283), rnd.uniform(.85, 1.2))
                    elif edge > .78 and rnd.random() < .45:
                        put(laub[rnd.choice((2, 3, 0))], x, y, .9)
                    else:
                        put(fi[rnd.randint(0, 2)] if rnd.random() < .86 else ki[rnd.randint(0, 1)], x, y)
                v += step
            u += step
    # bewaldete Rücken in der Ferne
    n = 0
    for _ in range(26000):
        d = math.sqrt(rnd.uniform(2800 ** 2, 16500 ** 2))
        b = math.radians(CAM['bearing'] + rnd.uniform(-33, 35))
        x, y = cx + d * math.cos(b), cy + d * math.sin(b)
        h = hill(x, y)
        if h > 6 + 4 * mnoise.noise(Vector((x * .002, y * .002, 1.3))):
            inst(wald[rnd.randint(0, 2)], (x, y, h - .5), rnd.uniform(0, 6.283), rnd.uniform(1.0, 1.5) * (1 + d / 16000))
            n += 1
    return n


# ---------------------------------------------------------------- Kamera und Zusammenbau
def kamera():
    c = bpy.data.cameras.new('kamera')
    o = bpy.data.objects.new('kamera', c)
    lib.S.collection.objects.link(o)
    c.lens, c.sensor_width, c.clip_start, c.clip_end = CAM['lens'], 36.0, 2.0, 90000.0
    o.location = CAM['loc']
    b, p = math.radians(CAM['bearing']), math.radians(CAM['pitch'])
    d = Vector((math.cos(b) * math.cos(p), math.sin(b) * math.cos(p), math.sin(p)))
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    lib.S.camera = o
    return o, tuple(d)


def build(samples=128):
    """Baut die Szene, setzt Kamera und Rendereinstellungen (lib.RX x lib.RY) und gibt INFO zurück."""
    S = lib.reset(samples)
    random.seed(1924)
    WORLD.clear()
    HAUS.clear()
    del ROADS[:], BLOCKS[:]
    cy = S.cycles
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.transparent_max_bounces = 6, 3, 4, 2, 4
    S.render.resolution_x, S.render.resolution_y = lib.RX, lib.RY
    himmel()
    gelaende()
    allee = wege()
    station()
    antenne()
    umfeld()
    bewuchs(allee)
    cam, d = kamera()
    nebel()
    S.view_settings.view_transform = 'AgX'
    S.view_settings.look = 'AgX - Medium High Contrast'
    S.view_settings.exposure = -1.0
    bpy.context.view_layer.update()
    b, e = math.radians(SUN_B), math.radians(SUN_E)
    WORLD.update(sun=(round(math.cos(b) * math.cos(e), 4), round(math.sin(b) * math.cos(e), 4), round(math.sin(e), 4)),
                 camera=dict(loc=CAM['loc'], dir=tuple(round(c, 4) for c in d), lens=CAM['lens']))
    hx, hy = HOUSE
    box = lambda lo, hi: dict(kind='area', box=(lo, hi))
    return dict(
        tower=box((-BASE / 2, -ARM / 2, 0.0), (BASE / 2, ARM / 2, TH)),
        wires=box((TX[0], WY[0], ZW - SAG), (TX[1], WY[-1], ZW)),
        down=box((COILX[0], -12.0, ZSP), (TX[0] - 14.0, 12.0, ZW - 11.0)),     # Schrägseile von Turm 1 zur Spule, ohne den Turmkopf
        coil=box((COILX[0] - 2.5, -2.5, 0.0), (COILX[0] + 2.5, 2.5, 5.3)),
        house=box((hx - 39, hy - 10, 0.0), (hx + 39, hy + 10, 11.7)),
        ground=box((60.0, -70.0, 0.0), (330.0, 70.0, .1)))


if __name__ == '__main__':
    a = sys.argv[1:]
    samples = int(a[0]) if a else 32
    pct = float(a[1]) if len(a) > 1 else 25
    t0 = time.time()
    info = build(samples)
    S = lib.S
    S.render.resolution_x, S.render.resolution_y = round(lib.RX * pct / 100), round(lib.RY * pct / 100)
    S.render.resolution_percentage = 100
    S.render.image_settings.color_depth = '8'
    if len(a) > 2 and a[2] != '-':
        x0, y0, x1, y1 = (float(v) for v in a[2].split(','))
        S.render.use_border = S.render.use_crop_to_border = True
        S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = x0, x1, 1 - y1, 1 - y0
    if os.environ.get('ANT_EXPOSURE'):
        S.view_settings.exposure = float(os.environ['ANT_EXPOSURE'])
    if os.environ.get('ANT_CPU'):                         # ausweichen, wenn ein anderes Bild den Grafikspeicher belegt
        S.cycles.device = 'CPU'
    os.makedirs(SCRATCH, exist_ok=True)
    S.render.filepath = SCRATCH + (a[3] if len(a) > 3 else 'test') + '.png'
    px = dict(tops=[lib.proj(*t['top']) for t in WORLD['towers']], bases=[lib.proj(*t['base']) for t in WORLD['towers']],
              coils=[lib.proj(*c) for c in WORLD['coils']], house=lib.proj(*WORLD['house']),
              areas={k: lib.proj_box(lib.corners(*v['box'])) for k, v in info.items()})
    json.dump(dict(WORLD, px=px, size=(lib.RX, lib.RY)), open(SCRATCH + 'world.json', 'w'), indent=1)
    tb = time.time() - t0
    print('BUILD %.1f s, %d Objekte' % (tb, len(S.objects)), flush=True)
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    print('Bild %s  %d x %d, %d Samples: %.0f s' % (S.render.filepath, S.render.resolution_x, S.render.resolution_y, samples, time.time() - t1), flush=True)
