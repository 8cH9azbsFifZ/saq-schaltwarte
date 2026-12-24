# SPDX-License-Identifier: GPL-3.0-or-later
"""Bauteile der Schalttafel als 3D-Modelle: Instrumente, Schilder, Schalter, Handräder, Schränke.

Jedes Bauteil trägt sich in INFO ein: 3D-Punkte, die render.py in Bildpunkte umrechnet.
Zustände eines Bedienelements (aus/ein, Stellungen eines Handrads) werden alle gebaut und markiert;
render.py blendet je Aufnahme alle bis auf einen aus."""
import hashlib
import lib
from lib import *
from spec import *

INFO = {}
W = json.load(open(TEX + 'w.json')) if os.path.exists(TEX + 'w.json') else {}
pkey = lambda lines, st='ivory': hashlib.md5(('|'.join(lines) + st).encode()).hexdigest()[:10]
rad = math.radians
RND = random.Random(1924)


class st:
    """Sammelt die im Block erzeugten Objekte und markiert sie als Zustand k von id (falls id gesetzt)."""

    def __init__(self, id=None, k=0):
        self.id, self.k = id, k

    def __enter__(self):
        self.b = set(lib.S.objects)
        return self

    def __exit__(self, *a):
        self.objs = [o for o in lib.S.objects if o not in self.b]
        if self.id:
            for o in self.objs:
                if 'ctl' not in o:
                    o['ctl'], o['st'] = self.id, self.k


def turn(objs, piv, ang, axis='X'):
    """Dreht Objekte um eine Achse durch piv (Grad)."""
    m = Matrix.Translation(piv) @ Matrix.Rotation(rad(ang), 4, axis) @ Matrix.Translation(-Vector(piv))
    for o in objs:
        o.matrix_basis = m @ o.matrix_basis


def reg(id, kind, g, **k):
    """Trägt ein Element mit dem Rahmen um seine Objekte ein."""
    lo, hi = bbox(g.objs)
    INFO[id] = dict(kind=kind, box=(lo, hi), **k)


def plate_of(c, dz=0.0, y=0.0):
    if c.get('plate'):
        label(c['plate'], c['x'] + c.get('plate_dx', 0), c['z'] - c.get('plate_dz', dz), y)


# ---------------------------------------------------------------- Werkstoffe
nickel = lambda: m_plain('nickel', (.62, .58, .52), 1.0, .24)
void = lambda: m_plain('void', (.003, .003, .003), 0, .9)
white = lambda: m_plain('white', (.82, .80, .74), 0, .5)
ivory = lambda: m_plain('ivory', (.80, .74, .58), 0, .4)


@cached
def m_wood():
    n = N('wood')
    g = n.noise(3, 6, .6, n.coords((2, 60, 60)), .6)
    n.to(n.mix(g, (.20, .10, .045), (.42, .24, .11)), 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', g, .2), .3), 'Roughness')
    n.to(n.bump(g, .15, .0006), 'Normal')
    n.set(coat=.3, coatr=.2)
    return n.m


@cached
def m_lens(col, on):
    n = N('lens%r%d' % (col, on))
    n.set(col=tuple(c * (.9 if on else .05) for c in col), rough=.10, coat=1.0, coatr=.05)
    if on:
        n.set(emit=col, es=14.0)
    return n.m


@cached
def m_paper(col=(.55, .47, .30)):
    n = N('paper%r' % (col,))
    g = n.noise(180, 2, .5, n.coords((1, 1, 60)))
    n.to(n.mix(g, col, tuple(c * .75 for c in col)), 'Base Color')
    n.set(rough=.7)
    n.to(n.bump(g, .3, .0004), 'Normal')
    return n.m


@cached
def m_medal():
    """Kupfermedaillon mit eingeprägtem Ornament."""
    n = N('medalface')
    t = n.new('TexImage')
    t.image = bpy.data.images.load(TEX + 'x_medal.png', check_existing=True)
    n.link(n.tc.outputs['UV'], t.inputs['Vector'])
    n.to(n.mix(t.outputs[0], (.70, .36, .17), (.03, .02, .015)), 'Base Color')
    n.to(n.math('SUBTRACT', 1.0, t.outputs[0]), 'Metallic')
    n.to(n.math('ADD', .32, n.math('MULTIPLY', t.outputs[0], .3)), 'Roughness')
    return n.m


@cached
def m_engraved(path, a=(.02, .015, .01), b=(.74, .52, .22)):
    """Messingschild mit erhabener Schrift auf dunklem Grund."""
    n = N('engr' + os.path.basename(path))
    t = n.new('TexImage')
    t.image = bpy.data.images.load(path, check_existing=True)
    n.link(n.tc.outputs['UV'], t.inputs['Vector'])
    n.to(n.mix(t.outputs[0], a, b), 'Base Color')
    n.to(t.outputs[0], 'Metallic')
    n.to(n.math('SUBTRACT', .6, n.math('MULTIPLY', t.outputs[0], .3)), 'Roughness')
    n.to(n.bump(t.outputs[0], .4, .0004), 'Normal')
    return n.m


# ---------------------------------------------------------------- Grundformen
def prism(prof, x0, x1, m, bev=.003, name='prism'):
    """Stab mit dem Querschnitt prof [(y, z)] zwischen x0 und x1."""
    n = len(prof)
    v = [(x0, y, z) for y, z in prof] + [(x1, y, z) for y, z in prof]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    o = mesh(name, v, f, m, ang=30)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    if bev:
        b = o.modifiers.new('b', 'BEVEL')
        b.width, b.segments, b.limit_method, b.angle_limit = bev, 2, 'ANGLE', rad(40)
    return o


def cyl(x, y, z, r, h, m, axis='y', seg=32, name='cyl', top=True):
    """Zylinder ab (x, y, z) in Achsrichtung: 'y' aus der Tafel heraus, 'z' nach oben, 'x' nach rechts."""
    prof = [(r, 0), (r, h)] + ([(r * .9, h + r * .06), (0, h + r * .06)] if top else [])
    return lathe(prof, m, (x, y, z), axis=axis, seg=seg, name=name)


def ellipse(a, b, n=72):
    return [(a * math.cos(2 * math.pi * i / n), b * math.sin(2 * math.pi * i / n)) for i in range(n)]


def fillet(pts, corners, d, n=7):
    """Rundet die Ecken eines geschlossenen Linienzugs. corners: Indizes, d: Rückschnitt in m."""
    out, N_, cut = [], len(pts), {}
    for c in corners:
        def walk(step):
            acc, i = 0.0, c
            while True:
                j = (i + step) % N_
                seg = math.dist(pts[i], pts[j])
                if acc + seg >= d:
                    t = (d - acc) / seg
                    return (pts[i][0] + (pts[j][0] - pts[i][0]) * t, pts[i][1] + (pts[j][1] - pts[i][1]) * t), j
                acc += seg
                i = j
        a, ia = walk(-1)
        b, ib = walk(+1)
        cut[c] = (a, ia, b, ib)
    skip = set()
    for c, (a, ia, b, ib) in cut.items():
        i = (ia + 1) % N_
        while i != ib:
            skip.add(i)
            i = (i + 1) % N_
    for i in range(N_):
        if i in cut:
            a, ia, b, ib = cut[i]
            for k in range(n + 1):
                t = k / n
                out.append(((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * pts[i][0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * pts[i][1] + t * t * b[1]))
        elif i not in skip:
            out.append(pts[i])
    return out


# ---------------------------------------------------------------- Schilder
LABELS = []                                     # Schilder mit englischer Fassung: (Texturdatei, vier Ecken) für render.py


def en_quad(tex, x, y, z, w, h):
    if os.path.exists(TEX + tex[:-4] + '_en.png'):
        LABELS.append((tex, [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)]))


def label(lines, x, z, y=0.0, style='ivory', scale=1.0):
    """Bezeichnungsschild im schwarzen Halter mit zwei Schrauben."""
    k = pkey(lines, style)
    w, h = (W.get(k) or [.06, .02])
    w, h = w * scale, h * scale
    box(x - w / 2 - .004, x + w / 2 + .004, y - .0035, y, z - h / 2 - .004, z + h / 2 + .004, m_enamel(), .0008, name='lab_frame')
    plane_xz(x, y - .0037, z, w, h, m_image(TEX + f'p_{k}.png', .45, .1, .6), name='lab')
    en_quad(f'p_{k}.png', x, y - .0037, z, w, h)
    for q in (-1, 1):
        box(x + q * (w / 2 + .004), x + q * (w / 2 + .013), y - .002, y, z - .0045, z + .0045, m_enamel(), .0008, name='lab_ear')
        screw(x + q * (w / 2 + .0085), z, y - .002, .0028, m_steel(.4))
    return w, h


def brass_plate(lines, x, z, y=0.0, scale=1.0):
    k = pkey(lines, 'brass')
    w, h = W.get(k) or [.1, .02]
    w, h = w * scale, h * scale
    box(x - w / 2 - .003, x + w / 2 + .003, y - .002, y, z - h / 2 - .003, z + h / 2 + .003, m_brass(.5), .0006, name='bplate')
    plane_xz(x, y - .0022, z, w, h, m_engraved(TEX + f'p_{k}.png'), name='bplate_t')
    return w, h


def panel(x0, x1, z0, z1):
    g = .0015
    box(x0 + g, x1 - g, 0, .035, z0 + g, z1 - g, m_panel(), .004, piv=(0, 0, 0), name='panel')


# ---------------------------------------------------------------- Instrumente
# Zifferblätter: matt und elfenbeinfarben statt glänzend weiß, damit die Skala im Strahlerlicht schwarz bleibt
DIAL_SPEC, DIAL_GAIN, DIAL_GLASS = .06, .5, .5


def ge_window(R, n=40):
    """Umriss des Skalenfensters relativ zur Gehäusemitte, im Gegenuhrzeigersinn."""
    co, ro = GE['win_outer'][0] * R, GE['win_outer'][1] * R
    ci, ri = GE['win_inner'][0] * R, GE['win_inner'][1] * R
    xo, xi = GE['win_x'][0] * R, GE['win_x'][1] * R
    ao = math.degrees(math.acos(xo / ro))
    ai = math.degrees(math.acos(xi / ri))
    pts = arc(0, co, ro, ao, 180 - ao, n) + arc(0, ci, ri, 180 - ai, ai, n)
    return fillet(pts, [0, n, n + 1, 2 * n + 1], .085 * R)


def ge_meter(m, needle=None):
    """Rundinstrument: schwarzes Gehäuse, Kupferwülste, Fächerfenster, Medaillon über dem Zeigerlager."""
    R, D = m.get('R', GE['R']), GE['depth']
    x, z = m['x'], m['z']
    pz = z - GE['pivot'] * R
    with st() as g:
        lathe([(R * 1.05, 0), (R * 1.05, .005), (R * 1.012, .009), (R * 1.0, .012), (R * 1.0, D - .006), (R * .992, D - .001), (R * .975, D)], m_enamel(), (x, 0, z), seg=160, name='case')
        win = ge_window(R)
        outline_plate(arc(0, 0, R * .978, 0, 360, 160)[:-1], [win], .0025, m_wrinkle(), (x, -D + .0005, z), name='face')
        ring(x, -D - .0012, z, R * .972, R * .021, m_copper(), 192, name='bead')
        tube([(x + a, -D - .0028, z + b) for a, b in win], R * .019, m_copper(), True, name='bead_w', smooth=False)
        disc_xz(x, -D + .014, z, R * .972, m_image(TEX + f'd_{m["id"]}.png', .8, 0, .35, spec=DIAL_SPEC, gain=DIAL_GAIN), uvR=R, name='dial')
        disc_xz(x, -D + .0035, z, R * .972, m_glass(DIAL_GLASS), name='glass')
        ring(x, -D - .003, pz, R * .335, R * .026, m_copper(.4), 128, name='bead_m')
        lathe([(R * .31, D - .0005), (R * .305, D + .006), (R * .27, D + .012), (R * .2, D + .017), (R * .15, D + .0185), (0, D + .0185)], m_enamel(), (x, 0, pz), seg=96, name='boss')
        if m.get('medal', True):
            lathe([(R * .145, D + .018), (R * .145, D + .0198), (R * .135, D + .0205), (0, D + .0205)], m_copper(.35), (x, 0, pz), seg=64, name='medal')
            disc_xz(x, -D - .0207, pz, R * .13, m_medal(), 64, name='medal_face')
    if needle is not None:
        ge_needle(m, needle)
    L = GE['needle'] * R
    s = rad(GE['sweep'])
    yn = -D + .009
    reg(m['id'], 'ge', g, pivot=(x, yn, pz), tip0=(x - L * math.sin(s), yn, pz + L * math.cos(s)), tip1=(x + L * math.sin(s), yn, pz + L * math.cos(s)),
        sweep=2 * GE['sweep'], win=[(x + a, -D - .001, z + b) for a, b in win], glass=((x - R, -D, z - R), (x + R, -D, z + R)))
    if m.get('plate'):
        label(m['plate'], x + m.get('plate_dx', 0), z - R - m.get('plate_dz', .036))


def ge_needle(m, v):
    """Zeiger als Modell, nur für Kontrollbilder. Im Browser wird der Zeiger gezeichnet."""
    R, D = m.get('R', GE['R']), GE['depth']
    x, pz = m['x'], m['z'] - GE['pivot'] * R
    a = rad(-GE['sweep'] + 2 * GE['sweep'] * max(-.03, min(1.03, frac(m, v))))
    L = GE['needle'] * R
    pts = [(-.019 * R, 0), (-.006 * R, L * .93), (-.016 * R, L * .955), (0, L), (.016 * R, L * .955), (.006 * R, L * .93), (.019 * R, 0)]
    o = mesh('needle', [(p[0], 0, p[1]) for p in pts], [tuple(range(len(pts)))], m_plain('needle', (.012, .012, .012), 0, .5), (x, -D + .009, pz), False)
    o.rotation_euler = (0, a, 0)
    return o


def nick_meter(m):
    """Jüngeres Rundinstrument: schwarzer Sockel, vernickelter Ring, helles Blatt, Zeiger hängt nach unten."""
    R, x, z = NICK['R'], m['x'], m['z']
    pz = z + NICK['pivot'] * R
    with st() as g:
        lathe([(R * 1.18, 0), (R * 1.17, .008), (R * 1.08, .03), (R * 1.01, .048), (R * 1.0, .058)], m_enamel(), (x, 0, z), seg=128, name='nbase')
        lathe([(R * 1.0, .056), (R * 1.015, .062), (R * 1.01, .072), (R * .95, .078), (R * .905, .075), (R * .9, .066)], nickel(), (x, 0, z), seg=128, name='nbezel')
        disc_xz(x, -.060, z, R * .91, m_image(TEX + f'd_{m["id"]}.png', .8, 0, .25, spec=DIAL_SPEC, gain=DIAL_GAIN), uvR=R, name='dial')
        disc_xz(x, -.071, z, R * .905, m_glass(DIAL_GLASS), name='glass')
        lathe([(R * .11, .060), (R * .11, .065), (R * .08, .067), (0, .067)], m_enamel(), (x, 0, pz), seg=48, name='nboss')
        lathe([(R * .05, .066), (R * .05, .0685), (0, .0685)], nickel(), (x, 0, pz), seg=24, name='nboss2')
        for q in (-1, 1):
            screw(x + q * R * 1.09, z, -.02, .005, m_steel(.3))
    L, s, yn = NICK['needle'] * R, rad(NICK['sweep']), -.0635
    reg(m['id'], 'nick', g, pivot=(x, yn, pz), tip0=(x - L * math.sin(s), yn, pz - L * math.cos(s)), tip1=(x + L * math.sin(s), yn, pz - L * math.cos(s)),
        sweep=-2 * NICK['sweep'], win=[(x + R * .9 * math.cos(rad(a)), -.071, z + R * .9 * math.sin(rad(a))) for a in range(0, 360, 10)],
        glass=((x - R, -.071, z - R), (x + R, -.071, z + R)))
    if m.get('plate'):
        label(m['plate'], x + m.get('plate_dx', 0), z - R * 1.18 - m.get('plate_dz', .04))


def edge_meter(m):
    """Profilinstrument: Kasten mit senkrechter Front, darunter die Rundung der Trommel. Der Zeiger läuft seitlich."""
    e = EDGE[m.get('size', 'small')]
    x, z, w, h, D, hw = m['x'], m['z'], e['w'], e['h'], e['D'], e['win']
    zt, zf, ww = z + h / 2, z - h / 2, w - .05
    sc = .9 if m.get('size') == 'big' else .68
    with st() as g:
        prof = [(0, zt + .012), (-D - .006, zt + .012), (-D - .006, zt + .004), (-D, zt), (-D, zf)] + [(-D * math.cos(rad(a)), zf - D * math.sin(rad(a))) for a in range(8, 91, 8)] + [(0, zf - D)]
        prism(prof, x - w / 2, x + w / 2, m_enamel(), .004, 'edge_case')
        yb = lambda t: D + .001 + .007 * (1 - (2 * t - 1) ** 2)

        def strip(z0, z1, off, mat, name, t0=0.0, t1=1.0, uv=True):
            vv, ff, cols = [], [], 40
            for i in range(cols + 1):
                t = t0 + (t1 - t0) * i / cols
                vv += [(x - ww / 2 + ww * t, -(yb(t) + off), z0), (x - ww / 2 + ww * t, -(yb(t) + off), z1)]
            for i in range(cols):
                ff.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
            o = mesh(name, vv, ff, mat, smooth=True, ang=80)
            if uv:
                l = o.data.uv_layers.new()
                for lp in o.data.loops:
                    i = lp.vertex_index
                    l.data[lp.index].uv = ((i // 2) / cols, i % 2)
            return o
        z0, z1 = z - hw / 2, z + hw / 2
        strip(z0, z1, 0, m_image(TEX + f'd_{m["id"]}.png', .8, 0, .35, spec=DIAL_SPEC, gain=DIAL_GAIN), 'edge_dial')
        strip(z0 - .001, z1 + .001, .005, m_glass(DIAL_GLASS), 'glass', -.005, 1.005, False)
        for zz in (z0 - .003, z1 + .003):
            strip(zz - .004, zz + .004, .0065, m_enamel(), 'edge_rim', -.03, 1.03, False)
        for q in (-1, 1):
            box(x + q * (ww / 2 + .005) - .005, x + q * (ww / 2 + .005) + .005, -D - .009, -D + .004, z0 - .007, z1 + .007, m_enamel(), .002, name='edge_rim')
        brass_plate(m['top'], x, (z1 + zt) / 2 + .002, -D, sc)
        brass_plate(m['bottom'], x, (z0 + zf) / 2 - .002, -D, sc)
    t0, t1 = EDGE['x0'], EDGE['x1']
    # der Zeiger steht vor dem dunklen Schlitz der Skala (unteres Drittel des Fensters bis Skalenstrich)
    reg(m['id'], 'edge', g, a=(x - ww / 2 + ww * t0, -yb(t0) - .002, z), b=(x - ww / 2 + ww * t1, -yb(t1) - .002, z),
        top=(x, -yb(.5) - .002, z + hw * .12), bot=(x, -yb(.5) - .002, z - hw * .32),
        glass=((x - ww / 2, -D, z0), (x + ww / 2, -D, z1)))
    if m.get('plate'):
        label(m['plate'], x + m.get('plate_dx', 0), z - m.get('plate_dz', h / 2 + D + .03))


# ---------------------------------------------------------------- Schalter und Steller
def lever(c):
    """Ölschalter: langer Hebel mit gedrechseltem Griff in einem ovalen Schild. Aus = Hebel oben, Ein = nach vorn gezogen."""
    x, z, id = c['x'], c['z'], c.get('id')
    with st() as g:
        outline_plate(ellipse(.055, .19), [[(-.013, -.13), (.013, -.13), (.013, .13), (-.013, .13)]], .014, m_enamel(), (x, 0, z), name='esc')
        tube([(x + a, -.014, z + b) for a, b in ellipse(.05, .185)], .005, m_enamel(), True, name='esc_rim', smooth=False)
        box(x - .013, x + .013, -.003, -.001, z - .13, z + .13, void(), 0, name='slot')
        for q in (-1, 1):
            bolt(x, z + q * .165, -.014, .007)
        piv = (x, -.012, z - .095)
        lathe([(.02, -.02), (.02, .02)], m_enamel(), (x, piv[1], piv[2]), axis='x', seg=32, name='hub')
        for k, ang in (((0, 9), (1, 96)) if id else ((0, 9 + RND.uniform(-4, 6)),)):
            with st(id, k) as s:
                box(x - .010, x + .010, piv[1] - .007, piv[1] + .007, piv[2], piv[2] + .29, m_enamel(), .003, name='arm')
                lathe([(.010, .285), (.015, .292), (.02, .31), (.0225, .335), (.021, .36), (.016, .378), (.008, .388), (0, .39)], m_bakelite(), piv, axis='z', seg=48, name='grip')
            turn(s.objs, piv, ang)
    plate_of(c, .24)
    if id:
        reg(id, 'switch', g, n=2)


def wheel(c):
    """Feldsteller: Handrad mit drei Speichen vor einer Grundplatte mit Messingbögen."""
    x, z, id, R = c['x'], c['z'], c.get('id'), c.get('r', .062)
    mr = m_steel(.22) if c.get('steel') else m_bakelite()
    yw = .056
    with st() as g:
        lathe([(R * .8, 0), (R * .8, .006), (R * .74, .009), (R * .30, .009), (R * .27, .022), (R * .16, .022), (R * .16, yw)], m_enamel(), (x, 0, z), seg=64, name='wbase')
        for a0 in (25, 205):
            tube([(x + R * .64 * math.cos(rad(a)), -.0095, z + R * .64 * math.sin(rad(a))) for a in range(a0, a0 + 131, 10)], .0028, m_brass(.3), name='warc')
        for a in (0, 180):
            screw(x + R * .64 * math.cos(rad(a)), z + R * .64 * math.sin(rad(a)), -.009, .004, m_steel(.4))
        ring(x, -yw, z, R, R * .125, mr, 96, name='wrim')
        lathe([(R * .27, yw - .01), (R * .27, yw + .008), (R * .2, yw + .014), (R * .12, yw + .016), (R * .12, yw + .022), (0, yw + .024)], mr, (x, 0, z), seg=48, name='whub')
        n = NWHEEL if id else 1
        for k in range(n):
            with st(id, k) as s:
                for j in range(3):
                    box(x - R * .075, x + R * .075, -yw - R * .05, -yw + R * .05, z + R * .2, z + R * .93, mr, .002, rot=(0, rad((k * 120 / n if id else RND.uniform(0, 120)) + j * 120), 0), piv=(x, -yw, z), name='spoke')
    plate_of(c, R + .03)
    if id:
        reg(id, 'wheel', g, n=n)


def knife(c):
    """Messerschalter aus Kupfer mit schwarzem Griff. Ein = Messer in den Klemmen, Aus = herausgeklappt."""
    x, z, id, n, big = c['x'], c['z'], c.get('id'), c.get('poles', 2), c.get('big')
    L, pitch = (.115, .05) if big else (.07, .032)
    cu = m_copper(.25)
    xs = [x + (i - (n - 1) / 2) * pitch for i in range(n)]
    with st() as g:
        for px in xs:
            box(px - .009, px + .009, -.017, 0, z - L / 2 - .012, z - L / 2 + .012, cu, .002, name='hinge')
            for q in (-1, 1):
                box(px + q * .006 - .0022, px + q * .006 + .0022, -.022, 0, z + L / 2 - .006, z + L / 2 + .016, cu, .001, name='jaw')
            for zz in (z - L / 2 - .024, z + L / 2 + .028):
                cyl(px, 0, zz, .006, .006, m_brass(.3), seg=6, name='term')
        states = ((0, 62), (1, 0)) if id else ((0, 0 if c.get('closed', RND.random() < .6) else 62),)
        for k, ang in states:
            with st(id, k) as s:
                for px in xs:
                    box(px - .0035, px + .0035, -.021, -.005, z - L / 2 - .004, z + L / 2 + .012, cu, .001, name='blade')
                box(xs[0] - .012, xs[-1] + .012, -.027, -.015, z + L / 2 - .016, z + L / 2 - .004, m_bakelite(), .003, name='yoke')
                lathe([(.0075, .026), (.0075, .04), (.011, .05), (.012, .075), (.009, .088), (0, .09)], m_bakelite(), (x, 0, z + L / 2 - .01), seg=32, name='kgrip')
            turn(s.objs, (x, -.011, z - L / 2), ang)
    plate_of(c, L / 2 + .05)
    if id:
        reg(id, 'switch', g, n=2)


def links(c):
    """Trennlaschen: Kupferbügel zwischen zwei Klemmen."""
    x, z, n, small = c['x'], c['z'], c.get('n', 4), c.get('small')
    L, pitch = (.045, .028) if small else (.10, .055)
    cu = m_copper(.2)
    for i in range(n):
        q = (i - (n - 1) / 2) * pitch
        px, pz = (x, z + q) if c.get('vertical') else (x + q, z)
        a, b = ((px - L / 2, pz), (px + L / 2, pz)) if c.get('vertical') else ((px, pz - L / 2), (px, pz + L / 2))
        for u, v in (a, b):
            cyl(u, 0, v, .0075 if not small else .005, .014, cu, seg=6, name='lterm')
        if RND.random() < .8 or not small:
            box(min(a[0], b[0]) - .006, max(a[0], b[0]) + .006, -.012, -.007, min(a[1], b[1]) - .006, max(a[1], b[1]) + .006, cu, .001, name='strap')
    if not small and not c.get('vertical'):
        box(x - (n - 1) / 2 * pitch - .02, x + (n - 1) / 2 * pitch + .02, -.03, -.018, z + L / 2 + .012, z + L / 2 + .024, m_enamel(), .003, name='lbar')
    plate_of(c, -L / 2 - .05)


def toggle(c):
    """Kleiner Kippschalter in ovalem Schild."""
    x, z, id = c['x'], c['z'], c.get('id')
    with st() as g:
        outline_plate(ellipse(.017, .036, 48), [], .003, m_enamel(), (x, 0, z), name='tplate')
        lathe([(.009, .003), (.009, .007), (.006, .009)], nickel(), (x, 0, z), seg=24, name='tcol')
        for q in (-1, 1):
            screw(x, z + q * .027, -.003, .003, m_steel(.4))
        for k, ang in ((0, 30), (1, -30)):
            with st(id, k) as s:
                lathe([(.0035, .006), (.0035, .026), (.0075, .031), (.0085, .039), (.006, .046), (0, .047)], m_bakelite(), (x, 0, z), seg=24, name='tlev')
            turn(s.objs, (x, -.006, z), ang)
    plate_of(c, -.062)
    reg(id, 'switch', g, n=2)


def push(c):
    """Tasterkasten jüngeren Datums: zwei Taster, oben und unten."""
    x, z, id = c['x'], c['z'], c['id']
    grey = m_plain('hammer', (.075, .08, .082), 0, .42, .2)
    box(x - .04, x + .04, -.052, 0, z - .062, z + .062, grey, .004, name='pbox')
    for q in (-1, 1):
        screw(x + q * .031, z + q * .053, -.052, .003, m_steel(.4))
    for sfx, dz, col in (('u', .027, (.012, .012, .012)), ('d', -.027, (.014, .012, .012))):
        with st() as g:
            lathe([(.0155, .052), (.0155, .056), (.013, .058), (.0115, .058), (.0115, .053)], nickel(), (x, 0, z + dz), seg=32, name='pcol')
            for k, off in ((0, 0), (1, -.004)):
                with st(id + sfx, k):
                    lathe([(.0105, .054 + off), (.0105, .063 + off), (.009, .065 + off), (0, .0655 + off)], m_plain('cap%r' % (col,), col, 0, .35, .4), (x, 0, z + dz), seg=32, name='pcap')
        reg(id + sfx, 'push', g, n=2)
    plate_of(c)


def lamp(c):
    """Meldelampe: Kupferfassung, farbige Glaskuppe. Ein = leuchtet und wirft Licht auf die Tafel."""
    x, z, id = c['x'], c['z'], c['id']
    col = (.05, 1.0, .25) if c.get('green') else (1.0, .07, .03)
    with st() as g:
        lathe([(.018, 0), (.018, .005), (.0165, .009), (.0125, .0115), (.0125, .007)], m_copper(.45), (x, 0, z), seg=48, name='lbez')
        for k in (0, 1):
            with st(id, k):
                lathe([(.0122, .006), (.0122, .012), (.0105, .017), (.006, .021), (0, .0225)], m_lens(col, k), (x, 0, z), seg=32, name='lens')
                if k:
                    l = bpy.data.lights.new('lamp', 'POINT')
                    l.energy, l.color, l.shadow_soft_size = .045, col, .012
                    link(bpy.data.objects.new('lamp', l)).location = (x, -.03, z)
    plate_of(c)
    lo, hi = bbox(g.objs)
    INFO[id] = dict(kind='lamp', n=2, box=((x - .075, lo[1], z - .075), (x + .075, hi[1], z + .075)), col=col)


def redbox(c):
    """Roter Kasten mit schwarzem Druckknopf (Not-Aus)."""
    x, z, id = c['x'], c['z'], c.get('id')
    w, h = (.03, .038) if c.get('small') else (.042, .055)
    red = m_plain('redpaint', (.36, .025, .018), 0, .35, .3)
    with st() as g:
        box(x - w, x + w, -.04, 0, z - h, z + h, red, .004, name='rbox')
        for q in (-1, 1):
            box(x - w * .55, x + w * .55, -.0412, -.04, z + q * h * .62 - .003, z + q * h * .62 + .003, white(), 0, name='rstripe')
        for k, off in (((0, 0), (1, -.007)) if id else ((0, 0),)):
            with st(id, k):
                lathe([(.0075, .04), (.0075, .05 + off), (.014, .054 + off), (.015, .064 + off), (.011, .069 + off), (0, .07 + off)], m_bakelite(), (x, 0, z), seg=32, name='rknob')
    plate_of(c)
    if id:
        reg(id, 'push', g, n=2)


def dial(c):
    """Vernickelter Stufensteller: Kontaktkranz, Zeigerarm, schwarzer Knopf."""
    x, z, id, R = c['x'], c['z'], c.get('id'), .085
    with st() as g:
        lathe([(R, 0), (R, .005), (R * .96, .011), (R * .9, .012), (R * .3, .012)], nickel(), (x, 0, z), seg=96, name='dbase')
        for i in range(21):
            a = rad(-120 + 12 * i)
            cyl(x + R * .74 * math.sin(a), -.012, z + R * .74 * math.cos(a), .0055, .004, m_brass(.25), seg=12, name='stud')
        n = NDIAL if id else 1
        for k in range(n):
            with st(id, k) as s:
                box(x - .006, x + .006, -.03, -.022, z - R * .2, z + R * .8, nickel(), .002, name='darm')
                box(x - .0045, x + .0045, -.022, -.016, z + R * .66, z + R * .8, m_brass(.2), .001, name='dshoe')
                lathe([(.012, .012), (.012, .03), (.024, .034), (.026, .05), (.02, .058), (0, .06)], m_bakelite(), (x, 0, z), seg=36, name='dknob')
                box(x - .0015, x + .0015, -.061, -.0595, z + .008, z + .022, white(), 0, name='dmark')
            turn(s.objs, (x, 0, z), -120 + 240 * k / (n - 1) if id else -35, 'Y')
    plate_of(c, .115)
    if id:
        reg(id, 'wheel', g, n=n, absolute=True)


def key(c):
    """Kleine Morsetaste aus Messing auf einer Konsole."""
    x, z, id = c['x'], c['z'], c['id']
    br = m_brass(.25)
    with st() as g:
        box(x - .05, x + .05, -.085, 0, z - .012, z, m_enamel(), .003, name='kshelf')
        box(x - .032, x + .032, -.08, -.012, z, z + .006, m_bakelite(), .002, name='kbase')
        for q in (-1, 1):
            cyl(x + q * .014, -.04, z + .006, .004, .022, br, 'z', 16, name='kpost')
        cyl(x, -.07, z + .006, .0035, .01, br, 'z', 12, name='kcontact')
        cyl(x, -.018, z + .006, .0035, .014, br, 'z', 12, name='kstop')
        for k, ang in ((0, -3.5), (1, 0)):
            with st(id, k) as s:
                box(x - .0035, x + .0035, -.082, -.012, z + .021, z + .0265, br, .001, name='klever')
                lathe([(.004, .0265), (.012, .029), (.013, .036), (.009, .041), (0, .042)], m_bakelite(), (x, -.076, z), axis='z', seg=24, name='kknob')
            turn(s.objs, (x, -.04, z + .024), ang)
    plate_of(c, .07)
    reg(id, 'key', g, n=2)


# ---------------------------------------------------------------- Schmuck: steht auf der echten Tafel, wird hier nicht bedient
def knob(c):
    x, z, s = c['x'], c['z'], 1.5 if c.get('big') else 1.0
    lathe([(.016 * s, 0), (.016 * s, .004), (.009 * s, .008), (.009 * s, .018), (.016 * s, .023), (.0175 * s, .034), (.012 * s, .041), (0, .042)], m_bakelite(), (x, 0, z), seg=36, name='knob')
    if c.get('bar'):
        box(x - .03, x + .03, -.036, -.026, z - .005, z + .005, m_bakelite(), .003, rot=(0, rad(35), 0), name='kbar')
    plate_of(c, .046)


def socket(c):
    x, z = c['x'], c['z']
    lathe([(.024, 0), (.024, .005), (.019, .007), (.019, .055), (.017, .058), (.0125, .058), (.0125, .02), (0, .02)], m_bakelite(), (x, 0, z), seg=40, name='socket')
    if c.get('red'):
        lathe([(.012, .03), (.012, .058), (.019, .064), (.019, .105), (.015, .116), (0, .118)], m_plain('redpaint', (.36, .025, .018), 0, .35, .3), (x, 0, z), seg=40, name='plugr')


def plug(c):
    x, z, rows, cols, p = c['x'], c['z'], c.get('rows', 2), c.get('cols', 3), .03
    box(x - cols * p / 2 - .004, x + cols * p / 2 + .004, -.014, 0, z - rows * p / 2 - .004, z + rows * p / 2 + .004, m_bakelite(), .002, name='pblock')
    for i in range(cols):
        for j in range(rows):
            px, pz = x + (i - (cols - 1) / 2) * p, z + (j - (rows - 1) / 2) * p
            lathe([(.0085, .014), (.0085, .0155), (.0055, .0155), (.0055, .004), (0, .004)], m_brass(.35), (px, 0, pz), seg=20, name='phole')


def relay(c):
    """Schutzrelais hinter Glas mit Messingschild und Auslösestift."""
    x, z = c['x'], c['z']
    box(x - .036, x + .036, -.062, 0, z + .036, z + .05, m_enamel(), .003, name='rtop')
    box(x - .036, x + .036, -.062, 0, z - .05, z - .036, m_enamel(), .003, name='rbot')
    box(x - .036, x + .036, -.004, 0, z - .04, z + .04, void(), 0, name='rback')
    for q in (-1, 1):
        box(x + q * .033 - .003, x + q * .033 + .003, -.062, -.056, z - .04, z + .04, m_enamel(), .001, name='rpost')
    box(x - .03, x + .03, -.0595, -.058, z - .036, z + .036, m_glass(), 0, name='pane')
    cyl(x, -.03, z - .005, .019, .03, m_plain('coilred', (.16, .03, .02), 0, .5), 'z', 32, name='rcoil')
    cyl(x, -.03, z - .034, .004, .029, m_brass(.3), 'z', 12, name='rstem')
    box(x - .02, x + .02, -.045, -.015, z - .03, z - .027, m_brass(.4), .0005, name='rarm')
    box(x - .028, x + .028, -.045, 0, z - .098, z - .052, m_enamel(), .003, name='rfoot')
    box(x - .02, x + .02, -.0462, -.045, z - .09, z - .06, m_copper(.5), .0005, name='rplate')
    cyl(x, -.022, z - .135, .0045, .038, m_steel(.3), 'z', 12, name='rpin')


def cab(c):
    """Relaisschrank hinter Glas: Regler (zwei große Spulenpaare) oder Relaisreihen mit gelben Leitungen."""
    x, z, w, h, d, t = c['x'], c['z'], c['w'], c['h'], .135, .012
    x0, x1, z0, z1 = x - w / 2, x + w / 2, z - h / 2, z + h / 2
    en = m_enamel()
    box(x0, x1, -.004, 0, z0, z1, m_plain('cabback', (.045, .045, .042), 0, .7), 0, name='cback')
    box(x0, x1, -d, 0, z1 - t, z1, en, .003, name='cframe')
    box(x0, x1, -d, 0, z0, z0 + t, en, .003, name='cframe')
    for xx in (x0, x1 - t):
        box(xx, xx + t, -d, -d + t, z0, z1, en, .003, name='cframe')
        box(xx + .004, xx + .006, -d + t, 0, z0 + t, z1 - t, m_glass(), 0, name='pane')
    plane_xz(x, -d + .004, z, w - 2 * t + .004, h - 2 * t + .004, m_glass(), name='pane', uv=False)
    for zz in (z0 + .08, z1 - .08):
        cyl(x0 - .004, -d + .006, zz - .012, .004, .024, m_brass(.4), 'z', 12, name='hinge')
    iron = m_plain('iron', (.02, .02, .022), .3, .5)
    coil_a, coil_b = m_paper((.50, .36, .16)), m_paper((.62, .52, .34))
    grey = m_paper((.22, .25, .23))
    wire = m_plain('wire', (.75, .62, .04), 0, .4)

    def small(px, pz, y=-.045):
        cyl(px, y, pz, .019, .052, grey, 'z', 24, name='coil')
        box(px - .024, px + .024, y - .024, y + .024, pz - .008, pz, iron, .002, name='yoke')
        box(px - .022, px + .012, y - .008, y + .008, pz + .058, pz + .062, m_brass(.3), .0008, name='arm')
        cyl(px - .018, y, pz + .062, .003, .016, m_brass(.3), 'z', 10, name='pin')
        a = RND.uniform(.6, 1.3)
        tube([(px + .02, y - .01, pz + .01), (px + .034, y - .03, pz - .005 * a), (px + .03, y - .05, pz - .04 * a), (px + .014, y - .03, pz - .055 * a), (px + .02, y, pz - .03)], .0022, wire, name='wire')

    if c['sort'] == 'reg':
        for q in (-1, 1):
            cyl(x + q * .052, -.06, z + .06, .043, .085, coil_a, 'z', 40, name='coil')
            cyl(x + q * .052, -.06, z - .17, .046, .095, coil_b, 'z', 40, name='coil')
            cyl(x + q * .052, -.06, z + .145, .012, .05, iron, 'z', 16, name='core')
            box(x + q * .052 - .05, x + q * .052 + .05, -.11, -.01, z + .045, z + .06, iron, .003, name='yoke')
        box(x - .1, x + .1, -.065, -.055, z + .19, z + .198, m_brass(.3), .001, name='beam')
        cyl(x, -.06, z + .16, .005, .045, m_steel(.3), 'z', 12, name='pivot')
        box(x - .11, x + .11, -.11, -.01, z - .185, z - .17, iron, .003, name='yoke')
    else:
        cyl(x - .02, -.06, z + h / 2 - .14, .036, .06, coil_a, 'z', 36, name='coil')
        box(x - .07, x + .03, -.10, -.02, z + h / 2 - .155, z + h / 2 - .14, iron, .003, name='yoke')
        cyl(x - .02, -.06, z + h / 2 - .08, .009, .03, m_brass(.3), 'z', 12, name='pin')
        for zz in (z - .02, z - .22):
            box(x0 + t, x1 - t, -.08, -.01, zz - .012, zz - .006, iron, .001, name='rail')
            for i in range(4):
                small(x0 + .055 + i * (w - .1) / 3.4, zz)
        o = text3d(c.get('name', ''), x + w / 2 - .075, -d + .003, z + h / 2 - .05, .034, m_plain('paintwhite', (.85, .85, .8), 0, .6), .0002, name='cname')


def rec(c):
    """Linienschreiber: schwarzer Kasten, rechts ein Glasfenster mit dem Papierstreifen."""
    x, z, w, h, d = c['x'], c['z'], .34, .50, .17
    x0, x1, z0, z1, xm = x - w / 2, x + w / 2, z - h / 2, z + h / 2, x - w * .08
    en = m_enamel()
    box(x0, xm, -d, 0, z0, z1, en, .006, name='rcase')
    box(x0 - .012, x0 + .05, -d - .012, -d + .03, z0 + .02, z1 - .02, en, .006, name='rdoor')
    box(xm, x1, -d, 0, z1 - .02, z1, en, .004, name='rcase')
    box(xm, x1, -d, 0, z0, z0 + .02, en, .004, name='rcase')
    box(x1 - .014, x1, -d, 0, z0, z1, en, .004, name='rcase')
    box(xm, x1, -.006, 0, z0, z1, void(), 0, name='rback')
    pw = x1 - xm - .04
    plane_xz((xm + x1) / 2 - .012, -d + .07, z + .02, pw - .03, h - .12, m_image(TEX + 'x_chart.png', .6, 0, .3), name='chart')
    cyl((xm + x1) / 2 - .012 - (pw - .03) / 2, -d + .075, z0 + .06, .028, pw - .03, white(), 'x', 32, name='roll')
    box(x1 - .05, x1 - .02, -d + .03, -d + .06, z - .1, z + .12, m_plain('iron', (.02, .02, .022), .3, .5), .003, name='rmech')
    box((xm + x1) / 2 - .01, x1 - .03, -d + .062, -d + .066, z + .04, z + .044, m_steel(.3), 0, name='pen')
    plane_xz((xm + x1) / 2 - .004, -d + .004, z, x1 - xm - .024, h - .05, m_glass(), name='pane', uv=False)
    for a in ((xm, z0 + .02, xm + .008, z1 - .02), (x1 - .022, z0 + .02, x1 - .014, z1 - .02), (xm, z1 - .028, x1 - .014, z1 - .02), (xm, z0 + .02, x1 - .014, z0 + .028)):
        box(a[0], a[2], -d - .002, -d + .006, a[1], a[3], en, .001, name='rframe')
    cyl(x - .02, -.06, z0 - .035, .026, .1, white(), 'x', 32, name='tail')


def twin(c):
    """Kleiner Kasten mit zwei quadratischen Einbauinstrumenten jüngeren Datums."""
    x, z = c['x'], c['z']
    box(x - .075, x + .075, -.06, 0, z - .042, z + .042, m_enamel(), .004, name='twin')
    for q in (-1, 1):
        box(x + q * .035 - .03, x + q * .035 + .03, -.062, -.06, z - .03, z + .03, white(), .001, name='twface')
        box(x + q * .035 - .03, x + q * .035 + .03, -.0625, -.062, z - .03, z - .012, void(), 0, name='twmask')


def sign(c):
    x, z = c['x'], c['z']
    plane_xz(x, -.002, z, .15, .09, m_image(TEX + 'x_sign.png', .5, .2, .1), name='sign')
    en_quad('x_sign.png', x, -.002, z, .15, .09)
    box(x - .075, x + .075, -.0018, 0, z - .045, z + .045, white(), 0, name='signb')


def lbox(c):
    """Schwarzer Schaltkasten mit seitlichem Griff."""
    x, z = c['x'], c['z']
    box(x - .036, x + .036, -.06, 0, z - .045, z + .045, m_enamel(), .004, name='lbox')
    lathe([(.007, 0), (.007, .05), (.011, .058), (.011, .085), (0, .088)], m_bakelite(), (x + .036, -.03, z), axis='x', seg=24, name='lgrip')


def tbox(c):
    x, z = c['x'], c['z']
    box(x - .11, x + .11, -.2, 0, z - .12, z + .12, m_enamel(), .008, name='tbox')
    plane_xz(x + .02, -.2005, z, .12, .17, white(), name='tface', uv=False)


def mech(c):
    """Antrieb der großen Ölschalter in der unteren Reihe."""
    x, z = c['x'], c['z']
    box(x - .1, x + .1, -.09, 0, z - .2, z + .02, m_castblack(), .01, name='mech')
    box(x - .012, x + .012, -.06, -.04, z, z + .26, m_enamel(), .004, name='mrod')
    lathe([(.02, .25), (.03, .27), (.032, .31), (.02, .34), (0, .345)], m_bakelite(), (x, -.05, z), axis='z', seg=32, name='mgrip')
    box(x - .06, x + .06, -.092, -.09, z - .16, z - .11, m_copper(.5), .001, name='mplate')


def bell(c):
    """Alarmglocke."""
    x, z = c['x'], c['z']
    with st() as g:
        lathe([(.05, 0), (.05, .008), (.02, .012), (.02, .03)], m_enamel(), (x, 0, z), seg=48, name='bbase')
        lathe([(.058, .022), (.06, .028), (.055, .045), (.04, .06), (.02, .068), (0, .07)], nickel(), (x, 0, z), seg=64, name='bdome')
        cyl(x, -.07, z, .006, .006, m_steel(.3), seg=12, name='bnut')
        box(x - .004, x + .004, -.03, -.022, z - .1, z - .055, m_steel(.3), .001, name='bhammer')
        cyl(x, -.035, z - .062, .009, .012, m_brass(.3), seg=16, name='bhead')
    reg('bell', 'area', g)


def bplate(c):
    brass_plate(c['plate'], c['x'], c['z'], 0, 1.25)
    for qx in (-1, 1):
        for qz in (-1, 1):
            w, h = W.get(pkey(c['plate'], 'brass')) or [.1, .02]
            screw(c['x'] + qx * (w * .625 + .008), c['z'] + qz * (h * .625 - .002), 0, .004, m_brass(.3))


def led(c):
    """Frequenzzähler jüngeren Datums in einem Holzkasten oben auf der Tafel. Die Ziffern zeichnet der Browser."""
    x, z = c['x'], c['z']
    with st() as g:
        box(x - .15, x + .15, -.16, -.01, z + .004, z + .104, m_wood(), .004, name='ledbox')
        box(x - .125, x + .125, -.1615, -.16, z + .022, z + .086, m_plain('ledwin', (.012, .012, .012), 0, .08, 1.0), .001, name='ledwin')
    reg(c['id'], 'led', g, quad=[(x - .105, -.162, z + .076), (x + .105, -.162, z + .076), (x + .105, -.162, z + .032), (x - .105, -.162, z + .032)])


def spotlamp(x, energy=300.0, col=(1.0, .74, .50), light=True):
    """Strahler an einem dünnen Arm auf der Tafeloberkante."""
    en = m_plain('lampblack', (.012, .012, .012), 0, .45)
    head = Vector((x + .05, -.52, ZT + .34))
    target = Vector((x + .02, 0, ZT - .55))
    box(x - .015, x + .015, -.03, .02, ZT, ZT + .03, en, .003, name='clamp')
    tube([(x, 0, ZT + .03), (x + .01, -.12, ZT + .13), (x + .03, -.34, ZT + .28), tuple(head + Vector((0, .04, .03)))], .006, en, name='spotarm')
    d = (target - head).normalized()
    q = d.to_track_quat('Z', 'Y').to_euler()
    o = lathe([(.02, -.05), (.03, -.045), (.032, .0), (.032, .07), (.036, .075), (.036, .085), (.028, .085), (.026, .02), (0, .02)], en, tuple(head), axis='z', seg=40, name='spothead')
    o.rotation_euler = q
    for i in range(6):
        r = ring(0, 0, 0, .034, .003, en, 40, axis='z', name='spotfin')
        r.location = head + d * (-.03 + i * .012)
        r.rotation_euler = q
    if light:
        spot(tuple(head + d * .06), tuple(target), energy, col, 66, .8, .02)


KIND = dict(lever=lever, wheel=wheel, knife=knife, sknife=knife, links=links, toggle=toggle, push=push, lamp=lamp, redbox=redbox, dial=dial, key=key,
            knob=knob, socket=socket, plug=plug, relay=relay, cab=cab, rec=rec, twin=twin, sign=sign, lbox=lbox, tbox=tbox, mech=mech, bell=bell, bplate=bplate, led=led,
            plate=lambda c: label(c['plate'], c['x'], c['z']))
METER = dict(ge=ge_meter, edge=edge_meter, nick=nick_meter)
