# SPDX-License-Identifier: GPL-3.0-or-later
"""Die Schalttafel als eine Szene: alle Felder K bis O in drei Reihen, davor der Sendesaal.

Aufruf zur Kontrolle:  python build/wall.py <Ansicht> <Samples> <Prozent> [Belichtung] [Zeiger]
Ansichten: motor, regler, sender (Ausschnitte, Kamera senkrecht zur Tafel) und wand (Übersicht, schräg)."""
import os, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import *
import parts
from parts import *

DEF = {'sw_main': 1, 'sw_motor': 1, 'sw_dc': 1, 'sw_reg': 1, 'sw_field': 1, 'sw_ant': 1, 'sw_loop': 0}
TEST = dict(ul=2300, il1=62, il2=60, uaux=440, im=78, u125=125, u250=250, i250=31, u500=500, i500=6, ist=5.2, ikr=.6, ikd=1.1, nmot=711, ifg=2.4,
            ia2=58, ia=60, ife=6, imag=22, um=2000)


def english():
    """Stellt alle Schilder mit englischer Fassung um und gibt ihre Ecken zurück (render.py rendert je Schild einen Ausschnitt)."""
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type == 'TEX_IMAGE' and n.image:
                e = parts.TEX + os.path.basename(bpy.path.abspath(n.image.filepath))[:-4] + '_en.png'
                if os.path.exists(e):
                    n.image = bpy.data.images.load(e, check_existing=True)
    return [q for _, q in parts.LABELS]


def build(view='sender', needles=False, samples=192):
    S = reset(samples)
    parts.INFO.clear()
    parts.LABELS.clear()
    parts.RND.seed(1924)
    random.seed(1924)
    # Saal: reicht hinter der Tafel weiter, dort stehen die Maschinen
    room(depth=13.0, width=30.0, height=7.6, floor_y1=11.0)
    sky = emitter('sky2', (.80, .88, 1.0), 2.6)
    for i in range(-4, 5):
        box(i * 3.4 - .95, i * 3.4 + .95, 10.96, 10.999, 1.1, 5.6, sky, 0, name='win')
    # Tafelfelder, Fugenschrauben, Feldbuchstaben
    rows = ((Z0, ZB), (ZB, ZM), (ZM, ZT))
    seams = sorted({a for a, b in PAN.values()} | {b for a, b in PAN.values()})
    for name, (x0, x1) in PAN.items():
        for z0, z1 in rows:
            panel(x0, x1, z0, z1)
        if name in LETTER:
            text3d(LETTER[name], x0 + .035, -.0006, ZM + .035, .034, m_plain('paintwhite', (.85, .85, .8), 0, .6), .0002, name='letter')
    panel(PAN['O'][1], XEND, Z0, ZT)
    for xs in seams + [1.79]:
        for z0, z1 in rows:
            for zz in (z0 + .06, (z0 + z1) / 2, z1 - .06):
                for q in (-1, 1):
                    if 0 < xs + q * .032 < XEND and not (abs(xs - 1.79) < .01 and (zz < ZM or q > 0)):
                        bolt(xs + q * .032, zz, 0, .0105, seed=(xs * 7 + zz * 3) % 1)
    box(-.02, XEND + .02, .035, .30, 0, ZT + .012, m_plain('frame', (.02, .02, .022), .2, .6), .004, name='frame')
    box(-.03, XEND + .03, -.02, .32, 0, Z0, m_plain('frame', (.02, .02, .022), .2, .6), .004, name='plinth')
    # Instrumente und Bedienelemente
    for m in meters:
        METER[m['kind']](m)
        if needles and m['kind'] == 'ge':
            ge_needle(m, TEST.get(m['id'], 0))
    for c in controls + deco:
        KIND[c['kind']](c)
    busbars()
    for v, d in VIEWS.items():                   # Sprungflächen für die Übersicht
        w = (d['z1'] - d['z0']) * RX / RY
        x0, x1 = {'motor': (0, PAN['L'][1]), 'regler': (PAN['D'][0], PAN['G'][1]), 'sender': (PAN['N'][0], XEND)}[v]
        parts.INFO['sec_' + v] = dict(kind='area', box=((x0, -.1, ZB), (x1, 0, ZT)))
    # Strahler auf der Oberkante, wie in der Ausstellung
    for x in (.5, 1.35, 2.2, 3.0, 3.7, 4.45, 5.15, 5.85):
        spotlamp(x)
    # weiches Tageslicht von schräg links vorn und Aufhellung von oben
    area((-3.5, -7.5, 4.6), (3.0, 0, 1.7), 5.0, 3.5, 48, (.82, .90, 1.0), 'tag')
    area((6.0, -6.0, 6.5), (3.5, 0, 1.8), 6.0, 4.0, 14, (1.0, .95, .88), 'decke')
    S.view_settings.exposure = .55
    S.view_settings.look = 'AgX - High Contrast'
    racks()
    if view == 'wand':
        barrier()
        c = bpy.data.cameras.new('cam')
        o = link(bpy.data.objects.new('cam', c))
        c.lens, c.sensor_width, c.clip_start = 25, 36, .05
        o.location = (-1.55, -4.9, 1.62)
        o.rotation_euler = (Vector((3.05, 0, 1.22)) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()
        c.dof.use_dof, c.dof.aperture_fstop, c.dof.focus_distance = True, 8, 5.5
        S.camera = o
    else:
        v = VIEWS[view]
        lens = 50.0
        dist = (v['z1'] - v['z0']) * RX / RY * lens / 36.0
        camera(dist, 1.60, lens, target_z=(v['z0'] + v['z1']) / 2, cx=v['cx'], fstop=9, focus=dist - .03)
    return parts.INFO


@cached
def m_cloth(col=(.035, .026, .018)):
    """Stoffumsponnene Leitung: mattes Geflecht."""
    n = N('cloth%r' % (col,))
    w = n.new('TexWave', wave_type='BANDS', bands_direction='DIAGONAL')
    w.inputs['Scale'].default_value = 900
    w.inputs['Distortion'].default_value = 1.5
    n.link(n.tc.outputs['Object'], w.inputs['Vector'])
    g = n.noise(60, 4, .6)
    n.to(n.mix(g, col, tuple(c * 2.2 for c in col)), 'Base Color')
    n.set(rough=.85, sheen=.4)
    n.to(n.bump(w.outputs['Fac'], .5, .0005), 'Normal')
    return n.m


def busbars():
    """Kupferschienen auf Porzellanstützern über der Tafel und stoffumsponnene Leitungen, die dahinter abgehen."""
    cu = m_busbar()
    porc = m_plain('porcelain', (.72, .69, .60), 0, .12, .6)
    r = random.Random(17)
    for j, (y, z) in enumerate(((.11, ZT + .125), (.21, ZT + .215))):
        box(-.12, XEND + .12, y - .004, y + .004, z - .022, z + .022, cu, .0012, piv=(0, 0, 0), name='bus')
        x = .16 + j * .31
        while x < XEND:
            h = z - .022 - ZT - .012
            prof = [(.016, 0), (.026, .01)] + [(.03 if i % 2 else .02, .014 + (h - .03) * i / 7) for i in range(8)] + [(.014, h - .008), (.014, h)]
            lathe(prof, porc, (x, y, ZT + .012), axis='z', seg=32, name='insul')
            box(x - .02, x + .02, y - .012, y + .012, z - .026, z + .026, m_brass(.4), .002, name='clampb')
            bolt(x, z, y - .012, .006, m_brass(.3))
            x += .62
    cols = ((.035, .026, .018), (.02, .02, .022), (.05, .03, .015))
    x = .3
    while x < XEND:
        j = r.randint(0, 1)
        y, z = ((.11, ZT + .125), (.21, ZT + .215))[j]
        rr = r.choice((.007, .009, .011))
        tube([(x, y - .006, z), (x + .004, y - .03, z - .01), (x + r.uniform(-.03, .03), y - .045, z - .07), (x + r.uniform(-.02, .02), .06 + r.uniform(0, .03), ZT + .03), (x, .09, ZT - .2)], rr, m_cloth(r.choice(cols)), name='cable')
        box(x - .012, x + .012, y - .012, y - .004, z - .016, z + .016, cu, .002, name='lug')
        bolt(x, z, y - .012, .005, m_brass(.3))
        x += r.uniform(.16, .46)
    # verschnürtes Leitungsbündel entlang der Oberkante
    for i in range(5):
        y0, z0 = .05 + (i % 3) * .016, ZT + .024 + (i // 3) * .017
        tube([(x, y0 + r.uniform(-.004, .004), z0 + r.uniform(-.003, .003)) for x in [-.1 + k * .31 for k in range(22)]], .008, m_cloth(cols[i % 3]), name='bundle')
    for x in [.15 + k * .42 for k in range(15)]:
        ring(x, .066, ZT + .03, .03, .0016, m_plain('twine', (.45, .38, .25), 0, .9), 24, axis='x', name='lace')


def racks():
    """Ältere Sendergestelle der Ausstellung im Hintergrund, nur als unscharfe Kulisse."""
    g = m_plain('rackgrey', (.22, .25, .23), .1, .5)
    dk = m_plain('rackdark', (.03, .03, .03), 0, .4)
    for i, (x, y, w, h) in enumerate(((7.6, 2.6, 1.1, 2.0), (8.8, 2.6, 1.1, 2.0), (10.4, 3.4, 1.4, 1.7), (-2.6, 3.0, 1.2, 1.9))):
        box(x - w / 2, x + w / 2, y, y + .6, .05, h, g, .01, name='rack')
        for j in range(3):
            box(x - w * .38, x + w * .38, y - .012, y, .35 + j * h * .28, .35 + j * h * .28 + h * .2, dk if j != 1 else m_plain('rackpanel', (.35, .36, .33), 0, .5), .004, name='rackp')
        for k in range(4):
            cyl(x - w * .3 + k * w * .2, y - .012, h * .62, .03, .02, m_plain('nickel', (.80, .76, .70), 1.0, .16), seg=24, name='rackm')
    box(6.9, 11.5, 2.2, 3.9, 0, .04, m_plain('podest', (.05, .05, .05), 0, .5), .005, name='podest')


def barrier():
    """Glasbrüstung der Ausstellung vor der Tafel (nur in der Übersicht)."""
    en = m_plain('post', (.03, .035, .04), .4, .4)
    xs = [-.6, .9, 2.4, 3.9, 5.4, 6.9]
    for x in xs:
        cyl(x, -1.25, 0, .022, 1.12, en, 'z', 24, name='post')
        cyl(x, -1.25, 0, .07, .008, en, 'z', 32, name='foot')
    for a, b in zip(xs, xs[1:]):
        box(a + .05, b - .05, -1.256, -1.244, .12, 1.05, m_glass(), 0, name='pane')


if __name__ == '__main__':
    a = sys.argv[1:]
    view = a[0] if a else 'sender'
    build(view, needles=len(a) > 4, samples=int(a[1]) if len(a) > 1 else 64)
    lib.show(DEF)
    if len(a) > 3 and a[3] != '-':
        lib.S.view_settings.exposure = float(a[3])
    lib.S.render.resolution_percentage = int(a[2]) if len(a) > 2 else 50
    out = lib.OUT + 'probe_wand_%s.png' % view
    lib.S.render.filepath = out
    import time
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print('Bild', out, round(time.time() - t), 's,', len(lib.S.objects), 'Objekte')
