# SPDX-License-Identifier: GPL-3.0-or-later
"""Maschinensaal von SAQ Grimeton: Maschinensatz von der Bedienseite, schräg vom Motorende gesehen.

Von links nach rechts: Alexanderson-Alternator, Messingkupplung, Getriebe, Messingkupplung,
Asynchronmotor mit offenem Schleifringende. Im Vordergrund rechts eine Stütze mit der Instrumententafel
(vier Anlasser, zwei Manometer, Alarmglocke), links hinten die Flüssigkeitswiderstände.

Die Welle liegt längs x, die Bedienseite bei -y, z zeigt nach oben. Einheit ist der Meter.
Alle Materialien sind prozedural; es gibt keine fremden Texturen, Modelle oder Bildzeichen.

    python build/hall.py <samples> <prozent>      Probebild nach out/probe_halle/test.png
                                                  (prozent bezieht sich auf lib.RX x lib.RY)

Schnittstelle für render.py: VIEW, DEF, build() -> INFO. Zustandsabhängige Teile stehen in
`with tag(id, k):`-Blöcken; ausgeblendet wird hier nichts. Was den Fotos folgt und was angenommen ist,
steht bei den jeweiligen Funktionen.
"""
import os
import sys
import math
import random
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bmesh
from mathutils import Vector, Matrix
import lib
from lib import (mesh, lathe, box, tube, ring, disc_xz, text3d, N, cached, tag, bbox,
                 m_castblack, m_enamel, m_brass, m_copper, m_steel, m_bakelite, m_plain,
                 m_glass, m_plaster, m_whitepaint, m_panel, emitter, area, spot)

VIEW = 'halle'
DEF = {'sw_wat': 0, 'sw_circ': 0, 'sw_oil': 0, 'sw_air': 0, 'rot1': 0, 'rot2': 0}
SCRATCH = lib.OUT + 'probe_halle/'

# ---------------------------------------------------------------- Maße des Maschinensatzes
BX0, BX1, BY0, BY1, BZ = -3.75, 3.70, -1.52, 1.16, .62    # Grundrahmen
DECK = BZ - .035                                           # Boden der Wanne
H = 1.72                                                   # Höhe der Motorwelle
XM0, LM, RM = 1.55, 1.05, .98                              # Motorgehäuse: Anfang, Länge, Radius
XA, YA, ZA, RA = -2.05, -.18, 1.52, 1.06                   # Alternator: Mitte, Wellenachse, Radius
XG0, XG1 = -.46, .50                                       # Getriebe
PLAT = .95                                                 # Oberkante des Öltanks unter dem Getriebe
HT = 7.2                                                   # Saalhöhe
BUSY, BUSZ = 3.05, (3.5, 3.66, 3.82)                       # Kupferschienen an der Trennwand

# Kamera: Augenhöhe, leicht schräg von der Motorseite
CAM = dict(loc=(5.5, -11.0, 1.6), yaw=24.0, lens=35.0, shift_y=.021)
# Stütze im Vordergrund: Mitte und Vorderfläche der Instrumententafel
COLX, COLY = 5.386, -7.44
# Sonne: flach durch die Fenster hinter der Kamera, Richtung im Grundriss und Höhe in Grad
SUN_AZ, SUN_EL = 27.0, 17.5

GROUPS = {}
INFO = {}
# Englische Fassung der schwedischen Beschriftungen. Die Halle hat erhabene Schrift statt Schildtexturen:
# english() schreibt die Textobjekte um, render.py rendert je Schild einen Ausschnitt, der Browser legt ihn über das Original.
HALL_EN = {'KYLVATTENPUMP': 'COOLING WATER PUMP', 'CIRKULATIONSPUMPAR': 'CIRCULATION PUMPS', 'HJÄLPOLJEPUMP': 'AUXILIARY OIL PUMP', 'FLÄKT': 'BLOWER',
           'OLJETRYCK': 'OIL PRESSURE', 'KYLVATTEN': 'COOLING WATER', 'KOMP.': 'COMP.', 'TILL': 'ON', 'FRÅN': 'OFF',
           'LIVSFARLIG': 'DANGER', 'LEDNING': 'LIVE WIRE', 'VIDRÖR EJ': 'DO NOT TOUCH'}
EN = []                                         # (Textobjekt, englischer Text, größte Breite oder None, vier Ecken der Fläche dahinter)


def sv(o, x0, x1, y, z0, z1, maxw=None):
    """Merkt eine schwedische Beschriftung für die englische Fassung vor. Die Fläche dahinter wird im Bezug der Schrift
    abgelegt: so stimmt sie auch, wenn die Baugruppe danach gedreht wird (Stütze mit der Instrumententafel)."""
    if o.data.body in HALL_EN:
        L = Matrix.LocRotScale(o.location, o.rotation_euler, None).inverted()
        EN.append((o, HALL_EN[o.data.body], maxw, [L @ Vector(p) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]))
    return o


def english():
    """Stellt die Beschriftungen auf Englisch um und gibt je Schild die Ecken (Weltkoordinaten) zurück."""
    quads = []
    for o, txt, maxw, quad in EN:
        o.data.body = txt
        o.scale = (1, 1, 1)
        if maxw:
            fit_text(o, maxw)
        bpy.context.view_layer.update()
        loc, rot, _ = o.matrix_world.decompose()
        M = Matrix.LocRotScale(loc, rot, None)
        q = tuple(tuple(round(c, 4) for c in M @ p) for p in quad)
        if q not in quads:
            quads.append(q)
    return quads


class grp:
    """Sammelt die im Block erzeugten Objekte unter einem Namen (für die Rahmen in INFO)."""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        self.b = set(lib.S.objects)
        return self

    def __exit__(self, *a):
        GROUPS.setdefault(self.name, []).extend(o for o in lib.S.objects if o not in self.b)


# ---------------------------------------------------------------- Geometriehelfer
def lx(prof, m, x, y, z, seg=64, ang=35, name='lx'):
    """Drehkörper um eine Achse längs x. prof: [(Radius, Versatz in x)]."""
    return lathe(prof, m, (x, y, z), axis='x', seg=seg, ang=ang, name=name)


def lz(prof, m, x, y, z, seg=40, ang=35, name='lz'):
    """Drehkörper um eine senkrechte Achse. prof: [(Radius, Höhe)]."""
    return lathe(prof, m, (x, y, z), axis='z', seg=seg, ang=ang, name=name)


def ly(prof, m, x, y, z, seg=40, ang=35, name='ly'):
    """Drehkörper um eine Achse längs y, die Höhe zeigt zur Kamera (-y)."""
    return lathe(prof, m, (x, y, z), axis='y', seg=seg, ang=ang, name=name)


def lx_part(prof, a0, a1, m, x, y, z, seg=24, thick=None, name='lxp'):
    """Ausschnitt eines Drehkörpers um x zwischen den Winkeln a0 und a1 (0 = +y, 90 = oben)."""
    v, f, k = [], [], len(prof)
    for i in range(seg + 1):
        a = math.radians(a0 + (a1 - a0) * i / seg)
        for r, h in prof:
            v.append((h, r * math.cos(a), r * math.sin(a)))
    for i in range(seg):
        for j in range(k - 1):
            p, q = i * k + j, (i + 1) * k + j
            f.append((p, q, q + 1, p + 1))
    o = mesh(name, v, f, m, (x, y, z))
    if thick:
        s = o.modifiers.new('s', 'SOLIDIFY')
        s.thickness = thick
    return o


def lx_tomb(prof, m, x, y, z, D, seg=96, name='tomb'):
    """Drehkörper um x, dessen untere Hälfte senkrecht bis zur Tiefe D ausläuft (Trommelgehäuse mit angegossenen
    Füßen). prof: [(Radius, Versatz in x, eckig)]; eckig = False lässt den Ring rund."""
    v, f, k = [], [], len(prof)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        c, s = math.cos(a), math.sin(a)
        for r, h, sq in prof:
            t = min(r / max(abs(c), 1e-6), D / max(-s, 1e-6)) if sq and s < 0 else r
            v.append((h, t * c, t * s))
    for i in range(seg):
        for j in range(k - 1):
            a, b = i * k + j, ((i + 1) % seg) * k + j
            f.append((a, b, b + 1, a + 1))
    o = mesh(name, v, f, m, (x, y, z))
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return o


def loft(x0, x1, y0, y1, rad, prof, m, name='loft', cap=True, n=8):
    """Körper mit abgerundetem Rechteck als Grundriss. prof: [(Einzug, Höhe)] von unten nach oben."""
    v, f, k = [], [], 0
    for ins, z in prof:
        r = max(rad - ins, .004)
        pts = []
        for cx, cy, a0 in ((x1 - ins - r, y1 - ins - r, 0), (x0 + ins + r, y1 - ins - r, 90),
                           (x0 + ins + r, y0 + ins + r, 180), (x1 - ins - r, y0 + ins + r, 270)):
            for i in range(n + 1):
                a = math.radians(a0 + 90 * i / n)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
        k = len(pts)
        v += pts
    for j in range(len(prof) - 1):
        for i in range(k):
            a, b = j * k + i, j * k + (i + 1) % k
            f.append((a, b, b + k, a + k))
    if cap:
        f.append(tuple(range((len(prof) - 1) * k, len(prof) * k)))
    return mesh(name, v, f, m)


def hexbolts(items, r, h, m, name='bolts'):
    """Viele Sechskantköpfe als ein Netz. items: [(Ort, Richtung)]."""
    v, f = [], []
    for i_, (p, nrm) in enumerate(items):
        n = Vector(nrm).normalized()
        p = Vector(p)
        a = n.orthogonal().normalized()
        b = n.cross(a)
        b0 = len(v)
        off = (i_ * 2.399) % 1.047
        for rr, hh in ((r, 0), (r, h * .8), (r * .8, h)):
            for i in range(6):
                t = off + i * math.pi / 3
                v.append(tuple(p + (a * math.cos(t) + b * math.sin(t)) * rr + n * hh))
        for k in range(2):
            for i in range(6):
                f.append((b0 + k * 6 + i, b0 + k * 6 + (i + 1) % 6, b0 + (k + 1) * 6 + (i + 1) % 6, b0 + (k + 1) * 6 + i))
        f.append(tuple(b0 + 12 + i for i in range(6)))
    return mesh(name, v, f, m, smooth=False)


def boltring(x, y, z, r, n, rb, hb, m, d=1, a0=0.0, name='boltring'):
    """Schraubenkranz um eine Achse längs x; d = +1 zeigt nach +x."""
    return hexbolts([((x, y + r * math.cos(a0 + 2 * math.pi * i / n), z + r * math.sin(a0 + 2 * math.pi * i / n)), (d, 0, 0))
                     for i in range(n)], rb, hb, m, name)


def boxes(items, m, name='boxes'):
    """Viele kleine Quader als ein Netz. items: [(Mitte, (hx, hy, hz), Drehmatrix oder None)]."""
    v, f = [], []
    for c, h, M in items:
        b0 = len(v)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    p = Vector((sx * h[0], sy * h[1], sz * h[2]))
                    v.append(tuple(Vector(c) + (M @ p if M is not None else p)))
        f += [tuple(b0 + i for i in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    return mesh(name, v, f, m, smooth=False)


def tubes(paths, r, m, name='tubes', res=3, nurbs=True, cyc=False):
    """Mehrere Rohre oder Kabel als ein Kurvenobjekt."""
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions = '3D'
    c.bevel_depth = r
    c.bevel_resolution = res
    c.use_fill_caps = True
    for pts in paths:
        s = c.splines.new('NURBS' if nurbs and len(pts) > 3 and not cyc else 'POLY')
        s.points.add(len(pts) - 1)
        for q, p in zip(s.points, pts):
            q.co = (*p, 1)
        s.use_cyclic_u = cyc
        if s.type == 'NURBS':
            s.use_endpoint_u = True
            s.order_u = 3
            s.resolution_u = 5
        s.use_smooth = True
    if m:
        c.materials.append(m)
    return lib.link(bpy.data.objects.new(name, c))


def fillet(pts, rad, n=5):
    """Rundet die Knicke eines Linienzugs im Raum (Rohrbögen)."""
    P = [Vector(p) for p in pts]
    out = [P[0]]
    for a, p, b in zip(P, P[1:], P[2:]):
        u, v = a - p, b - p
        t = min(rad, u.length * .45, v.length * .45)
        s, e = p + u.normalized() * t, p + v.normalized() * t
        for k in range(n + 1):
            q = k / n
            out.append((1 - q) ** 2 * s + 2 * q * (1 - q) * p + q * q * e)
    out.append(P[-1])
    return [tuple(q) for q in out]


def pipe(pts, r, m, rad=.06, name='pipe', res=4):
    """Rohr mit runden Bögen."""
    return tube(fillet(pts, rad) if len(pts) > 2 else pts, r, m, res=res, name=name, smooth=False)


def unions(pts, r, m=None, name='union'):
    """Überwurfmuttern aus Messing an Rohrverbindungen: [(Ort, Achse 'x'|'y'|'z')]."""
    m = m or m_brass(.25)
    for p, ax in pts:
        prof = [(r * .9, -r * 1.1), (r * 1.75, -r * 1.0), (r * 1.75, r * 1.0), (r * .9, r * 1.1)]
        lathe(prof, m, p, axis=ax, seg=6, ang=20, name=name)


def xform(objs, M):
    """Verschiebt und dreht frisch erzeugte Objekte gemeinsam."""
    for o in objs:
        o.matrix_world = M @ o.matrix_basis


def placed(M, fn, *a, **k):
    objs = lib.track(fn, *a, **k)
    xform(objs, M)
    return objs


def fit_text(o, maxw):
    """Staucht eine Schrift waagrecht, bis sie in die Breite maxw passt. Gemessen wird in der Schriftebene, nicht in
    Weltkoordinaten: sonst stimmt die Breite nicht mehr, sobald die Baugruppe gedreht ist."""
    bpy.context.view_layer.update()
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    xs = [v.co.x for v in e.to_mesh().vertices]
    e.to_mesh_clear()
    w = (max(xs) - min(xs)) * o.scale[0] if xs else 0
    if w > maxw:
        o.scale = (o.scale[0] * maxw / w, 1, 1)
    return o


def chain(p0, p1, m, link=.052, r=.0075, name='chain'):
    """Gliederkette: geschlossene Glieder, abwechselnd um 90 Grad gedreht, als ein Kurvenobjekt."""
    P0, P1 = Vector(p0), Vector(p1)
    d = P1 - P0
    u = d.normalized()
    a = u.orthogonal().normalized()
    b = u.cross(a)
    step = link * .74
    paths = []
    for i in range(int(d.length / step)):
        c = P0 + u * (i + .5) * step
        w = a if i % 2 == 0 else b
        paths.append([tuple(c + u * (link * .5 * math.cos(t)) + w * (link * .3 * math.sin(t)))
                      for t in [2 * math.pi * j / 8 for j in range(8)]])
    return tubes(paths, r, m, name, res=2, nurbs=False, cyc=True)


def handwheel(x, y, z, R, m, axis='z', name='wheel'):
    """Handrad eines Ventils mit vier Speichen, blank gegriffen."""
    ring(x, y, z, R, R * .13, m, 32, axis, name)
    sp = []
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        c, s = R * math.cos(a), R * math.sin(a)
        sp.append([(x, y, z), {'z': (x + c, y + s, z), 'y': (x + c, y, z + s), 'x': (x, y + c, z + s)}[axis]])
    tubes(sp, R * .09, m, name + '_sp', nurbs=False)


def valve(x, y, z, r, wheel_axis='y', m=None):
    """Messingventil in einer senkrechten Leitung mit blankem Handrad."""
    m = m or m_brass(.25)
    lz([(r * 1.5, -r * 1.2), (r * 1.5, -r * .9), (r * 1.15, -r * .8), (r * 1.9, -r * .2), (r * 1.9, r * .2), (r * 1.15, r * .8),
        (r * 1.5, r * .9), (r * 1.5, r * 1.2)], m, x, y, z, 20, name='valve')
    if wheel_axis == 'y':
        ly([(r * .9, 0), (r * .9, r * 2.6), (r * .5, r * 2.8), (r * .5, r * 4.4)], m, x, y, z, 16, name='valve_stem')
        handwheel(x, y - r * 4.2, z, r * 2.4, m_steel(.35), 'y')
    else:
        lz([(r * .9, 0), (r * .9, r * 2.6), (r * .5, r * 2.8), (r * .5, r * 4.4)], m, x, y, z, 16, name='valve_stem')
        handwheel(x, y, z + r * 4.2, r * 2.4, m_steel(.35), 'z')


def grease_cup(x, y, z, r=.02):
    """Staufferbüchse aus Messing."""
    lz([(r * .5, 0), (r * .5, r * .8), (r, r * .9), (r, r * 2.2), (r * .85, r * 2.5), (r * .3, r * 2.6), (0, r * 2.6)], m_brass(.2), x, y, z, 16, name='grease_cup')


def insulator(x, y, z, axis='z', r=.045, L=.12):
    """Stützisolator aus Porzellan mit Rippen."""
    prof = [(r * .7, 0), (r, L * .1), (r * .7, L * .25), (r, L * .4), (r * .7, L * .55), (r, L * .7), (r * .6, L * .85), (r * .6, L)]
    lathe(prof, m_porcelain(), (x, y, z), axis=axis, seg=20, name='insulator')


# ---------------------------------------------------------------- Materialien
@cached
def m_void():
    """Tiefer Schatten in den Gruben des Grundrahmens."""
    return m_plain('void', (.002, .002, .002), 0, 1.0)


@cached
def m_concrete():
    n = N('concrete')
    d = n.noise(3.5, 6, .7)
    n.to(n.mix(n.ramp(d, [(.3, 0.0), (.75, 1.0)]), (.36, .35, .33), (.5, .49, .46)), 'Base Color')
    n.set(rough=.82)
    n.to(n.bump(n.noise(70, 5, .7), .3, .002), 'Normal')
    return n.m


@cached
def m_hallfloor():
    """Polierte Natursteinplatten in Grau, Braun und Grün, im Verband verlegt."""
    n = N('hallfloor')
    br = n.new('TexBrick')
    br.offset = .5
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = .007
    br.inputs['Mortar Smooth'].default_value = .15
    br.inputs['Bias'].default_value = 0.0
    br.inputs['Brick Width'].default_value = .62
    br.inputs['Row Height'].default_value = .41
    br.inputs['Color1'].default_value = (0, 0, 0, 1)
    br.inputs['Color2'].default_value = (1, 1, 1, 1)
    br.inputs['Mortar'].default_value = (.5, .5, .5, 1)
    n.link(n.tc.outputs['Object'], br.inputs['Vector'])
    pal = n.ramp(br.outputs['Color'], [(0, (.035, .04, .047)), (.16, (.075, .082, .085)), (.3, (.105, .07, .045)), (.44, (.06, .066, .07)),
                                       (.58, (.05, .068, .058)), (.72, (.12, .115, .105)), (.86, (.13, .075, .04)), (1, (.045, .05, .058))])
    vein = n.noise(2.4, 9, .72, dist=1.7)
    col = n.mix(n.math('MULTIPLY', n.ramp(vein, [(.4, 0.0), (.66, 1.0)]), .45), pal, n.mix(.5, pal, (.2, .19, .17)))
    col = n.mix(br.outputs['Fac'], col, (.05, .048, .045))
    n.to(col, 'Base Color')
    smear = n.noise(1.1, 4, .6)
    n.to(n.math('ADD', n.math('MULTIPLY', br.outputs['Fac'], .5), n.math('ADD', n.math('MULTIPLY', smear, .16), .035)), 'Roughness')
    wave = n.math('MULTIPLY', n.noise(1.7, 3, .5), .5)
    h = n.math('SUBTRACT', n.math('ADD', wave, n.math('MULTIPLY', n.noise(14, 5, .7), .06)), n.math('MULTIPLY', br.outputs['Fac'], .6))
    n.to(n.bump(h, .22, .004), 'Normal')
    n.set(spec=.5)
    return n.m


@cached
def m_wood():
    """Lackiertes Brett der Werkzeugtafel."""
    n = N('wood')
    g = n.noise(2.2, 5, .6, n.coords((1.2, 30, 30)))
    n.to(n.mix(n.ramp(g, [(.3, 0.0), (.7, 1.0)]), (.13, .04, .012), (.27, .1, .03)), 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', g, .2), .22), 'Roughness')
    n.to(n.bump(g, .15, .001), 'Normal')
    n.set(coat=.3, coatr=.15)
    return n.m


@cached
def m_fabric():
    """Mit Baumwollband umwickeltes Leitungsbündel: stumpf, hellbraun, verstaubt."""
    n = N('fabric')
    d = n.noise(40, 5, .7)
    w = n.new('TexWave', wave_type='BANDS', bands_direction='DIAGONAL')
    w.inputs['Scale'].default_value = 55
    w.inputs['Distortion'].default_value = 1.5
    n.link(n.tc.outputs['Object'], w.inputs['Vector'])
    n.to(n.mix(n.math('MULTIPLY', w.outputs['Fac'], .35), n.mix(d, (.2, .145, .085), (.36, .28, .17)), (.12, .085, .05)), 'Base Color')
    n.set(rough=.85, sheen=.4)
    n.to(n.bump(n.math('ADD', w.outputs['Fac'], n.noise(260, 3, .6)), .5, .0025), 'Normal')
    return n.m


@cached
def m_cloth():
    """Stoffumsponnene, gelackte Einzelleitung: dunkelbraun mit feinem Geflecht."""
    n = N('cloth')
    d = n.noise(70, 4, .6)
    n.to(n.mix(d, (.035, .024, .016), (.1, .07, .042)), 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', d, .25), .42), 'Roughness')
    n.to(n.bump(n.noise(900, 2, .5), .5, .0008), 'Normal')
    n.set(coat=.15, coatr=.3)
    return n.m


@cached
def m_cord():
    return m_plain('cord', (.5, .43, .3), 0, .8)


@cached
def m_porcelain():
    return m_plain('porcelain', (.78, .75, .68), 0, .18, .4)


@cached
def m_slate():
    """Schieferplatte eines Klemmenbretts."""
    n = N('slate')
    d = n.noise(25, 5, .7)
    n.to(n.mix(d, (.03, .033, .036), (.07, .072, .075)), 'Base Color')
    n.set(rough=.45)
    return n.m


@cached
def m_mesh(pitch=.045):
    """Drahtgeflecht des Schutzgitters als durchbrochene Fläche in der lokalen xz-Ebene."""
    n = N('mesh')
    sep = n.new('SeparateXYZ')
    n.link(n.tc.outputs['Object'], sep.inputs[0])
    a = n.math('FRACT', n.math('DIVIDE', n.math('ADD', sep.outputs['X'], sep.outputs['Z']), pitch))
    b = n.math('FRACT', n.math('DIVIDE', n.math('SUBTRACT', sep.outputs['X'], sep.outputs['Z']), pitch))
    wire = n.math('MAXIMUM', n.math('LESS_THAN', a, .12), n.math('LESS_THAN', b, .12))
    n.set(col=(.012, .012, .012), rough=.5)
    n.to(wire, 'Alpha')
    return n.m


@cached
def m_dial():
    """Weißes Zifferblatt, leicht vergilbt."""
    n = N('dial')
    d = n.noise(30, 4, .6)
    n.to(n.mix(n.math('MULTIPLY', d, .5), (.86, .85, .8), (.74, .69, .56)), 'Base Color')
    n.set(rough=.42)
    return n.m


@cached
def m_boltsteel():
    """Blank gegriffener Stahl an Schraubenköpfen und Wellenenden: dunkel, leicht fleckig."""
    n = N('boltsteel')
    d = n.noise(90, 5, .7)
    n.to(n.mix(n.ramp(d, [(.35, 0.0), (.8, 1.0)]), (.42, .42, .43), (.13, .11, .09)), 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', d, .25), .24), 'Roughness')
    n.set(metal=1.0)
    return n.m


@cached
def m_oldplaster():
    """Außenwand: alter Kalkputz, die Tünche stellenweise abgeblättert. Muster in Weltkoordinaten, damit es über
    die Wandstücke hinweg durchläuft."""
    n = N('oldplaster')
    P = n.new('NewGeometry').outputs['Position']
    a = n.noise(.55, 12, .72, P, .6)
    b = n.noise(2.3, 8, .7, P)
    k = n.ramp(n.math('ADD', n.math('MULTIPLY', a, .7), n.math('MULTIPLY', b, .3)), [(.43, 0.0), (.5, .7), (.62, 1.0)])
    col = n.mix(k, (.74, .72, .67), (.5, .46, .385))
    col = n.mix(n.math('MULTIPLY', n.ramp(n.noise(6, 6, .7, P), [(.45, 0.0), (.75, 1.0)]), .35), col, (.36, .325, .265))
    n.to(col, 'Base Color')
    n.set(rough=.92)
    n.to(n.bump(n.math('ADD', n.math('MULTIPLY', n.noise(40, 6, .7, P), .5), n.math('MULTIPLY', k, .5)), .5, .006), 'Normal')
    return n.m


@cached
def m_tiles():
    """Sockel aus ockergelb glasierten Wandfliesen, im Verband gesetzt (Muster in der lokalen xz-Ebene)."""
    n = N('tiles')
    mp = n.new('Mapping')
    mp.inputs['Rotation'].default_value = (math.pi / 2, 0, 0)
    n.link(n.tc.outputs['Object'], mp.inputs['Vector'])
    br = n.new('TexBrick')
    br.offset = .5
    for k, v in (('Scale', 1.0), ('Mortar Size', .003), ('Mortar Smooth', .1), ('Bias', 0.0), ('Brick Width', .15), ('Row Height', .075)):
        br.inputs[k].default_value = v
    br.inputs['Color1'].default_value = (0, 0, 0, 1)
    br.inputs['Color2'].default_value = (1, 1, 1, 1)
    n.link(mp.outputs[0], br.inputs['Vector'])
    pal = n.ramp(br.outputs['Color'], [(0, (.42, .22, .04)), (.5, (.56, .32, .06)), (1, (.36, .17, .035))])
    n.to(n.mix(br.outputs['Fac'], pal, (.2, .18, .15)), 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', br.outputs['Fac'], .6), .14), 'Roughness')
    n.to(n.bump(n.math('SUBTRACT', n.math('MULTIPLY', n.noise(9, 4, .6), .3), br.outputs['Fac']), .3, .002), 'Normal')
    n.set(coat=.4, coatr=.1)
    return n.m


@cached
def m_checker():
    """Riffelblech der Kanalabdeckungen rund um den Grundrahmen: grau gestrichen, auf den Laufwegen blank getreten."""
    n = N('checker')
    br = n.new('TexBrick')
    br.offset = .5
    for k, v in (('Scale', 1.0), ('Mortar Size', .006), ('Mortar Smooth', .2), ('Bias', 0.0), ('Brick Width', 1.1), ('Row Height', .62)):
        br.inputs[k].default_value = v
    n.link(n.tc.outputs['Object'], br.inputs['Vector'])
    mp = n.new('Mapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.pi / 4)
    mp.inputs['Scale'].default_value = (36, 36, 36)
    n.link(n.tc.outputs['Object'], mp.inputs['Vector'])
    ck = n.new('TexChecker')
    ck.inputs['Scale'].default_value = 1.0
    n.link(mp.outputs[0], ck.inputs['Vector'])
    wear = n.ramp(n.noise(1.3, 6, .7), [(.4, 0.0), (.7, 1.0)])
    col = n.mix(wear, (.1, .105, .105), (.17, .17, .165))
    n.to(n.mix(br.outputs['Fac'], col, (.03, .03, .03)), 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', wear, .5), .25), 'Metallic')
    n.to(n.math('ADD', n.math('MULTIPLY', wear, -.18), .5), 'Roughness')
    n.to(n.bump(n.math('SUBTRACT', n.math('MULTIPLY', ck.outputs['Fac'], .6), br.outputs['Fac']), .6, .003), 'Normal')
    return n.m


def m_ink():
    return m_plain('ink', (.012, .012, .012), 0, .55)


def m_white():
    return m_plain('labelwhite', (.84, .83, .78), 0, .5)


def m_cab():
    return m_plain('cabinet', (.55, .58, .56), 0, .38, .15)


def wall_mat():
    return m_plaster((.80, .79, .76))


# ---------------------------------------------------------------- Maschinensatz
def base():
    """Grundrahmen aus Guss mit Wulstrand und erhabener Schrift, darunter der Betonsockel.
    Nach den Fotos: Form, Schrift auf der Längsseite, Öltank mit verschraubten Deckeln. Maße geschätzt."""
    blk = m_castblack()
    box(BX0 - .32, BX1 + .32, BY0 - .32, BY1 + .32, 0, .03, m_concrete(), .006, name='plinth')
    prof = [(-.05, .03), (-.05, .075), (-.01, .10), (.0, .12), (.014, .44), (.004, .5), (.0, .545), (.012, .585), (.04, .61),
            (.08, BZ), (.14, BZ), (.16, DECK)]
    loft(BX0, BX1, BY0, BY1, .34, prof, blk, 'base')
    # erhabene Gussschrift auf der Bedienseite
    t = text3d('GENERAL ELECTRIC COMPANY', -.35, BY0 + .008, .285, .215, blk, .014, name='cast_text')
    t.data.space_character = 1.22
    t.data.offset = .0035
    # Gruben unter Motor und Alternator
    box(XM0 - .02, XM0 + LM + .1, -.9, .9, DECK, DECK + .004, m_void(), 0, name='pit')
    box(XA - .42, XA + .42, YA - .95, YA + .95, DECK, DECK + .004, m_void(), 0, name='pit')
    # Öltank mit verschraubten Deckeln unter Getriebe und Hilfsölpumpe
    box(-.86, 1.28, -1.08, .86, DECK, PLAT, blk, .03, name='oiltank')
    items = []
    for x0, x1, y0, y1 in ((-.8, -.05, -1.02, -.55), (.0, 1.22, -1.02, -.5), (-.8, -.5, .48, .8), (.55, 1.22, -.42, .8)):
        box(x0, x1, y0, y1, PLAT, PLAT + .012, blk, .004, name='cover')
        nx, ny = max(2, int((x1 - x0) / .17)), max(2, int((y1 - y0) / .17))
        for i in range(nx + 1):
            for j in range(ny + 1):
                if i in (0, nx) or j in (0, ny):
                    items.append(((x0 + .03 + (x1 - x0 - .06) * i / nx, y0 + .03 + (y1 - y0 - .06) * j / ny, PLAT + .012), (0, 0, 1)))
    hexbolts(items, .011, .01, m_boltsteel(), 'cover_bolts')
    # Fundamentschrauben und runde Deckel auf dem Rand
    items = []
    for i in range(13):
        x = BX0 + .5 + i * (BX1 - BX0 - 1.0) / 12
        items += [((x, BY0 + .11, BZ), (0, 0, 1)), ((x, BY1 - .11, BZ), (0, 0, 1))]
    hexbolts(items, .034, .034, blk, 'anchor_bolts')
    for x, y in ((BX0 + .33, BY0 + .36), (BX1 - .33, BY0 + .36), (BX0 + .33, BY1 - .36), (-1.15, BY0 + .2), (1.2, BY0 + .2)):
        lz([(.11, 0), (.11, .014), (.1, .02), (.03, .02), (.03, .04), (0, .04)], blk, x, y, DECK if abs(x) > 2 else BZ, 24, name='lid')
    # Rippen und Stopfen an der Längsseite
    for x in (-3.3, -2.35, 1.72, 3.1):
        box(x - .05, x + .05, BY0 - .03, BY0 + .04, .1, .5, blk, .02, name='rib')
    for x in (-2.7, 2.6):
        ly([(.09, 0), (.09, .035), (.07, .05), (.035, .05), (.035, .075), (0, .075)], blk, x, BY0 + .012, .3, 24, name='plug')


NP_MOTOR = (('INDUCTION MOTOR', .066, .027), ('H.P. 500      VOLTS 2000', .028, .0165), ('CYCLES 50      SPEED 730', -.002, .0165),
            ('GENERAL ELECTRIC CO.', -.04, .021), ('SCHENECTADY, N.Y., U.S.A.', -.071, .014))
NP_ALT = (('ALTERNATOR', .066, .027), ('K.W. 200      CYCLES 17200', .028, .0165), ('SPEED 2115      PHASE 1', -.002, .0165),
          ('GENERAL ELECTRIC CO.', -.04, .021), ('SCHENECTADY, N.Y., U.S.A.', -.071, .014))


def nameplate(lines=NP_MOTOR):
    """Messingschild mit erhabener Schrift auf dunklem Grund, um den Ursprung gebaut, Blick nach -y.
    Das Motorschild folgt gekürzt dem Foto (ohne Bildzeichen); das Schild des Alternators ist angenommen."""
    br = m_brass(-.1)
    dark = m_plain('npdark', (.035, .028, .02), .4, .5)
    w, h = .31, .2
    box(-w / 2, w / 2, -.004, .004, -h / 2, h / 2, br, .002, name='nameplate')
    box(-w / 2 + .008, w / 2 - .008, -.005, 0, -h / 2 + .008, h / 2 - .008, dark, 0, name='np_field')
    for txt, z, s in lines:
        text3d(txt, 0, -.0054, z, s, br, .0008, name='np_text')
    hexbolts([((sx * (w / 2 - .016), -.004, sz * (h / 2 - .016)), (0, -1, 0)) for sx in (-1, 1) for sz in (-1, 1)], .005, .004, br, 'np_screws')


def motor():
    """Asynchronmotor 500 PS mit Schleifringläufer: Trommelgehäuse auf Füßen, rechts das offene Schleifringende
    mit Messingringen und kupfernem Bürstenapparat.
    Nach den Fotos: Trommel mit Wulsträndern, Lagerbügel mit Außenlager, Klemmenkasten mit drei Leitungen, Schild auf
    der Trommel. Angenommen: Lage und Aussehen von Schleifringen und Bürsten (auf den Fotos kaum zu sehen)."""
    blk, bs = m_castblack(), m_boltsteel()
    x0, L, R = XM0, LM, RM
    xe = x0 + L
    D = H - DECK
    lx_tomb([(.64, 0, False), (.86, 0, True), (.915, .02, True), (.955, .065, True), (R, .15, True), (R, L - .15, True), (.955, L - .065, True),
             (.915, L - .02, True), (.86, L, True), (.64, L, False)], blk, x0, 0, H, D, 128, 'motor_frame')
    for dx in (.2, L - .2):
        lx_tomb([(R, dx - .024, True), (R + .013, dx - .018, True), (R + .013, dx + .018, True), (R, dx + .024, True)], blk, x0, 0, H, D, 128, 'motor_band')
    items = []
    for s in (-1, 1):
        box(x0 - .07, xe + .07, s * 1.0 - .1, s * 1.0 + .1, DECK, BZ + .1, blk, .02, name='motor_foot')
        items += [((x0 + q, s * 1.02, BZ + .1), (0, 0, 1)) for q in (.08, L - .08)]
    hexbolts(items, .04, .04, bs, 'motor_footbolts')
    # Lagerschild zur Kupplung
    lx([(.86, 0), (.845, -.03), (.52, -.13), (.33, -.2), (.26, -.26), (.26, -.40), (.2, -.43), (.11, -.43)], blk, x0, 0, H, 64, name='motor_shield')
    boltring(x0 - .012, 0, H, .8, 16, .024, .022, blk, -1, name='motor_shieldbolts')
    for i in range(8):                                       # Rippen, an den Kegel des Lagerschilds geneigt
        o = box(-.03, .03, -.014, .014, .38, .863, blk, .008, piv=(0, 0, 0), name='shield_rib')
        o.rotation_mode = 'ZYX'
        o.rotation_euler = (i * math.pi / 4 + .39, .319, 0)
        o.location = (x0 - .31, 0, H)
    grease_cup(x0 - .33, 0, H + .26)
    # Schleifringende: Wickelkopf mit Kupferbügeln, drei Schleifringe, Bürstenbrücke
    cu = m_copper(.3)
    wind = m_plain('winding', (.07, .04, .025), 0, .6)
    lx([(.66, .0), (.64, .06), (.5, .13), (.3, .16), (.16, .17)], wind, xe - .03, 0, H, 48, name='rotor_end')
    boxes([((xe + .1, .56 * math.cos(a), H + .56 * math.sin(a)), (.05, .016, .007), Matrix.Rotation(a, 3, 'X') @ Matrix.Rotation(.5, 3, 'Z'))
           for a in [2 * math.pi * i / 64 for i in range(64)]], m_copper(.5), 'winding_clips')
    lx([(.09, 0), (.09, .66)], m_steel(.3), xe, 0, H, 24, name='motor_shaft')
    br = m_brass(.1)
    for i in range(3):
        lx([(.15, 0), (.275, 0), (.28, .006), (.28, .042), (.275, .048), (.15, .048)], m_brass(-.5), xe + .2 + i * .078, 0, H, 64, name='slipring')
    lx([(.2, 0), (.2, .27)], m_plain('ringhub', (.03, .02, .015), 0, .5), xe + .18, 0, H, 32, name='ring_hub')
    ring(xe + .2, 0, H, .43, .016, m_brass(.3), 64, 'x', 'brush_ring')
    items, coal, studs, springs = [], [], [], []
    for a in (35, 90, 145, 215, 270, 325):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        M = Matrix.Rotation(math.radians(a), 3, 'X')
        for i in range(3):
            xr = xe + .224 + i * .078
            items.append(((xr, .345 * c, H + .345 * s), (.02, .04, .026), M))          # Bürstenhalter aus Bronze
            coal.append(((xr, .295 * c, H + .295 * s), (.014, .014, .02), M))          # Kohlebürste auf dem Ring
            springs.append([(xr + .012, .37 * c, H + .37 * s), (xr + .02, .4 * c - .02 * s, H + .4 * s + .02 * c), (xr + .012, .43 * c, H + .43 * s)])
        studs.append([(xe + .18, .43 * c, H + .43 * s), (xe + .46, .43 * c, H + .43 * s)])
    boxes(items, m_brass(.1), 'brush_holders')
    boxes(coal, m_plain('carbon', (.02, .02, .022), .3, .45), 'brushes')
    tubes(studs, .013, m_brass(.3), 'brush_studs', nurbs=False)
    tubes(springs, .007, cu, 'brush_leads', res=2)
    # Lagerbügel wie auf den Fotos: zwei breite waagrechte Arme und ein oberer Arm tragen das Außenlager
    for s in (-1, 1):
        o = tubes([[(xe - .04, s * .83, 0), (xe + .2, s * .84, 0), (xe + .45, s * .7, 0), (xe + .58, s * .42, 0), (xe + .62, s * .15, 0)]], .095, blk, 'yoke', res=6)
        o.location = (0, 0, H)
        o.scale = (1, 1, 1.45)
    o = tubes([[(xe - .03, 0, .84), (xe + .16, 0, .84), (xe + .4, 0, .7), (xe + .56, 0, .42), (xe + .62, 0, .18)]], .055, blk, 'yoke_top', res=6)
    o.location = (0, 0, H)
    o.scale = (1, 5.5, 1)
    lx([(.15, .44), (.21, .46), (.24, .52), (.24, .72), (.21, .78), (.2, .79), (.2, .81), (.12, .83), (0, .83)], blk, xe, 0, H, 48, name='outer_bearing')
    boltring(xe + .79, 0, H, .165, 6, .016, .014, bs, 1, name='bearing_capbolts')
    lx([(.035, 0), (.035, .012), (.02, .02), (0, .02)], m_brass(.15), xe + .83, 0, H, 16, name='bearing_plug')
    lz([(.03, 0), (.03, .03), (.045, .04), (.045, .09), (.03, .1), (0, .1)], m_brass(.2), xe + .62, 0, H + .23, 16, name='oilcup')
    boltring(xe + .005, 0, H, .76, 16, .024, .022, bs, 1, a0=.2, name='end_bolts')
    # Klemmenkasten vor der Stirnseite auf der Bedienseite, drei stoffumsponnene Leitungen mit Kupferkabelschuhen
    # hinauf zum Bürstenapparat
    box(xe + .03, xe + .37, -.82, -.16, DECK, 1.32, blk, .012, name='terminal_box')
    box(xe + .37, xe + .382, -.79, -.19, BZ + .05, 1.29, blk, .006, name='terminal_lid')
    hexbolts([((xe + .382, -.49 + sy * .27, .96 + sz * .29), (1, 0, 0)) for sy in (-1, 1) for sz in (-1, 0, 1)], .012, .01, bs, 'terminal_bolts')
    paths = [[(xe + .1 + i * .085, -.6 + i * .12, 1.32), (xe + .1 + i * .085, -.6 + i * .12, 1.42), (xe + .16 + i * .08, -.5 + i * .07, H - .28),
              (xe + .224 + i * .078, -.36, H - .22), (xe + .224 + i * .078, -.3, H - .2)] for i in range(3)]
    tubes(paths, .024, m_cloth(), 'motor_cables')
    boxes([((p[-1][0], p[-1][1] + .02, p[-1][2] + .005), (.018, .035, .005), None) for p in paths], cu, 'motor_lugs')
    for p in paths:
        lz([(.034, 0), (.034, .025), (.028, .03)], m_brass(.3), p[0][0], p[0][1], 1.32, 12, name='gland')
    # Typenschild oben auf der Trommel, zur Bedienseite geneigt
    phi = math.radians(26)
    placed(Matrix.Translation((x0 + L / 2, -(R + .003) * math.cos(phi), H + (R + .003) * math.sin(phi))) @ Matrix.Rotation(-phi, 4, 'X'), nameplate)


def coupling(id, x0, x1, y, z, rh, rf, n, rb, rbolt):
    """Messingkupplung mit Flanschpaar. Die n Schrauben des Lochkreises stehen als acht Zustände
    je um ein Achtel der Teilung weiter, sodass die Bildfolge nahtlos umläuft.
    Nach den Fotos: blanke Kupplungen, am Motor mit sichtbarem Schraubenkranz. Schraubenzahl angenommen."""
    br = m_brass(-.05)
    L = x1 - x0
    xm = (x0 + x1) / 2
    with grp(id):
        lx([(rh * .7, 0), (rh * .82, 0), (rh, .015), (rh, L / 2 - .06), (rh * 1.06, L / 2 - .055), (rf, L / 2 - .05), (rf, L / 2 - .005), (rf - .012, L / 2 - .003),
            (rf - .012, L / 2 + .003), (rf, L / 2 + .005), (rf, L / 2 + .05), (rh * 1.06, L / 2 + .055), (rh, L / 2 + .06), (rh, L - .015), (rh * .82, L), (rh * .7, L)],
           br, x0, y, z, 64, name='coupling')
        for dx in (.05, L - .05):
            ring(x0 + dx, y, z, rh, .008, br, 48, 'x', 'coupling_bead')
        dark = m_plain('couplingbolt', (.33, .33, .34), 1.0, .32)
        for k in range(8):
            with tag(id, k):
                a0 = 2 * math.pi / n * k / 8
                items = []
                for i in range(n):
                    a = a0 + 2 * math.pi * i / n
                    c, s = y + rb * math.cos(a), z + rb * math.sin(a)
                    items += [((xm + .05, c, s), (1, 0, 0)), ((xm - .05, c, s), (-1, 0, 0))]
                hexbolts(items, rbolt, rbolt * 1.1, dark, 'coupling_bolts')
    lo, hi = bbox(GROUPS[id])
    INFO[id] = dict(kind='rot', n=8, box=(lo, hi), bolts=n)


def small_gauge(x, y, z, r, m=None):
    """Kleines Messingmanometer als Zierde: Gehäuse, Zifferblatt, Glas. Blick nach -y."""
    ly([(r * .5, -.004), (r, 0), (r, r * .5), (r * 1.08, r * .55), (r * 1.1, r * .68), (r * .96, r * .74), (r * .9, r * .66)], m or m_brass(-.1), x, y, z, 32, name='sgauge')
    disc_xz(x, y - r * .56, z, r * .9, m_dial(), 32, name='sgauge_dial')
    tubes([[(x, y - r * .6, z), (x - r * .55, y - r * .6, z + r * .4)]], r * .03, m_ink(), 'sgauge_hand', nurbs=False)
    disc_xz(x, y - r * .68, z, r * .93, m_glass(), 32, name='pane')


def gearbox():
    """Getriebe 1 : 2,97 mit Kühlrippen; die schnelle Welle zum Alternator liegt tiefer und näher zur Bedienseite."""
    blk, br, cu = m_castblack(), m_brass(.2), m_copper(.5)
    box(XG0, XG1, -.5, .43, PLAT, 1.62, blk, .03, name='gear_lower')
    box(XG0 - .04, XG1 + .04, -.54, .47, 1.6, 1.665, blk, .012, name='gear_flange')
    box(XG0 + .03, XG1 - .03, -.4, .41, 1.665, 2.08, blk, .05, name='gear_upper')
    items = []
    for i in range(9):
        x = XG0 + .02 + i * (XG1 - XG0 - .04) / 8
        items += [((x, -.51, 1.665), (0, 0, 1)), ((x, .44, 1.665), (0, 0, 1))]
    hexbolts(items, .022, .022, m_boltsteel(), 'gear_bolts')
    for i in range(10):                                   # Kühlrippen quer über den Deckel und an der Vorderseite
        x = XG0 + .1 + i * (XG1 - XG0 - .2) / 9
        box(x - .011, x + .011, -.43, .4, 2.04, 2.27, blk, .01, name='fin')
        box(x - .011, x + .011, -.465, -.38, 1.69, 2.1, blk, .01, name='fin_front')
    box(XG0 + .02, XG1 - .02, -.47, -.43, 2.07, 2.11, blk, .008, name='fin_rail')
    # Lagerdeckel an den Wellenaustritten
    lx([(.22, 0), (.22, .05), (.17, .075), (.12, .08)], blk, XG1, 0, H, 40, name='gear_cap')
    boltring(XG1 + .05, 0, H, .185, 8, .016, .014, m_boltsteel(), 1, name='gear_capbolts')
    lx([(.18, 0), (.18, -.05), (.14, -.075), (.1, -.08)], blk, XG0, YA, ZA, 40, name='gear_cap')
    boltring(XG0 - .05, YA, ZA, .15, 6, .014, .012, m_boltsteel(), -1, name='gear_capbolts')
    lx([(.2, 0), (.2, -.03), (.1, -.05), (0, -.05)], blk, XG0, .12, H, 32, name='gear_cap')
    lx([(.15, 0), (.15, .03), (.08, .05), (0, .05)], blk, XG1, YA, ZA, 32, name='gear_cap')
    grease_cup(XG1 + .04, 0, H + .21)
    grease_cup(XG0 - .04, YA, ZA + .17)
    # Messingmanometer, Schauglasrohr und kupferne Ölleitungen auf der Bedienseite
    lz([(.012, 0), (.012, .1), (.02, .105), (.02, .13), (.012, .135), (.012, .16)], br, XG0 + .14, -.6, 1.82, 16, name='gauge_stem')
    small_gauge(XG0 + .14, -.6, 2.03, .058)
    pipe([(XG0 + .14, -.6, 1.82), (XG0 + .14, -.6, 1.74), (XG0 + .14, -.52, 1.74)], .012, br, .03)
    lz([(.014, 0), (.014, .34), (.02, .345), (.02, .36), (0, .36)], br, XG1 - .2, -.5, 1.72, 16, name='sight_tube')
    pipe([(XG0 + .3, -.47, 1.9), (XG0 + .3, -.6, 1.9), (XG0 + .3, -.62, 1.5), (XG0 + .3, -.62, PLAT + .02)], .02, cu, .06, 'oil_pipe')
    pipe([(XG0 + .42, -.47, 2.0), (XG0 + .42, -.58, 2.0), (XG0 + .52, -.58, 1.75), (XG0 + .52, -.58, 1.3), (XG0 + .52, -.7, 1.3)], .016, cu, .05, 'oil_pipe')
    unions([((XG0 + .3, -.62, 1.55), 'z'), ((XG0 + .3, -.62, PLAT + .06), 'z'), ((XG0 + .52, -.58, 1.68), 'z'), ((XG0 + .3, -.5, 1.9), 'y'), ((XG0 + .42, -.5, 2.0), 'y')], .02)


def oil_pump():
    """Hilfsölpumpe vor dem Getriebe: gerippter Motor mit angeflanschter Pumpe."""
    blk, cu = m_castblack(), m_copper(.5)
    y, z, r = -.8, PLAT + .3, .25
    lx([(.07, 0), (.16, 0), (.22, .04), (r, .1), (r, .12), (r - .02, .13), (r - .02, .37), (r, .38), (r, .4), (.22, .46), (.16, .5), (.07, .5)], blk, .12, y, z, 48, name='pump_motor')
    for i in range(8):
        a = i * math.pi / 4
        box(.22, .52, -.02, .02, r - .03, r + .012, blk, .008, rot=(a, 0, 0), piv=(.37, 0, 0), name='pump_rib').location = (.37, y, z)
    box(.2, .54, y - .2, y + .2, PLAT, PLAT + .09, blk, .015, name='pump_foot')
    lx([(.045, 0), (.045, .14)], m_steel(.3), .62, y, z, 16, name='pump_shaft')
    lx([(.045, 0), (.08, 0), (.08, .06), (.045, .06)], m_brass(.2), .65, y, z, 24, name='pump_coupling')
    box(.74, 1.06, y - .17, y + .17, PLAT, z + .17, blk, .03, name='pump_body')
    lx([(.13, 0), (.13, .03), (.07, .045), (0, .045)], blk, 1.06, y, z, 24, name='pump_cap')
    boltring(.74, y, z, .13, 6, .014, .012, m_boltsteel(), -1, name='pump_bolts')
    pipe([(.79, y, z + .17), (.79, y, z + .34), (.79, -.6, z + .34), (.79, -.47, 1.45)], .026, cu, .07, 'pump_pipe')
    pipe([(.74, y - .1, z - .12), (.6, y - .22, z - .12), (.1, y - .22, PLAT + .06), (-.05, y - .22, PLAT + .06)], .022, cu, .06, 'pump_pipe')
    unions([((.79, y, z + .2), 'z'), ((.79, -.52, z + .34), 'y'), ((.66, y - .17, z - .12), 'x')], .026)
    valve(.79, y, z + .28, .03, 'y')
    grease_cup(.14, y, z + .16)
    grease_cup(.6, y, z + .16)


def sight_glasses():
    """Zwei Ölschaugläser mit Messingfassung im schwarzen Rahmen auf einem Schrank vor dem Getriebe.
    Nach den Fotos: Lage und Doppelglas. Angenommen: Messingfassung (auf den Fotos dunkel), Düse und Ölstrahl."""
    blk, br, cu = m_castblack(), m_brass(-.2), m_copper(.5)
    x0, x1, yf = -.74, -.16, -1.36
    box(x0, x1, yf, yf + .3, DECK, 1.0, blk, .012, name='sight_cabinet')
    box(x0 + .03, x1 - .03, yf - .008, yf, BZ + .06, .97, blk, .005, name='sight_door')
    box(x0 - .01, x1 + .01, yf + .02, yf + .12, 1.0, 1.345, blk, .01, name='sight_frame')
    items = []
    oil = m_plain('oil', (.45, .2, .02), 0, .08, .5)
    for i, x in enumerate((x0 + .15, x1 - .15)):
        ly([(.128, 0), (.128, .03), (.12, .042), (.104, .042), (.1, .02)], br, x, yf + .02, 1.17, 48, name='sight_bezel')
        disc_xz(x, yf + .004, 1.17, .1, m_plain('sightback', (.015, .013, .01), 0, .3), 32, name='sight_back')
        # Tropfdüse, Ölstrahl und Ölspiegel hinter dem gewölbten Glas
        lz([(.012, 0), (.012, -.03), (.007, -.04), (.004, -.045)], br, x, yf - .012, 1.26, 12, name='sight_nozzle')
        lz([(.003, 0), (.003, -.11)], oil, x, yf - .012, 1.215, 8, name='sight_oil')
        box(x - .085, x + .085, yf - .02, yf + .004, 1.085, 1.118, oil, .004, name='sight_oil')
        ly([(.1, 0), (.098, .012), (.088, .024), (.066, .034), (.035, .04), (0, .042)], m_glass(), x, yf - .012, 1.17, 40, name='pane')
        items += [((x + .114 * math.cos(a), yf - .025, 1.17 + .114 * math.sin(a)), (0, -1, 0)) for a in [math.pi / 3 * j + .5 for j in range(6)]]
    hexbolts(items, .008, .006, m_boltsteel(), 'sight_bolts')
    hexbolts([((x0 + .02 + i * (x1 - x0 - .04) / 3, yf + .02, z), (0, -1, 0)) for i in range(4) for z in (1.02, 1.325)], .012, .01, m_boltsteel(), 'sight_framebolts')
    pipe([(x0 + .1, yf + .16, 1.345), (x0 + .1, yf + .16, 1.46), (x0 + .1, -.6, 1.46)], .016, cu, .05, 'sight_pipe')
    pipe([(x1 - .1, yf + .16, 1.345), (x1 - .1, yf + .16, 1.42), (x1 - .1, -.49, 1.42)], .016, cu, .05, 'sight_pipe')
    unions([((x0 + .1, yf + .16, 1.37), 'z'), ((x1 - .1, yf + .16, 1.37), 'z')], .016)


def armature_leads(s):
    """Ankerleitungen einer Stirnseite: Messingklemmen, Kupferkabelschuhe, stoffumsponnene Einzelleitungen radial
    nach außen zum geschnürten Sammelbündel, das zum Klemmenrahmen auf der Bedienseite läuft.
    Nach den Fotos: Kranz radialer Leitungen mit Messingschellen, helle umwickelte Bündel im Bogen, verschraubter
    Klemmenblock. Angenommen: Zahl der Leitungen (48), Schnürung, Kupferlaschen und die Leitungen hinab zum Deck."""
    br, cu, blk = m_brass(.2), m_copper(.3), m_castblack()
    nc = 48
    lx([(.75, s * .19), (.75, s * .206), (.66, s * .206), (.66, s * .19)], m_slate(), XA, YA, ZA, 96, name='alt_termring')
    boltring(XA + s * .206, YA, ZA, .70, nc, .015, .024, br, s, name='alt_terminals')
    lugs, clips, leads, cuffs = [], [], [], []
    for i in range(nc):
        a = 2 * math.pi * i / nc
        M = Matrix.Rotation(a, 3, 'X')
        lugs.append(((XA + s * .213, YA + .742 * math.cos(a), ZA + .742 * math.sin(a)), (.003, .034, .011), M))
        pts = [(XA + s * dx, YA + r * math.cos(a + da), ZA + r * math.sin(a + da))
               for r, dx, da in ((.768, .218, 0), (.8, .245, 0), (.84, .258, .015), (.872, .246, .04), (.888, .228, .06))]
        leads.append(pts)
        cuffs.append(pts[:2])
        a2 = a + .06
        clips.append(((XA + s * .226, YA + .892 * math.cos(a2), ZA + .892 * math.sin(a2)), (.012, .012, .015), Matrix.Rotation(a2, 3, 'X')))
    boxes(lugs, cu, 'alt_lugs')
    boxes(clips, br, 'alt_clips')
    tubes(leads, .0125, m_cloth(), 'alt_leads', res=2)
    tubes(cuffs, .0155, m_fabric(), 'alt_cuffs', res=2, nurbs=False)
    # Sammelbündel rund um die Stirnseite, mit Schnur abgebunden
    rb_, xb_ = .928, XA + s * .228
    ring(xb_, YA, ZA, rb_, .033, m_fabric(), 96, 'x', 'alt_bundle')
    lace = []
    for k in range(60):
        a = 2 * math.pi * k / 60
        c = Vector((xb_, YA + rb_ * math.cos(a), ZA + rb_ * math.sin(a)))
        er, ex = Vector((0, math.cos(a), math.sin(a))), Vector((1, 0, 0))
        lace.append([tuple(c + er * (.036 * math.cos(t)) + ex * (.036 * math.sin(t))) for t in [2 * math.pi * j / 8 for j in range(8)]])
    tubes(lace, .0035, m_cord(), 'alt_lacing', res=1, nurbs=False, cyc=True)
    # zweites, dickes Bündel im Bogen über den Wulst hinab zum Klemmenrahmen
    pts = [(XA + s * .262, YA + 1.0 * math.cos(math.radians(a)), ZA + 1.0 * math.sin(math.radians(a))) for a in range(58, 176, 8)]
    pts += [(XA + s * .3, YA - .93, ZA + .2), (XA + s * .3, YA - .88, ZA + .11)]
    tubes([pts], .042, m_fabric(), 'alt_cable', res=4)
    # Klemmenrahmen in halber Höhe auf der Bedienseite: Schieferbrett mit Messingbolzen und Kupferlaschen
    xa, xb = sorted((XA + s * .2, XA + s * .4))
    yf = YA - 1.0
    box(xa, xb, yf, YA - .76, ZA - .17, ZA + .12, blk, .012, name='terminal_frame')
    box(xa + .015, xb - .015, yf - .012, yf, ZA - .15, ZA + .1, m_slate(), .003, name='terminal_slate')
    studs = [((xa + .04 + i * (xb - xa - .08) / 2, yf - .012, ZA - .1 + j * .15), (0, -1, 0)) for i in range(3) for j in range(2)]
    hexbolts(studs, .014, .02, br, 'terminal_studs')
    boxes([((p[0], yf - .016, ZA - .025), (.012, .003, .09), None) for p, _ in studs[::2]], cu, 'terminal_links')
    hexbolts([((x, yf, z), (0, -1, 0)) for x in (xa + .008, xb - .008) for z in (ZA - .16, ZA + .11)], .011, .01, m_boltsteel(), 'terminal_framebolts')
    tubes([[(xa + .05 + i * (xb - xa - .1) / 2, yf + .1, ZA - .17), (xa + .05 + i * (xb - xa - .1) / 2, yf + .1, ZA - .5), (xa + .05 + i * (xb - xa - .1) / 2, yf + .22, ZA - .75),
            (xa + .05 + i * (xb - xa - .1) / 2, yf + .3, DECK)] for i in range(3)], .028, m_cloth(), 'terminal_cables')


def alternator():
    """Alexanderson-Alternator: schmaler Ständerring um die Läuferscheibe (1,6 m), beidseits Lagerbügel,
    auf den Stirnflächen der Kranz der radialen Ankerleitungen."""
    blk, bs, br = m_castblack(), m_boltsteel(), m_brass(.2)
    R = RA
    lx([(.66, -.19), (.94, -.19), (.965, -.205), (1.0, -.215), (1.04, -.2), (R, -.15), (R, .15), (1.04, .2), (1.0, .215), (.965, .205), (.94, .19), (.66, .19)],
       blk, XA, YA, ZA, 128, name='alt_frame')
    for dx in (-.08, .08):                                   # Spannbänder um den Ständer
        lx([(R, -.03), (R + .012, -.026), (R + .012, .026), (R, .03)], blk, XA + dx, YA, ZA, 128, name='alt_band')
    items = []
    for i in range(18):
        a = math.radians(8 + i * 20)
        items += [((XA + dx, YA + (R + .01) * math.cos(a), ZA + (R + .01) * math.sin(a)), (0, math.cos(a), math.sin(a))) for dx in (-.08, .08)]
    hexbolts(items, .02, .02, blk, 'alt_bandbolts')
    for s in (-1, 1):                                        # Stirnseiten
        lx([(.66, s * .19), (.63, s * .2), (.52, s * .25), (.36, s * .33), (.25, s * .39), (.22, s * .46), (.15, s * .46)], blk, XA, YA, ZA, 64, name='alt_shield')
        for i in range(12):                                  # Rippen des Lagerschilds
            a = i * math.pi / 6 + .26
            o = box(-.03, .03, -.012, .012, .27, .63, blk, .008, piv=(0, 0, 0), name='alt_rib')
            o.rotation_mode = 'ZYX'                          # erst an den Kegel neigen, dann um die Welle drehen
            o.rotation_euler = (a, -s * .464, 0)
            o.location = (XA + s * .515, YA, ZA)
        boltring(XA + s * .2, YA, ZA, .6, 18, .028, .024, bs, s, name='alt_shieldbolts')
        boltring(XA + s * .2, YA, ZA, 1.0, 30, .018, .016, blk, s, a0=.1, name='alt_rimbolts')
        armature_leads(s)
        # Lagerbügel mit Klemmbalken
        xb = XA + s * .76
        o = tubes([[(0, YA - .5, DECK), (0, YA - .5, ZA - .1), (0, YA - .42, ZA + .28), (0, YA - .2, ZA + .43), (0, YA + .2, ZA + .43), (0, YA + .42, ZA + .28),
                    (0, YA + .5, ZA - .1), (0, YA + .5, DECK)]], .07, blk, 'alt_arch', res=5)
        o.location = (xb, 0, 0)
        o.scale = (1.7, 1, 1)
        for q in (-1, 1):
            box(xb - .2, xb + .2, YA + q * .5 - .15, YA + q * .5 + .15, DECK, BZ + .06, blk, .02, name='arch_foot')
        hexbolts([((xb + sx * .14, YA + q * .5 + sy * .09, BZ + .06), (0, 0, 1)) for sx in (-1, 1) for sy in (-1, 1) for q in (-1, 1)], .03, .03, bs, 'arch_bolts')
        lx([(.11, -.22), (.2, -.21), (.26, -.13), (.28, 0), (.26, .13), (.2, .21), (.11, .22)], blk, xb, YA, ZA, 48, name='alt_bearing')
        box(xb - .23, xb + .23, YA - .32, YA + .32, ZA - .03, ZA + .03, blk, .012, name='bearing_flange')
        hexbolts([((xb + sx * .19, YA + q * .28, ZA + .03), (0, 0, 1)) for sx in (-1, 1) for q in (-1, 1)], .024, .024, bs, 'bearing_bolts')
        box(xb - .11, xb + .11, YA - .44, YA + .44, ZA + .36, ZA + .5, blk, .02, name='clamp_beam')
        hexbolts([((xb + sx * .05, YA + q * .34, ZA + .5), (0, 0, 1)) for sx in (-1, 1) for q in (-1, 1)], .038, .04, bs, 'clamp_bolts')
        lz([(.012, 0), (.012, .05), (.017, .055), (.017, .3), (.012, .31), (0, .31)], br, xb, YA - .16, ZA + .5, 12, name='thermometer')
        grease_cup(xb, YA + .12, ZA + .5, .024)
    lx([(.07, 0), (.07, 2.75)], m_steel(.3), XA - 1.2, YA, ZA, 24, name='alt_shaft')
    lx([(.2, 0), (.2, -.04), (.16, -.06), (.16, -.2), (.1, -.22), (.1, -.24), (.062, -.24)], blk, XA - .98, YA, ZA, 32, name='thrust_cap')
    lx([(.06, 0), (.06, -.2), (.052, -.21), (0, -.21)], m_steel(.25), XA - 1.22, YA, ZA, 24, name='shaft_end')
    boltring(XA - 1.02, YA, ZA, .175, 8, .014, .012, bs, -1, name='thrust_bolts')
    # Läuferscheibe, im Spalt zwischen Ständer und Lagerschild zu ahnen
    lx([(.8, -.036), (.8, .036)], m_steel(.3), XA, YA, ZA, 64, name='rotor_rim')
    # Tragzapfen auf Rippensäulen in halber Höhe
    for q in (-1, 1):
        yp = YA + q * (R + .08)
        lz([(.2, 0), (.2, .05), (.14, .09), (.115, .12), (.115, .3), (.14, .31), (.14, .34), (.115, .35), (.115, .52), (.14, .53), (.14, .56), (.115, .57),
            (.12, ZA - .15 - DECK), (.19, ZA - .1 - DECK), (.19, ZA + .08 - DECK), (.15, ZA + .12 - DECK), (0, ZA + .12 - DECK)], blk, XA, yp, DECK, 40, name='alt_post')
        box(XA - .24, XA + .24, yp - .2, yp + .2, DECK, BZ + .03, blk, .015, name='post_foot')
        hexbolts([((XA + sx * .18, yp + sy * .14, BZ + .03), (0, 0, 1)) for sx in (-1, 1) for sy in (-1, 1)], .032, .03, bs, 'post_bolts')
        box(XA - .16, XA + .16, min(YA + q * (R - .06), yp + q * .02), max(YA + q * (R - .06), yp + q * .02), ZA - .09, ZA + .07, blk, .03, name='trunnion')
        hexbolts([((XA + sx * .1, yp, ZA + .12), (0, 0, 1)) for sx in (-1, 1)], .034, .035, bs, 'trunnion_bolts')
    # Hebeöse
    lz([(.2, -.06), (.15, .04), (.1, .1), (.075, .13)], blk, XA, YA, ZA + R - .02, 32, name='eye_boss')
    ring(XA, YA, ZA + R + .215, .105, .045, blk, 48, 'x', 'lifting_eye')
    # Lochblech und Messingschild auf dem Ständer
    lx_part([(R + .006, -.12), (R + .006, .12)], 118, 136, m_plain('perf', (.03, .03, .03), .5, .5), XA, YA, ZA, 6, name='alt_plate')
    phi = math.radians(24)
    placed(Matrix.Translation((XA, YA - (R + .016) * math.cos(phi), ZA + (R + .016) * math.sin(phi))) @ Matrix.Rotation(-phi, 4, 'X'), nameplate, NP_ALT)


def oil_gauges():
    """Vier kleine Messingmanometer der Lageröle auf der Bedienseite des Alternators, dazu das Rohrgeländer mit
    Thermometern und die Kupferleitungen zu den Lagern und zum Ständer (Kühlwasser).
    Nach den Fotos: Manometer, Geländer, Thermometer. Angenommen: Verlauf der Kupferleitungen."""
    blk, br, cu = m_castblack(), m_brass(.2), m_copper(.5)
    y = BY0 + .16
    xs = (-1.72, -1.59, -1.36, -1.23)
    for x in xs:
        lz([(.013, 0), (.013, .26), (.024, .265), (.024, .3), (.016, .305), (.016, .34), (.022, .345), (.022, .375), (.012, .38), (.012, .42)], br, x, y, BZ, 12, name='og_stem')
        small_gauge(x, y, BZ + .475, .055)
    pipe([(-1.475, y, BZ), (-1.475, y, ZA + .12)], .028, blk, name='og_post')
    # waagrechtes Rohr entlang des Alternators auf einem Ständer, darauf zwei Thermometer
    pipe([(-1.475, y, ZA - .02), (-2.95, y, ZA - .02), (-2.95, y, BZ)], .028, blk, .08, 'rail')
    lz([(.05, -.03), (.05, .03)], blk, -2.95, y, ZA - .02, 16, name='rail_tee')
    for x in (-2.95, -2.62):
        lz([(.013, 0), (.013, .06), (.019, .065), (.019, .33), (.013, .34), (0, .34)], br, x, y, ZA + .0, 12, name='thermometer')
    # Ölleitungen aus Kupfer von den Manometern zu den beiden Alternatorlagern
    xbi, xbo = XA + .76, XA - .76
    tubes([[(xs[0], y + .013, BZ + .32), (xs[0], y + .12, BZ + .32), (xbo + .3, YA - .62, BZ + .2), (xbo, YA - .56, ZA - .45), (xbo, YA - .3, ZA - .2)],
           [(xs[1], y + .013, BZ + .32), (xs[1], y + .16, BZ + .36), (xbo + .5, YA - .6, BZ + .28), (xbo + .1, YA - .5, ZA - .5), (xbo + .1, YA - .27, ZA - .16)],
           [(xs[2], y + .013, BZ + .32), (xs[2], y + .14, BZ + .34), (xbi - .1, YA - .6, BZ + .42), (xbi - .1, YA - .5, ZA - .4), (xbi - .1, YA - .27, ZA - .16)],
           [(xs[3], y + .013, BZ + .32), (xs[3], y + .12, BZ + .3), (xbi + .1, YA - .62, BZ + .36), (xbi + .1, YA - .52, ZA - .4), (xbi + .1, YA - .27, ZA - .16)]],
          .008, cu, 'og_lines')
    # Kühlwasser zum Ständer: zwei Kupferrohre mit Messingventilen von der Sammelleitung am Fuß
    yp = BY0 - .13
    for i, x in enumerate((XA - .92, XA - .78)):
        pipe([(x, yp, .12), (x, yp, .8), (x, BY0 + .2, .8), (x, YA - .7, ZA - .78 + i * .06), (x + .6, YA - .62, ZA - .78 + i * .06)], .017, cu, .07, 'water_line')
        valve(x, yp, .52, .02, 'y')
        unions([((x, yp, .2), 'z'), ((x, yp, .72), 'z')], .017)


def piping():
    """Kühlwasser- und Ölleitungen am Fuß des Grundrahmens, Ventile am Motorende, Ölkanne.
    Nach den Fotos: schwarze Sammelleitung, zwei Messingventile am Motorende, Ölkanne. Angenommen: Kupferabzweige."""
    blk, br, cu = m_castblack(), m_brass(.25), m_copper(.6)
    yp = BY0 - .13
    pipe([(-3.3, yp, 0), (-3.3, yp, .12), (3.35, yp, .12), (3.35, yp, 0)], .038, blk, .09, 'main_pipe')
    for x in (-2.75, -.9, .6, 2.1):
        lx([(.052, -.03), (.052, .03)], blk, x, yp, .12, 16, name='pipe_joint')
    for x in (2.1, 2.3):                                      # Kupferabzweige zum Ölkühler im Tank und zum Motorlager
        pipe([(x, yp, .12), (x, yp, .74), (x, BY0 + .3, .74), (x, BY0 + .3, DECK + .02)], .017, cu, .06, 'riser')
        unions([((x, yp, .2), 'z'), ((x, yp, .66), 'z')], .017)
    valve(2.1, yp, .45, .02, 'y')
    # zwei Ventile am Motorende
    for i, x in enumerate((2.95, 3.3)):
        pipe([(x, yp, .12), (x, yp, .2)], .03, blk, name='valve_riser')
        valve(x, yp, .28, .035, 'z', br)
    pipe([(3.3, yp, .12), (3.95, yp, .12), (3.95, yp + .5, .12), (3.95, yp + .5, 0)], .045, blk, .1, 'drain')
    # dünne Ölleitungen aus Kupfer über das Deck
    pipe([(-.86, -.9, PLAT - .1), (-1.2, -.9, PLAT - .1), (-1.2, -.9, BZ + .05), (-1.75, -.9, BZ + .05), (-1.75, YA - .3, ZA - .3)], .012, cu, .05, 'oil_line')
    pipe([(1.28, .5, PLAT - .12), (1.45, .5, PLAT - .12), (1.45, .5, BZ + .05)], .012, cu, .04, 'oil_line')
    pipe([(1.28, -.7, PLAT - .14), (1.42, -.7, PLAT - .14), (1.42, -.7, BZ + .04), (1.42, -.3, BZ + .04), (1.3, -.2, H - .4), (1.25, 0, H - .27)], .012, cu, .05, 'oil_line')
    unions([((-1.0, -.9, PLAT - .1), 'x'), ((1.36, -.7, PLAT - .14), 'x')], .012)
    # Ölkanne aus Messing auf dem Deck vor dem Motor
    x, y = 1.9, -1.25
    lz([(.055, 0), (.06, .008), (.06, .1), (.05, .12), (.016, .2), (.014, .215), (0, .215)], m_brass(.15), x, y, DECK, 24, name='oilcan')
    tubes([[(x, y, DECK + .2), (x - .03, y - .01, DECK + .27), (x - .13, y - .03, DECK + .32)]], .006, m_brass(.15), 'oilcan_spout')
    tubes([[(x + .05, y, DECK + .1), (x + .1, y, DECK + .1), (x + .1, y, DECK + .03), (x + .055, y, DECK + .03)]], .006, m_brass(.15), 'oilcan_handle', nurbs=False)


def machine():
    base()
    with grp('motor'):
        motor()
    with grp('gear'):
        gearbox()
        oil_pump()
        sight_glasses()
    with grp('gen'):
        alternator()
        oil_gauges()
    piping()
    coupling('rot1', .62, 1.1, 0, H, .15, .205, 8, .172, .025)
    lx([(.085, 0), (.085, .75)], m_steel(.3), XG1 + .05, 0, H, 24, name='shaft1')
    coupling('rot2', -1.06, -.66, YA, ZA, .1, .165, 6, .135, .021)
    lx([(.1, 0), (.085, .08), (.075, .12)], m_brass(.15), -.66, YA, ZA, 32, name='coupling_sleeve')
    for id in ('motor', 'gear', 'gen'):
        INFO[id] = dict(kind='area', box=bbox(GROUPS[id]))


# ---------------------------------------------------------------- Bedienelemente an der Säule
def lever(x, y, z, ang):
    """Hebel des Anlassers: Drehpunkt (x, z) auf dem Deckel bei y, ang in Grad über der Waagrechten."""
    a = math.radians(ang)
    L = .09
    box(x - .014, x + L, y - .024, y - .015, z - .01, z + .01, m_steel(.3), .003, rot=(0, -a, 0), piv=(x, y - .02, z), name='lever')
    kx, kz = x + L * math.cos(a), z + L * math.sin(a)
    ly([(.0085, 0), (.0085, .03), (.016, .037), (.02, .052), (.017, .066), (.008, .072), (0, .073)], m_bakelite(), kx, y - .022, kz, 24, name='lever_knob')
    ly([(.022, 0), (.022, .014), (.013, .018), (0, .018)], m_brass(-.2), x, y - .015, z, 24, name='lever_hub')


def starter(id, x, z, y, label):
    """Anlasser im Gusskasten: Deckel mit vier Schrauben, vorn der Hebel (unten FRÅN, oben TILL), darüber das Schild.
    Angenommen (kein Foto); Zustand 0 = aus, 1 = ein."""
    w, h, d = .19, .24, .1
    blk = m_enamel()
    with grp(id):
        box(x - w / 2, x + w / 2, y - d, y, z - h / 2, z + h / 2, blk, .014, name='starter_case')
        box(x - w / 2 + .011, x + w / 2 - .011, y - d - .012, y - d + .002, z - h / 2 + .011, z + h / 2 - .011, blk, .006, name='starter_lid')
        yl = y - d - .012
        hexbolts([((x + sx * (w / 2 - .024), yl, z + sz * (h / 2 - .024)), (0, -1, 0)) for sx in (-1, 1) for sz in (-1, 1)], .0065, .005, m_steel(.4), 'starter_screws')
        for sz in (-1, 1):                                    # Befestigungslaschen
            box(x - .03, x + .03, y - .012, y, z + sz * (h / 2 + .012) - .016, z + sz * (h / 2 + .012) + .016, blk, .004, name='starter_lug')
        hx = x - .04
        wt = m_white()
        for txt, dz in (('TILL', .093), ('FRÅN', -.093)):
            sv(text3d(txt, hx + .05, yl - .0003, z + dz, .0135, wt, .0004, name='starter_mark'), hx + .015, hx + .085, yl - .0003, z + dz - .012, z + dz + .012)
        # Messingbogen hinter dem Hebel
        tubes([[(hx + .07 * math.cos(math.radians(a)), yl - .003, z + .07 * math.sin(math.radians(a))) for a in range(-48, 49, 8)]], .003, m_brass(.3), 'starter_arc', nurbs=False)
        for k, ang in ((0, -30), (1, 30)):
            with tag(id, k):
                lever(hx, yl, z, ang)
        # Schild über dem Kasten
        zl = z + h / 2 + .05
        box(x - .104, x + .104, y - .004, y, zl - .018, zl + .018, m_enamel(), .0015, name='starter_plate')
        fit_text(sv(text3d(label, x, y - .0045, zl, .0235, wt, .0005, name='starter_label'), x - .104, x + .104, y - .0045, zl - .018, zl + .018, .192), .192)
    INFO[id] = dict(kind='switch', n=2, box=bbox(GROUPS[id]))


def gauge(id, x, z, y, label, R=.08):
    """Rundes Messingmanometer 0 bis 60 psi ohne Zeiger; den Zeiger zeichnet der Browser.
    Skala über 270 Grad, Null unten links."""
    br, ink = m_brass(-.2), m_ink()
    with grp(id):
        ly([(R * .6, -.002), (R, 0), (R, .04), (R * 1.07, .043), (R * 1.1, .052), (R * 1.07, .062), (R * .98, .066), (R * .925, .061), (R * .925, .05)], br, x, y, z, 64, name='gauge_case')
        yd = y - .04
        disc_xz(x, yd, z, R * .93, m_dial(), 64, name='gauge_dial')
        v, f = [], []
        rt = R * .86
        for i in range(61):                                   # Teilstriche: je psi, länger bei 5 und 10
            a = math.radians(225 - 270 * i / 60)
            ln, wd = (R * .15, R * .022) if i % 10 == 0 else (R * .1, R * .013) if i % 5 == 0 else (R * .06, R * .009)
            c, s = math.cos(a), math.sin(a)
            b0 = len(v)
            for rr, ww in ((rt - ln, -wd), (rt - ln, wd), (rt, wd), (rt, -wd)):
                v.append((rr * c - ww * s, 0, rr * s + ww * c))
            f.append((b0, b0 + 1, b0 + 2, b0 + 3))
        mesh('gauge_ticks', v, f, ink, (x, yd - .0004, z), False)
        tubes([[(x + (rt + R * .012) * math.cos(math.radians(a)), yd - .0004, z + (rt + R * .012) * math.sin(math.radians(a))) for a in range(225, -46, -5)]],
              R * .006, ink, 'gauge_arc', res=1, nurbs=False)
        for i in range(7):
            a = math.radians(225 - 45 * i)
            text3d(str(i * 10), x + R * .54 * math.cos(a), yd - .0004, z + R * .54 * math.sin(a), R * .21, ink, .0002, name='gauge_num')
        text3d('LBS PER SQ. IN.', x, yd - .0004, z - R * .7, R * .085, ink, .0002, name='gauge_unit')
        ly([(.0065, 0), (.0065, .004), (.004, .006), (0, .006)], m_plain('pivot', (.02, .02, .02), .5, .4), x, yd, z, 16, name='gauge_pivot')
        disc_xz(x, y - .058, z, R * .95, m_glass(), 64, name='glass')
        # Anschluss nach unten
        lz([(.011, 0), (.011, -.02), (.017, -.022), (.017, -.04), (.011, -.042), (.011, -.06)], br, x, y - .02, z - R + .004, 12, name='gauge_stem')
        zl = z - R - .078
        box(x - .085, x + .085, y - .004, y, zl - .015, zl + .015, m_enamel(), .0015, name='gauge_plate')
        fit_text(sv(text3d(label, x, y - .0045, zl, .0185, m_white(), .0005, name='gauge_label'), x - .085, x + .085, y - .0045, zl - .015, zl + .015, .155), .155)
    piv = (x, yd - .008, z)
    L = R * .7
    tip = lambda a: (x + L * math.cos(math.radians(a)), yd - .008, z + L * math.sin(math.radians(a)))
    GROUPS[id] = [o for o in GROUPS[id] if o.name.startswith(('gauge_case', 'glass'))]
    INFO[id] = dict(kind='gauge', pivot=piv, tip0=tip(225), tip1=tip(-45), box=bbox(GROUPS[id]), min=0, max=60)


def bell(x, z, y):
    """Alarmglocke: Messingschale auf schwarzem Sockel mit Klöppel."""
    with grp('bell'):
        box(x - .06, x + .06, y - .05, y, z - .14, z + .07, m_enamel(), .012, name='bell_base')
        ly([(.1, 0), (.1, .01), (.094, .03), (.075, .052), (.04, .066), (.012, .07), (.012, .08), (0, .08)], m_brass(-.15), x, y - .05, z, 48, name='bell_gong')
        ly([(.012, 0), (.012, .02), (0, .02)], m_steel(.3), x - .112, y - .06, z - .03, 12, name='bell_clapper')
        tubes([[(x - .112, y - .07, z - .03), (x - .112, y - .07, z - .09), (x - .04, y - .05, z - .11)]], .004, m_steel(.3), 'bell_arm', nurbs=False)
    INFO['bell'] = dict(kind='area', box=bbox(GROUPS['bell']))


def plane_box(objs, eye, cy):
    """Rechteck (x0, z0, x1, z1) in der Ebene y = cy, das die Objekte vom Punkt eye aus gesehen bedecken."""
    x0 = z0 = 1e9
    x1 = z1 = -1e9
    for o in objs:
        for p in lib.corners(*bbox([o])):
            t = (cy - eye.y) / (p[1] - eye.y)
            x, z = eye.x + t * (p[0] - eye.x), eye.z + t * (p[2] - eye.z)
            x0, x1, z0, z1 = min(x0, x), max(x1, x), min(z0, z), max(z1, z)
    return x0, z0, x1, z1


def control_column():
    """Runde weiße Hallenstütze im Vordergrund mit angeschellter Marmortafel: zwei Manometer, vier Anlasser, darüber
    die Alarmglocke. Die Tafel wird zuerst mit Blick nach -y gebaut und dann um die Hochachse zur Kamera gedreht,
    damit sie genau parallel zur Bildebene steht (Zifferblätter bleiben Kreise).
    Die Stütze gibt es im Saal, die Instrumententafel daran ist angenommen."""
    before = set(lib.S.objects)
    cx, cy = COLX, COLY
    blk, wp = m_enamel(), m_whitepaint()
    yc, rc = cy + .22, .16                                    # Achse und Halbmesser der Stütze
    lz([(rc + .05, 0), (rc + .05, .1), (rc + .02, .16), (rc, .2), (rc, HT - .3), (rc + .03, HT - .26), (rc + .1, HT - .2), (rc + .1, HT)], wp, cx, yc, 0, 48, name='column')
    # Tafel im Winkelrahmen, mit zwei Schellen an der Stütze
    z0, z1, hw = .8, 1.96, .255
    box(cx - hw, cx + hw, cy, cy + .03, z0, z1, m_panel(), .003, name='board')
    for a, b, c, d in ((-hw - .012, hw + .012, z1, z1 + .03), (-hw - .012, hw + .012, z0 - .03, z0), (-hw - .012, -hw, z0, z1), (hw, hw + .012, z0, z1)):
        box(cx + a, cx + b, cy - .006, cy + .042, c, d, blk, .003, name='board_frame')
    hexbolts([((cx + sx * (hw - .022), cy, z), (0, -1, 0)) for sx in (-1, 1) for z in (z0 + .03, 1.57, z1 - .03)], .008, .006, m_brass(.3), 'board_bolts')
    for z in (z0 + .12, z1 - .12):
        box(cx - hw, cx + hw, cy + .03, cy + .07, z - .025, z + .025, blk, .004, name='board_rail')
        ring(cx, yc, z, rc + .008, .012, blk, 48, 'z', 'column_clamp')
    # Manometer
    zg = 1.745
    gauge('poil', cx - .115, zg, cy, 'OLJETRYCK')
    gauge('pwat', cx + .115, zg, cy, 'KYLVATTEN')
    cu = m_copper(.35)
    xe = .236
    for s in (-1, 1):                                         # Messleitungen aus Kupfer am Tafelrand hinab und an der Stütze zum Boden
        gx = cx + s * .115
        pipe([(gx, cy - .02, zg - .125), (gx, cy - .02, zg - .137), (cx + s * xe, cy - .02, zg - .137), (cx + s * xe, cy - .02, zg - .2),
              (cx + s * xe, cy - .007, zg - .24), (cx + s * xe, cy - .007, z0 + .02), (cx + s * xe, cy - .007, z0 - .06), (cx + s * .07, yc - rc - .008, z0 - .16),
              (cx + s * .07, yc - rc - .008, 0)], .0055, cu, .014, 'gauge_line')
        boxes([((cx + s * xe, cy - .009, z), (.014, .003, .008), None) for z in (.9, 1.2, 1.45)], m_brass(.4), 'line_clamps')
    # Anlasser
    za, zb = 1.365, 1.0
    starter('sw_wat', cx - .12, za, cy, 'KYLVATTENPUMP')
    starter('sw_circ', cx + .12, za, cy, 'CIRKULATIONSPUMPAR')
    starter('sw_oil', cx - .12, zb, cy, 'HJÄLPOLJEPUMP')
    starter('sw_air', cx + .12, zb, cy, 'FLÄKT')
    pipe([(cx, yc - rc - .012, 0), (cx, yc - rc - .012, z0 - .14), (cx, cy - .014, z0 - .04), (cx, cy - .014, za + .05)], .011, blk, .03, 'conduit')
    for z in (za, zb):
        pipe([(cx - .03, cy - .014, z - .07), (cx + .03, cy - .014, z - .07)], .011, blk, name='conduit_tee')
    # Alarmglocke auf einer Konsole über der Tafel
    box(cx - .085, cx + .085, cy, cy + .05, z1 + .06, z1 + .36, blk, .006, name='bell_bracket')
    ring(cx, yc, z1 + .21, rc + .008, .012, blk, 48, 'z', 'column_clamp')
    pipe([(cx + .05, yc - rc - .012, HT - .3), (cx + .05, yc - rc - .012, z1 + .42), (cx + .05, cy - .012, z1 + .34), (cx + .05, cy - .012, z1 + .3)], .011, blk, .03, 'conduit_bell')
    bell(cx, z1 + .19, cy)
    # zur Kamera drehen und die Lage für INFO neu bestimmen. Als Rahmen dient das Rechteck in der Tafelebene, das die
    # Teile vom Auge aus gesehen bedecken; weil die Tafel parallel zur Bildebene steht, ist das im Bild der enge Rahmen.
    M = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.radians(CAM['yaw']), 4, 'Z') @ Matrix.Translation((-cx, -cy, 0))
    ids = ('sw_wat', 'sw_circ', 'sw_oil', 'sw_air', 'poil', 'pwat', 'bell')
    eye = M.inverted() @ Vector(CAM['loc'])
    local = {id: plane_box(GROUPS[id], eye, cy) for id in ids}
    xform([o for o in lib.S.objects if o not in before], M)
    bpy.context.view_layer.update()
    for id in ids:
        x0, z0, x1, z1 = local[id]
        INFO[id]['box'] = (tuple(M @ Vector((x0, cy, z0))), tuple(M @ Vector((x1, cy, z1))))
    for id in ('poil', 'pwat'):
        for k in ('pivot', 'tip0', 'tip1'):
            INFO[id][k] = tuple(M @ Vector(INFO[id][k]))


# ---------------------------------------------------------------- Flüssigkeitswiderstände
def level_scale(id, x, y, z0):
    """Standanzeige: weißer Streifen mit Teilung 0 bis 100 cm und Schlitz, ohne Zeiger."""
    wt, ink = m_dial(), m_ink()
    with grp(id):
        box(x - .165, x + .165, y - .012, y, z0 - .1, z0 + 1.1, m_enamel(), .004, name='scale_frame')
        box(x - .15, x + .15, y - .015, y - .011, z0 - .085, z0 + 1.085, wt, .001, name='scale_strip')
        box(x - .014, x + .014, y - .0158, y - .0148, z0 - .02, z0 + 1.02, m_void(), 0, name='scale_slot')
        v, f = [], []
        for i in range(21):
            z = z0 + i * .05
            ln = .075 if i % 2 == 0 else .04
            b0 = len(v)
            v += [(x + .024, y - .0155, z - .005), (x + .024 + ln, y - .0155, z - .005), (x + .024 + ln, y - .0155, z + .005), (x + .024, y - .0155, z + .005)]
            f.append((b0, b0 + 1, b0 + 2, b0 + 3))
        mesh('scale_ticks', v, f, ink, smooth=False)
        for i in range(0, 11, 2):
            text3d(str(i * 10), x - .024, y - .0155, z0 + i * .1, .062, ink, .0003, align='RIGHT', name='scale_num')
        for sz in (-1, 1):
            boxes([((x, y - .017, z0 + .5 + sz * .56), (.03, .004, .012), None)], m_brass(.3), 'scale_clip')
    INFO[id] = dict(kind='level', a=(x, y - .018, z0), b=(x, y - .018, z0 + 1.0), box=bbox(GROUPS[id]))


def rheostat(x, y, label, level_id=None):
    """Flüssigkeitswiderstand: genieteter Blechbehälter mit Elektrodenkasten, Umwälzpumpe, Kupferrohren und den
    Abgängen von den Kupferschienen. y = Vorderseite. Aussehen und Standort sind angenommen (kein Foto)."""
    blk, cu, br = m_castblack(), m_copper(.55), m_brass(.25)
    w, d, h = 1.0, .85, 1.85
    box(x - w / 2, x + w / 2, y, y + d, .14, h, blk, .012, name='rheo_tank')
    for sx in (-1, 1):
        box(x + sx * (w / 2 - .06) - .05, x + sx * (w / 2 - .06) + .05, y + .02, y + d - .02, 0, .14, blk, .008, name='rheo_foot')
    for z in (.16, h - .04, 1.0):                             # Winkelrahmen und Nietreihen
        box(x - w / 2 - .018, x + w / 2 + .018, y - .018, y + d + .018, z - .03, z + .03, blk, .006, name='rheo_angle')
    items = [((x - w / 2 + .05 + i * (w - .1) / 13, y - .018, z), (0, -1, 0)) for i in range(14) for z in (.16, 1.0, h - .04)]
    items += [((x + sx * (w / 2 - .03), y, .3 + i * .1), (0, -1, 0)) for i in range(15) for sx in (-1, 1)]
    hexbolts(items, .011, .007, blk, 'rheo_rivets')
    # Elektrodenkasten mit Isolatoren; von den drei Schienen kommen Kupferstangen herab
    box(x - w / 2 + .1, x + w / 2 - .1, y + .1, y + d - .1, h, h + .3, blk, .015, name='rheo_head')
    for i in range(3):
        xi = x - .25 + i * .25
        insulator(xi, y + .3, h + .3, 'z', .05, .15)
        pipe([(xi, BUSY - .004, BUSZ[i]), (xi, y + .3, BUSZ[i]), (xi, y + .3, h + .44)], .012, cu, .07, 'rheo_dropper')
        boxes([((xi, BUSY - .006, BUSZ[i]), (.03, .004, .03), None)], cu, 'rheo_clamp')
    # Umwälzpumpe mit Motor vor dem Behälter, Kupferrohr im Bogen nach oben
    px = x + .2
    lx([(.05, 0), (.11, 0), (.13, .03), (.13, .22), (.11, .25), (.05, .25)], blk, px, y - .22, .2, 24, name='rheo_pump')
    box(px - .02, px + .27, y - .32, y - .12, 0, .08, blk, .008, name='rheo_pumpfoot')
    lx([(.09, 0), (.09, .1), (.04, .12)], blk, px - .12, y - .22, .2, 20, name='rheo_volute')
    pipe([(px - .07, y - .22, .28), (px - .07, y - .22, .5), (px - .07, y - .12, .62), (px - .07, y - .08, 1.55), (px - .07, y - .08, h + .12), (px - .07, y + .14, h + .12)], .028, cu, .07, 'rheo_pipe')
    valve(px - .07, y - .08, 1.2, .028, 'y', br)
    unions([((px - .07, y - .08, .8), 'z'), ((px - .07, y - .08, 1.6), 'z')], .028)
    pipe([(px - .12, y - .22, .2), (px - .3, y - .22, .2), (px - .3, y - .04, .2)], .028, cu, .05, 'rheo_pipe')
    # Kühlwasserabzweig von der Kupferleitung am Boden
    pipe([(x + .42, y - .42, .1), (x + .42, y - .42, .42), (x + .42, y - .02, .42)], .02, cu, .05, 'rheo_water')
    valve(x + .42, y - .42, .28, .018, 'y', br)
    # Schild
    zl = 1.72
    box(x - .45, x + .05, y - .024, y - .018, zl - .07, zl + .07, m_enamel(), .003, name='rheo_plate')
    fit_text(sv(text3d(label, x - .2, y - .0255, zl, .08, m_white(), .001, name='rheo_label'), x - .45, x + .05, y - .0255, zl - .07, zl + .07, .44), .44)
    if level_id:
        level_scale(level_id, x - .24, y - .018, .5)


def rheostats():
    """Drei Flüssigkeitswiderstände links hinter dem Maschinensatz: Anlass-, Kompensations- und Reservewiderstand."""
    y = 2.35
    rheostat(-6.5, y, 'START', 'tank1')
    rheostat(-7.8, y, 'KOMP.', 'tank2')
    rheostat(-9.1, y, 'RESERV')
    cu = m_copper(.6)
    # Kühlwasserleitung aus Kupfer vom Maschinensatz am Boden entlang zu den Behältern
    pipe([(-3.3, BY0 - .13, .12), (-5.3, BY0 - .13, .1), (-5.3, y - .42, .1), (-9.8, y - .42, .1), (-9.8, y - .42, 0)], .026, cu, .12, 'water_main')
    unions([((-5.3, .2, .1), 'y'), ((-5.8, y - .42, .1), 'x'), ((-7.2, y - .42, .1), 'x'), ((-8.5, y - .42, .1), 'x')], .026)
    boxes([((-5.3, yy, .04), (.04, .02, .045), None) for yy in (-.9, .6, 1.6)] + [((xx, y - .42, .04), (.02, .04, .045), None) for xx in (-5.6, -6.9, -8.2, -9.5)],
          m_castblack(), 'pipe_saddles')


def busbars():
    """Drei blanke Kupferschienen des Läuferkreises: hinter dem Motor aus dem Boden, an der Trennwand und über dem
    Gitter entlang zu den Flüssigkeitswiderständen, auf Porzellanstützern. Angenommen (kein Foto)."""
    cu, blk = m_copper(.5), m_enamel()
    x0, x1 = -9.75, 2.5
    for j, z in enumerate(BUSZ):
        box(x0, x1 - j * .14, BUSY - .004, BUSY + .004, z - .026, z + .026, cu, .002, name='busbar')
        box(x1 - j * .14 - .026, x1 - j * .14 + .026, BUSY - .004, BUSY + .004, 0, z + .026, cu, .002, name='busbar_riser')
    # Stützer: an der Wand auf Konsolen, über dem Gitter und hinter den Behältern auf Pfosten
    for x in (-9.7, -8.45, -7.15, -5.75, -4.6, -3.55, -2.5, -1.45, -.55, .5, 1.5):
        if x < -.4:
            box(x - .03, x + .03, BUSY + .1, BUSY + .16, 0 if x < -4.8 else 2.3, BUSZ[2] + .12, blk, .006, name='bus_post')
        else:
            box(x - .03, x + .03, BUSY + .1, 3.2, BUSZ[0] - .1, BUSZ[2] + .1, blk, .006, name='bus_bracket')
        for z in BUSZ:
            insulator(x, BUSY + .1, z, 'y', .034, .094)
            boxes([((x, BUSY - .006, z), (.022, .004, .034), None)], m_brass(.35), 'bus_clamp')


# ---------------------------------------------------------------- Saal
def wall_run(L, wins, w, z0, z1, strength, cols=3, rows=5, th=.5, dado=1.5):
    """Außenwand in lokalen Koordinaten: Innenseite bei y = 0 (Blick nach -y), längs x von 0 bis L. Die Sprossenfenster
    sitzen tief in der Laibung, die Scheiben leuchten als Himmel. Unten ein Sockel aus ockergelben Fliesen."""
    wall, wp = m_oldplaster(), m_whitepaint()
    box(0, L, 0, th, 0, dado, m_tiles(), 0, name='dado')
    box(0, L, -.012, 0, dado - .035, dado, m_plain('dadocap', (.2, .1, .03), 0, .25, .4), .004, name='dado_cap')
    box(0, L, 0, th, dado, z0, wall, 0, name='wall_low')
    box(0, L, 0, th, z1, HT, wall, 0, name='wall_high')
    edges = [0] + [q for c in wins for q in (c - w / 2, c + w / 2)] + [L]
    for a, b in zip(edges[::2], edges[1::2]):
        box(a, b, 0, th, z0, z1, wall, 0, name='wall_pier')
    sky = emitter('sky%.2f' % strength, (.86, .93, 1.0), strength)
    yg = th - .12
    for c in wins:
        box(c - w / 2, c + w / 2, yg, yg + .004, z0, z1, sky, 0, name='win')
        for i in range(cols + 1):
            x = c - w / 2 + w * i / cols
            box(x - .028, x + .028, yg - .055, yg, z0, z1, wp, 0, name='bar')
        for j in range(rows + 1):
            z = z0 + (z1 - z0) * j / rows
            box(c - w / 2, c + w / 2, yg - .055, yg, z - .028, z + .028, wp, 0, name='bar')
        box(c - w / 2, c + w / 2, -.03, yg, z0 - .04, z0 + .012, m_plain('sill', (.5, .49, .46), 0, .5), .006, name='sill')


def sunbeam(wx, w, z0, z1, energy, cols=3, rows=5):
    """Sonne durch ein Fenster der Wand hinter der Kamera: fast paralleles Licht in Fenstergröße; davor wirft ein nur
    im Schatten wirksames Sprossenkreuz die Fensterteilung auf den Boden."""
    az, el = math.radians(SUN_AZ), math.radians(SUN_EL)
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), -math.sin(el)))
    ex = Vector((d.y, -d.x, 0)).normalized()
    ez = ex.cross(d)
    c = Vector((wx, -17.0, (z0 + z1) / 2)) + d * 1.2
    sx, sy = w * math.cos(az), (z1 - z0) * math.cos(el)
    area(tuple(c), tuple(c + d), sx, sy, energy, (1.0, .9, .74), 'sun', 2.0)
    M = Matrix.Translation(c + d * .3) @ Matrix((ex, d, ez)).transposed().to_4x4()
    m = m_plain('gobo', (0, 0, 0), 0, 1.0)
    bars = [((-sx / 2 + sx * i / cols, 0, 0), (.03, .01, sy / 2), None) for i in range(cols + 1)]
    bars += [((0, 0, -sy / 2 + sy * j / rows), (sx / 2, .01, .03), None) for j in range(rows + 1)]
    o = boxes(bars, m, 'gobo')
    o.matrix_world = M
    o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False


def window(w, z0, z1, strength, cols=3, rows=5, tint=(.86, .93, 1.0)):
    """Sprossenfenster um x = 0 an einer Wand bei y = 0, Blick nach -y. Die Scheibe leuchtet als Himmel."""
    wp = m_whitepaint()
    box(-w / 2, w / 2, -.006, -.002, z0, z1, emitter('sky%.1f%.2f' % (strength, tint[2]), tint, strength), 0, name='win')
    for i in range(cols + 1):
        x = -w / 2 + w * i / cols
        box(x - .028, x + .028, -.06, -.006, z0, z1, wp, 0, name='bar')
    for j in range(rows + 1):
        z = z0 + (z1 - z0) * j / rows
        box(-w / 2 - .028, w / 2 + .028, -.06, -.006, z - .028, z + .028, wp, 0, name='bar')
    box(-w / 2 - .1, w / 2 + .1, -.12, 0, z0 - .08, z0 - .028, wp, .01, name='sill')


def pendant(x, y, z, energy, target=None):
    """Hängelampe mit Emailleschirm und warmem Glühlicht; der Lichtkegel zielt auf target. Angenommen."""
    pipe([(x, y, HT - .2), (x, y, z + .15)], .009, m_enamel(), name='lamp_rod')
    lz([(.03, .16), (.05, .14), (.09, .08), (.2, 0), (.207, -.008)], m_plain('shade', (.75, .76, .72), 0, .3, .3), x, y, z, 32, name='lamp_shade')
    lz([(0, -.04), (.035, -.025), (.045, .01), (.03, .06), (0, .08)], emitter('bulb', (1.0, .74, .45), 25.0), x, y, z, 16, name='lamp_bulb')
    if energy:
        spot((x, y, z - .06), target or (x, y, 0), energy, (1.0, .74, .47), 120, .5, .05, 'lamp_light')


def hall_room():
    """Saal: Steinplattenboden, alter Putz mit tiefen Fensterlaibungen und Fliesensockel, weißes Stahldach mit Trägern,
    weiße Trennwand mit Fensterband. Nach den Fotos: Baustoffe und Farben. Angenommen: Maße und Fensterteilung."""
    W0, W1, Y0, Y1 = -15.0, 16.0, -17.0, 9.0
    wall, wp = wall_mat(), m_whitepaint()
    box(W0, W1, Y0, Y1, -.3, 0, m_hallfloor(), 0, name='floor')
    box(W0, W1, Y0, Y1, HT, HT + .3, wp, 0, name='ceil')
    T, R = Matrix.Translation, lambda a: Matrix.Rotation(math.radians(a), 4, 'Z')
    z0, z1 = 1.7, 5.4
    # Wand hinter der Kamera, linke und rechte Längswand, Rückwand
    placed(T((W1, Y0, 0)) @ R(180), wall_run, W1 - W0, [W1 - (W0 + 2.2 + i * 3.4) for i in range(9)][::-1], 2.0, z0, z1, 1.7)
    placed(T((W0, Y0, 0)) @ R(90), wall_run, Y1 - Y0, [2.4 + i * 3.6 for i in range(7)], 2.0, z0, z1, 2.0)
    placed(T((W1, Y1, 0)) @ R(-90), wall_run, Y1 - Y0, [2.0 + i * 3.6 for i in range(7)], 2.0, z0, z1, 1.3)
    placed(T((W0, Y1, 0)), wall_run, W1 - W0, [2.0 + i * 3.1 for i in range(5)], 2.0, 2.7, 6.2, 2.6, 3, 6)
    for wx in (W0 + 2.2, W0 + 5.6, W0 + 9.0):                 # Sonne durch drei Fenster hinter der Kamera
        sunbeam(wx, 2.0, z0, z1, 380)
    # Riffelblech über den Kanälen rund um den Grundrahmen
    box(BX0 - 1.25, BX1 + 1.25, BY0 - 1.25, BY1 + 1.25, 0, .006, m_checker(), .002, name='checker_plate')
    # Dachträger und Pfetten
    for i in range(6):
        x = W0 + 2.6 + i * 5.2
        box(x - .09, x + .09, Y0, Y1, HT - .62, HT, wp, 0, name='girder')
        box(x - .17, x + .17, Y0, Y1, HT - .66, HT - .62, wp, .006, name='girder_flange')
    for j in range(20):
        y = Y0 + .65 + j * 1.3
        box(W0, W1, y - .045, y + .045, HT - .2, HT, wp, 0, name='purlin')
    # Trennwand hinter Motor und Getriebe mit Fensterband zum Nachbarraum
    box(-.35, W1, 3.2, 3.55, 0, HT, wall, 0, name='partition')
    box(-.5, -.1, 3.12, 3.63, 0, HT, wall, .01, name='pier')
    for i in range(4):
        placed(T((1.6 + i * 3.0, 3.2, 0)), window, 2.4, 4.5, 6.1, .9, 4, 3, (1.0, .97, .88))
    box(-.1, W1, 3.14, 3.2, 0, .14, m_plain('skirting', (.16, .16, .15), 0, .5), .005, name='skirting')
    # Hängelampen: warmes Glühlicht auf Alternator, Getriebe und Motor, dazu Lampen im Hintergrund
    pendant(-2.9, -2.6, 4.25, 1000, (XA + .2, YA - .2, 1.4))
    pendant(.1, -2.7, 4.25, 1000, (.1, -.3, 1.4))
    pendant(3.0, -2.6, 4.25, 1000, (XM0 + LM, -.3, 1.4))
    for x, y in ((-7.0, 5.5), (-2.0, 7.0), (-9.5, -3.0), (8.0, -3.5)):
        pendant(x, y, 5.0, 300)


def tool_board():
    """Werkzeugtafel an der Trennwand neben dem Motorende: Holztafel mit großen Schraubenschlüsseln (nach den Fotos)."""
    x0, x1, z0, z1, y = 3.5, 4.65, .8, 2.7, 3.2
    box(x0, x1, y - .035, y, z0, z1, m_wood(), .004, name='toolboard')
    for a, b, c, d in ((x0, x1, z1 - .03, z1 + .02), (x0, x1, z0 - .02, z0 + .03), (x0 - .02, x0 + .03, z0, z1), (x1 - .03, x1 + .02, z0, z1)):
        box(a, b, y - .05, y, c, d, m_wood(), .004, name='toolboard_frame')
    st = m_plain('wrench', (.06, .06, .062), .9, .42)
    random.seed(7)
    z = z1 - .14
    while z > z0 + .3:                                        # waagrechte Maulschlüssel, nach unten kleiner
        L = random.uniform(.45, .8) * (.6 + .4 * (z - z0) / (z1 - z0))
        xs = x0 + .32 + random.uniform(0, .08)
        hw = .014 + L * .02
        box(xs, xs + L, y - .055, y - .04, z - hw, z + hw, st, .004, name='wrench')
        ly([(hw * 2.6, 0), (hw * 2.6, .016), (hw * 1.2, .016), (hw * 1.2, 0)], st, xs + L, y - .04, z, 6, name='wrench_head')
        ly([(hw * 2.2, 0), (hw * 2.2, .016), (hw * 1.1, .016), (hw * 1.1, 0)], st, xs, y - .04, z, 6, name='wrench_head')
        z -= hw * 5.5 + .035
    for i, (L, hw) in enumerate(((1.25, .04), (1.0, .032))):  # zwei lange senkrechte Schlüssel links
        xs = x0 + .09 + i * .12
        box(xs - hw, xs + hw, y - .055, y - .04, z1 - .2 - L, z1 - .2, st, .004, name='wrench')
        ly([(hw * 2.4, 0), (hw * 2.4, .016), (hw * 1.2, .016), (hw * 1.2, 0)], st, xs, y - .04, z1 - .2, 6, name='wrench_head')


def mesh_panel(w, h):
    """Gitterfeld in der lokalen xz-Ebene: Winkelrahmen und Drahtgeflecht."""
    blk = m_enamel()
    mesh('cage_mesh', [(0, 0, .1), (w, 0, .1), (w, 0, h), (0, 0, h)], [(0, 1, 2, 3)], m_mesh(), smooth=False)
    for a, b, c, d in ((0, w, .08, .12), (0, w, h - .04, h), (0, .04, 0, h), (w - .04, w, 0, h)):
        box(a, b, -.02, .02, c, d, blk, .004, name='cage_frame')


def cage():
    """Schutzgitter hinter dem Alternator, dahinter das Hochfrequenzgestell mit Kupferrohren und liegender Trommel.
    Nach den Fotos: Gitter, gelbes Schild, Kupferrohre, schwarze Trommel, weiße Leiter. Angenommen: Aufbau des
    Gestells und der Wortlaut des Schilds."""
    T, R = Matrix.Translation, lambda a: Matrix.Rotation(math.radians(a), 4, 'Z')
    x0, x1, y0, y1, h = -4.75, -.55, 2.95, 5.9, 2.35
    n = 4
    for i in range(n):
        placed(T((x0 + i * (x1 - x0) / n, y0, 0)), mesh_panel, (x1 - x0) / n, h)
    for i in range(2):
        placed(T((x0, y0 + i * (y1 - y0) / 2, 0)) @ R(90), mesh_panel, (y1 - y0) / 2, h)
    # Warnschild
    box(-2.15, -1.45, y0 - .03, y0 - .022, 1.86, 2.28, m_plain('signyellow', (.85, .62, .03), 0, .45), .003, name='sign')
    for txt, z, s in (('LIVSFARLIG', 2.19, .1), ('LEDNING', 2.06, .075), ('VIDRÖR EJ', 1.94, .075)):
        sv(text3d(txt, -1.8, y0 - .031, z, s, m_ink(), .0006, name='sign_text'), -2.15, -1.45, y0 - .031, 1.86, 2.28, .64)
    # Gestell
    blk, cu = m_enamel(), m_copper(.45)
    fr = []
    for x in (-4.3, -3.0, -1.7):
        for y in (3.6, 5.2):
            fr.append([(x, y, 0), (x, y, 3.3)])
    for z in (1.1, 2.2, 3.3):
        fr += [[(-4.3, 3.6, z), (-1.7, 3.6, z)], [(-4.3, 5.2, z), (-1.7, 5.2, z)], [(-4.3, 3.6, z), (-4.3, 5.2, z)], [(-1.7, 3.6, z), (-1.7, 5.2, z)], [(-3.0, 3.6, z), (-3.0, 5.2, z)]]
    tubes(fr, .04, blk, 'rack', res=1, nurbs=False)
    # liegende Trommel (Hochfrequenztransformator) mit Kupferringen an den Stirnseiten
    lx([(0, 0), (.5, 0), (.56, .05), (.56, 2.0), (.5, 2.05), (0, 2.05)], m_castblack(), -4.0, 4.4, 4.45, 48, name='drum')
    for dx in (.08, 1.97):
        ring(-4.0 + dx, 4.4, 4.45, .6, .02, cu, 48, 'x', 'drum_ring')
    for x in (-3.6, -2.4):
        box(x - .05, x + .05, 3.9, 4.9, 3.3, 3.95, blk, .01, name='drum_saddle')
    # Kupferrohre
    cp = []
    for i in range(5):
        x = -4.1 + i * .55
        cp.append(fillet([(x, 3.75, 1.15), (x, 3.75, 2.0 + .12 * i), (x, 4.6, 2.0 + .12 * i), (x, 4.6, 3.9)], .12))
        cp.append(fillet([(x + .2, 5.0, 1.15), (x + .2, 5.0, 2.9), (x + .2, 3.8, 2.9), (x + .2, 3.8, 3.95)], .12))
    cp.append(fillet([(-3.9, 4.4, 5.02), (-3.9, 4.4, 5.9), (-.8, 4.4, 5.9), (-.8, 3.8, 5.9), (-.8, 3.8, 7.0)], .2))
    cp.append(fillet([(-2.2, 4.4, 5.02), (-2.2, 4.4, 5.6), (-2.2, 6.5, 5.6), (-2.2, 6.5, 7.0)], .2))
    tubes(cp, .022, cu, 'rf_copper', res=3, nurbs=False)
    # Magnetverstärker und Kondensatoren als dunkle Kästen auf den Böden
    for x, y, z, a, b, c in ((-3.9, 3.9, 0, .7, .7, .9), (-2.7, 4.0, 0, .6, .8, .8), (-3.7, 4.3, 1.13, .5, .6, .5), (-2.5, 4.2, 1.13, .7, .5, .6), (-3.6, 4.0, 2.23, .5, .5, .45)):
        box(x, x + a, y, y + b, z, z + c, m_enamel(), .02, name='rf_box')
    # graue Schränke links hinten und weiße Leiter an der Trennwand
    for i in range(4):
        x = -13.6 + i * 1.02
        box(x, x + 1.0, 7.9, 8.6, 0, 2.1, m_cab(), .01, name='cabinet')
        box(x + .08, x + .92, 7.888, 7.9, 1.2, 1.9, m_plain('cabpanel', (.42, .45, .44), 0, .4), .004, name='cabinet_panel')
    wp = m_whitepaint()
    tubes([[(-.46, 3.07, 0), (-.46, 3.07, 6.6)], [(-.14, 3.07, 0), (-.14, 3.07, 6.6)]] + [[(-.46, 3.07, z * .3 + .3), (-.14, 3.07, z * .3 + .3)] for z in range(21)], .014, wp, 'ladder', nurbs=False)


def hoist():
    """Laufkatze auf dem Kranträger über dem Maschinensatz, Flaschenzug mit Ketten über dem Alternator (nach den Fotos)."""
    wp, blk = m_whitepaint(), m_enamel()
    box(-8.0, 9.0, YA - .08, YA + .08, HT - 1.0, HT - .64, wp, .006, name='crane_beam')
    box(-8.0, 9.0, YA - .16, YA + .16, HT - 1.03, HT - 1.0, wp, .004, name='crane_flange')
    x = XA - .1
    box(x - .2, x + .2, YA - .2, YA + .2, HT - 1.22, HT - .98, blk, .03, name='trolley')
    st = m_plain('chain', (.2, .2, .2), 1.0, .45)
    zb = 3.95
    for dy in (-.07, .07):
        chain((x, YA + dy, HT - 1.2), (x, YA + dy, zb + .2), st, name='chain_load')
    lz([(.0, -.2), (.09, -.16), (.13, 0), (.13, .2), (.09, .32), (0, .34)], blk, x, YA, zb, 24, name='hoist_block')
    tubes([[(x, YA, zb - .18), (x, YA, zb - .3), (x + .07, YA, zb - .36), (x + .07, YA, zb - .44), (x, YA, zb - .5), (x - .06, YA, zb - .44)]], .022, m_boltsteel(), 'hook')
    for dy, z1 in ((.22, 3.3), (.3, 3.5)):                    # Handkette
        chain((x - .1, YA + dy, HT - 1.2), (x - .1, YA + dy, z1), st, .04, .0055, 'chain_hand')


# ---------------------------------------------------------------- Licht und Kamera
def lights():
    """Kühles Tageslicht kommt aus den leuchtenden Fenstern, warmes aus den Hängelampen; dazu weiche Aufhellung von
    der Fensterwand und ein Streiflicht von links hinten, damit der schwarze Maschinensatz Form zeigt."""
    w = bpy.data.worlds.new('w')
    lib.S.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = next((x for x in w.node_tree.nodes if x.type == 'BACKGROUND'), None)
    if bg:
        bg.inputs[0].default_value = (.6, .7, .9, 1)
        bg.inputs[1].default_value = .02
    area((1.0, -15.5, 5.2), (0, 0, 1.5), 16, 5, 800, (.92, .96, 1.0), 'fill', 120)
    area((-12.5, 3.0, 5.5), (-2.0, 0, 1.6), 5, 4, 2400, (.88, .94, 1.0), 'rim', 110)
    # warmes Licht auf die Bedientafel an der Säule
    q = Matrix.Rotation(math.radians(CAM['yaw']), 3, 'Z') @ Vector((-.9, -1.6, 0))
    spot((COLX + q.x, COLY + q.y, 3.3), (COLX, COLY, 1.5), 240, (1.0, .78, .55), 50, .7, .08, 'column_light')


def camera():
    c = bpy.data.cameras.new('cam')
    o = lib.link(bpy.data.objects.new('cam', c))
    c.sensor_width = 36.0
    c.lens = CAM['lens']
    c.shift_y = CAM['shift_y']
    c.clip_start, c.clip_end = .05, 200
    o.location = CAM['loc']
    o.rotation_euler = (math.pi / 2, 0, math.radians(CAM['yaw']))
    lib.S.camera = o
    return o


# ---------------------------------------------------------------- Aufbau
def build(samples=256):
    """Baut die ganze Szene neu (Saal, Licht, Kamera als S.camera) und gibt INFO mit 3D-Punkten in Weltkoordinaten zurück."""
    lib.reset(samples)
    GROUPS.clear()
    INFO.clear()
    EN.clear()
    S = lib.S
    hall_room()
    machine()
    control_column()
    rheostats()
    busbars()
    tool_board()
    cage()
    hoist()
    lights()
    camera()
    S.view_settings.exposure = -.2
    bpy.context.view_layer.update()
    return INFO


if __name__ == '__main__':
    samples = int(sys.argv[1]) if len(sys.argv) > 1 else 48
    pct = float(sys.argv[2]) if len(sys.argv) > 2 else 16
    t0 = time.time()
    info = build(samples)
    state = dict(kv.split('=') for kv in os.environ.get('HALL_STATE', '').split(',') if '=' in kv)
    lib.show({k: int(v) for k, v in state.items()}, DEF)
    S = lib.S
    S.render.resolution_x, S.render.resolution_y = round(lib.RX * pct / 100), round(lib.RY * pct / 100)
    S.render.resolution_percentage = 100
    os.makedirs(SCRATCH, exist_ok=True)
    S.render.filepath = SCRATCH + os.environ.get('HALL_OUT', 'test') + '.png'
    print('BUILD %.1f s, %d Objekte' % (time.time() - t0, len(S.objects)), flush=True)
    if os.environ.get('HALL_INFO'):
        import json
        geo = {k: dict(v, px=lib.proj_box(lib.corners(*v['box']))) for k, v in info.items()}
        for k, v in geo.items():
            for p in ('pivot', 'tip0', 'tip1', 'a', 'b'):
                if p in v:
                    v[p + '_px'] = lib.proj(*v[p])
        json.dump(geo, open(SCRATCH + 'info.json', 'w'), indent=1, default=list)
    if os.environ.get('HALL_BORDER'):                         # Ausschnitt in Bildanteilen: x0,x1,y0,y1 (y von oben)
        x0, x1, y0, y1 = [float(q) for q in os.environ['HALL_BORDER'].split(',')]
        S.render.use_border = S.render.use_crop_to_border = True
        S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = x0, x1, 1 - y1, 1 - y0
    if not os.environ.get('HALL_NORENDER'):
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER %.1f s' % (time.time() - t0), flush=True)
