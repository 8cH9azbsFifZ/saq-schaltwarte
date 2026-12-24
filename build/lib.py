# SPDX-License-Identifier: GPL-3.0-or-later
"""Gemeinsame Werkzeuge für alle Szenen: Grundeinstellungen, Geometrie, Materialien.

Einheit ist der Meter. Die Tafel steht in der Ebene y = 0 und zeigt nach -y,
z zeigt nach oben. Alle Materialien sind prozedural; es gibt keine fremden Texturen.
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, 'tex') + '/'
OUT = os.path.join(ROOT, 'out') + '/'
os.makedirs(OUT, exist_ok=True)
RX, RY = 7680, 4320            # 8K-Master; pack.py leitet daraus das 4K-Bild und die Zoom-Kacheln ab
S = None


def reset(samples=256):
    """Leere Szene mit Cycles auf der Grafikkarte, falls vorhanden."""
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    S = bpy.context.scene
    import addon_utils
    try:
        addon_utils.enable('cycles')
    except Exception as e:
        print(e)
    S.render.engine = 'CYCLES'
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        for typ in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
            try:
                p.compute_device_type = typ
                p.get_devices()
                gpu = [d for d in p.devices if d.type == typ]
                if gpu:
                    for d in p.devices:
                        d.use = d.type == typ
                    S.cycles.device = 'GPU'
                    break
            except Exception:
                continue
    except Exception as e:
        print('keine Grafikkarte:', e)
    cy = S.cycles
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = .012
    cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'
    try:
        cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        cy.denoising_prefilter = 'ACCURATE'
    except Exception:
        pass
    cy.max_bounces = 8
    cy.diffuse_bounces = 4
    cy.glossy_bounces = 6
    cy.transmission_bounces = 8
    cy.transparent_max_bounces = 12
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.sample_clamp_indirect = 6
    cy.sample_clamp_direct = 0
    cy.filter_width = 1.5
    S.render.resolution_x, S.render.resolution_y = RX, RY
    S.render.resolution_percentage = 100
    S.render.image_settings.file_format = 'PNG'
    S.render.image_settings.color_depth = '16'
    S.render.film_transparent = False
    S.view_settings.view_transform = 'AgX'
    try:
        S.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as e:
        print(e)
    S.unit_settings.system = 'METRIC'
    return S


# ---------------------------------------------------------------- Geometrie
def link(o):
    S.collection.objects.link(o)
    return o


def mesh(name, verts, faces, m, loc=(0, 0, 0), smooth=True, ang=35):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        me.shade_smooth()
        try:
            me.set_sharp_from_angle(angle=math.radians(ang))
        except Exception as e:
            print(e)
    if m:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    return link(o)


def lathe(prof, m, loc, axis='y', seg=96, ang=35, name='lathe'):
    """Drehkörper aus Profil [(Radius, Höhe)]. axis 'y': Höhe zeigt aus der Tafel (nach -y)."""
    v, f, k = [], [], len(prof)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for r, h in prof:
            c, s = r * math.cos(a), r * math.sin(a)
            v.append({'y': (c, -h, s), 'z': (c, s, h), 'x': (h, c, s)}[axis])
    for i in range(seg):
        for j in range(k - 1):
            a, b = i * k + j, ((i + 1) % seg) * k + j
            f.append((a, b, b + 1, a + 1))
    o = mesh(name, v, f, m, loc, ang=ang)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return o


def box(x0, x1, y0, y1, z0, z1, m, bev=.002, rot=None, piv=None, seg=3, name='box'):
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    h = Vector(((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))
    p = Vector(piv) if piv else c
    v = [(c.x - p.x + sx * h.x, c.y - p.y + sy * h.y, c.z - p.z + sz * h.z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh(name, v, f, m, p)
    if bev:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = min(bev, min(h) * .9)
        b.segments = seg
        b.harden_normals = True
    if rot:
        o.rotation_euler = rot
    return o


def tube(pts, r, m, cyc=False, res=6, name='tube', smooth=True):
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions = '3D'
    c.bevel_depth = r
    c.bevel_resolution = res
    c.use_fill_caps = True
    s = c.splines.new('NURBS' if smooth and len(pts) > 3 and not cyc else 'POLY')
    s.points.add(len(pts) - 1)
    for q, p in zip(s.points, pts):
        q.co = (*p, 1)
    s.use_cyclic_u = cyc
    if s.type == 'NURBS':
        s.use_endpoint_u = True
        s.order_u = 3
        s.resolution_u = 6
    s.use_smooth = True
    if m:
        c.materials.append(m)
    return link(bpy.data.objects.new(name, c))


def ring(x, y, z, R, r, m, seg=128, axis='y', name='ring'):
    """Wulstring (Torus) in der Tafelebene um (x, z)."""
    if axis == 'y':
        pts = [(x + R * math.cos(2 * math.pi * i / seg), y, z + R * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    elif axis == 'x':
        pts = [(x, y + R * math.cos(2 * math.pi * i / seg), z + R * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    else:
        pts = [(x + R * math.cos(2 * math.pi * i / seg), y + R * math.sin(2 * math.pi * i / seg), z) for i in range(seg)]
    return tube(pts, r, m, True, name=name, smooth=False)


def plane_xz(x, y, z, w, h, m, name='plane', uv=True):
    """Rechteck in der Tafelebene, Normale nach -y, mit UV 0..1."""
    v = [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]
    o = mesh(name, v, [(0, 1, 2, 3)], m, (x, y, z), False)
    if uv:
        l = o.data.uv_layers.new()
        for lp in o.data.loops:
            c = o.data.vertices[lp.vertex_index].co
            l.data[lp.index].uv = (c.x / w + .5, c.z / h + .5)
    return o


def disc_xz(x, y, z, R, m, n=128, name='disc', uvR=None):
    """Kreisscheibe in der Tafelebene mit UV über das umschließende Quadrat (Kantenlänge 2*uvR)."""
    uvR = uvR or R
    v = [(0, 0, 0)] + [(R * math.cos(2 * math.pi * i / n), 0, R * math.sin(2 * math.pi * i / n)) for i in range(n)]
    f = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    o = mesh(name, v, f, m, (x, y, z), False)
    l = o.data.uv_layers.new()
    for lp in o.data.loops:
        c = o.data.vertices[lp.vertex_index].co
        l.data[lp.index].uv = (c.x / (2 * uvR) + .5, c.z / (2 * uvR) + .5)
    return o


def outline_plate(outer, holes, thick, m, loc, bev=.0006, name='plate'):
    """Platte in der Tafelebene aus Umriss und Löchern [(x, z)], Dicke nach -y."""
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions = '2D'
    c.fill_mode = 'BOTH'
    for pts in [outer] + list(holes):
        s = c.splines.new('POLY')
        s.points.add(len(pts) - 1)
        for q, p in zip(s.points, pts):
            q.co = (p[0], p[1], 0, 1)
        s.use_cyclic_u = True
    c.extrude = thick / 2
    c.bevel_depth = bev
    c.bevel_resolution = 2
    if m:
        c.materials.append(m)
    o = link(bpy.data.objects.new(name, c))
    o.rotation_euler = (math.pi / 2, 0, 0)   # Kurvenebene xy -> Tafelebene xz
    o.location = (loc[0], loc[1] - thick / 2, loc[2])
    return o


def arc(cx, cz, r, a0, a1, n=32):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def text3d(txt, x, y, z, size, m, depth=.0006, font=None, align='CENTER', name='text'):
    """Erhabene Schrift in der Tafelebene."""
    c = bpy.data.curves.new(name, 'FONT')
    c.body = txt
    c.size = size
    c.extrude = depth
    c.align_x = align
    c.align_y = 'CENTER'
    if font:
        c.font = bpy.data.fonts.load(font, check_existing=True)
    if m:
        c.materials.append(m)
    o = link(bpy.data.objects.new(name, c))
    o.rotation_euler = (math.pi / 2, 0, 0)
    o.location = (x, y, z)
    return o


def track(fn, *a, **k):
    """Ruft fn auf und gibt alle dabei entstandenen Objekte zurück."""
    b = set(S.objects)
    fn(*a, **k)
    return [o for o in S.objects if o not in b]


def proj(x, y, z):
    v = world_to_camera_view(S, S.camera, Vector((x, y, z)))
    return [round(v.x * RX, 1), round((1 - v.y) * RY, 1)]



class tag:
    """Alle im Block erzeugten Objekte gehören zum Zustand k des Bedienelements id.

    render.py blendet je Aufnahme die Objekte aller anderen Zustände aus. So wird die Szene
    nur einmal gebaut, und jeder Zustand kommt aus genau derselben Beleuchtung."""

    def __init__(self, id, k):
        self.id, self.k = id, k

    def __enter__(self):
        self.b = set(S.objects)
        return self

    def __exit__(self, *a):
        for o in S.objects:
            if o not in self.b and 'ctl' not in o:
                o['ctl'], o['st'] = self.id, self.k


def show(state, default=None):
    """Zeigt je Bedienelement nur den Zustand aus state (sonst den aus default, sonst 0)."""
    default = default or {}
    for o in S.objects:
        if 'ctl' in o:
            o.hide_render = o['st'] != state.get(o['ctl'], default.get(o['ctl'], 0))


def bbox(objs):
    """Achsparalleler Rahmen (zwei Ecken) um Objekte, in Weltkoordinaten."""
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in objs:
        e = o.evaluated_get(dg)
        if o.type == 'MESH':
            pts = [Vector(c) for c in e.bound_box]
        elif o.type in ('CURVE', 'FONT'):        # Kurven haben vor dem Rendern keinen brauchbaren Rahmen
            me = e.to_mesh()
            pts = [v.co.copy() for v in me.vertices]
            e.to_mesh_clear()
        else:
            continue
        for c in pts:
            w = e.matrix_world @ c
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return tuple(lo), tuple(hi)


def proj_box(pts, pad=0):
    """Rahmen in Bildpunkten um 3D-Punkte: (x, y, w, h), auf das Bild begrenzt."""
    q = [proj(*p) for p in pts]
    x0, x1 = min(a[0] for a in q) - pad, max(a[0] for a in q) + pad
    y0, y1 = min(a[1] for a in q) - pad, max(a[1] for a in q) + pad
    x0, y0, x1, y1 = max(0, math.floor(x0)), max(0, math.floor(y0)), min(RX, math.ceil(x1)), min(RY, math.ceil(y1))
    return x0, y0, x1 - x0, y1 - y0


def corners(lo, hi):
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]

# ---------------------------------------------------------------- Materialien
MATS = {}


class N:
    """Kleine Hilfe zum Verdrahten von Shader-Knoten."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        try:
            self.m.use_nodes = True
        except Exception:
            pass
        self.t = self.m.node_tree
        self.n = self.t.nodes
        self.b = next((x for x in self.n if x.type == 'BSDF_PRINCIPLED'), None)
        self.o = next((x for x in self.n if x.type == 'OUTPUT_MATERIAL'), None)
        if self.b is None:
            self.b = self.n.new('ShaderNodeBsdfPrincipled')
            self.o = self.n.new('ShaderNodeOutputMaterial')
            self.t.links.new(self.b.outputs[0], self.o.inputs[0])
        self.tc = self.n.new('ShaderNodeTexCoord')

    def new(self, typ, **k):
        x = self.n.new('ShaderNode' + typ)
        for a, v in k.items():
            if a in ('operation', 'blend_type', 'data_type', 'interpolation', 'noise_dimensions', 'feature', 'distance', 'wave_type', 'bands_direction', 'wave_profile', 'clamp', 'use_clamp', 'invert', 'musgrave_type', 'noise_type', 'normalize', 'space', 'vector_type'):
                setattr(x, a, v)
            else:
                x.inputs[a].default_value = v
        return x

    def link(self, a, b):
        self.t.links.new(a, b)

    def set(self, **k):
        I = self.b.inputs
        for a, v in k.items():
            name = {'col': 'Base Color', 'metal': 'Metallic', 'rough': 'Roughness', 'coat': 'Coat Weight', 'coatr': 'Coat Roughness', 'ior': 'IOR', 'spec': 'Specular IOR Level', 'sheen': 'Sheen Weight', 'trans': 'Transmission Weight', 'emit': 'Emission Color', 'es': 'Emission Strength', 'aniso': 'Anisotropic'}[a]
            I[name].default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v
        return self

    def coords(self, scale=(1, 1, 1), obj=True):
        mp = self.new('Mapping')
        mp.inputs['Scale'].default_value = scale
        self.link(self.tc.outputs['Object' if obj else 'Generated'], mp.inputs['Vector'])
        return mp.outputs[0]

    def noise(self, scale, detail=6, rough=.6, vec=None, dist=0):
        t = self.new('TexNoise')
        t.inputs['Scale'].default_value = scale
        t.inputs['Detail'].default_value = detail
        t.inputs['Roughness'].default_value = rough
        t.inputs['Distortion'].default_value = dist
        self.link(vec or self.tc.outputs['Object'], t.inputs['Vector'])
        return t.outputs[0]

    def ramp(self, src, stops):
        """stops: [(pos, wert oder farbe)]"""
        r = self.new('ValToRGB')
        e = r.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for el, (p, c) in zip(e, stops):
            el.position = p
            el.color = (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        self.link(src, r.inputs[0])
        return r.outputs[0]

    def math(self, op, a, b=None, clamp=False):
        m = self.new('Math')
        m.operation = op
        m.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                self.link(v, m.inputs[i])
        return m.outputs[0]

    def mix(self, fac, a, b, mode='MIX'):
        m = self.new('MixRGB')
        m.blend_type = mode
        for i, v in zip((0, 1, 2), (fac, a, b)):
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            elif isinstance(v, tuple):
                m.inputs[i].default_value = (*v, 1)
            else:
                self.link(v, m.inputs[i])
        return m.outputs[0]

    def bump(self, height, strength=.3, dist=.001, normal=None):
        u = self.new('Bump')
        u.inputs['Strength'].default_value = strength
        u.inputs['Distance'].default_value = dist
        self.link(height, u.inputs['Height'])
        if normal:
            self.link(normal, u.inputs['Normal'])
        return u.outputs[0]

    def to(self, src, name):
        self.link(src, self.b.inputs[name])
        return self


def cached(fn):
    def w(*a, **kw):
        k = fn.__name__ + repr(a) + repr(sorted(kw.items()))
        if k not in MATS:
            MATS[k] = fn(*a, **kw)
        return MATS[k]
    return w


def dirt(n, scale=3.0):
    """Großflächige Unregelmäßigkeit 0..1: Staub, Wischspuren."""
    a = n.noise(scale, 5, .65)
    b = n.noise(scale * 7, 4, .5)
    return n.math('ADD', n.math('MULTIPLY', a, .7), n.math('MULTIPLY', b, .3))


@cached
def m_panel():
    """Schwarze Schalttafel: seidenglänzend geölt, senkrechte Wischspuren, Staub, leicht wellig."""
    n = N('panel')
    d = dirt(n, 2.2)
    streak = n.noise(9, 3, .5, n.coords((14, 14, .35)))        # senkrechte Schlieren
    fine = n.noise(260, 3, .5)
    col = n.mix(n.ramp(n.noise(1.6, 3, .5), [(.3, 0.0), (.8, 1.0)]), (.0056, .0058, .0064), (.0080, .0081, .0086))
    col = n.mix(n.math('MULTIPLY', n.ramp(streak, [(.45, 0.0), (.8, 1.0)]), .16), col, (.017, .017, .018))
    geo = n.new('NewGeometry')
    wear = n.math('MULTIPLY', n.ramp(geo.outputs['Pointiness'], [(.52, 0.0), (.58, 1.0)]), n.ramp(n.noise(40, 5, .7), [(.4, 0.0), (.6, 1.0)]))
    scr = n.ramp(n.noise(55, 2, .4, n.coords((1, 1, 90)), 2.5), [(.71, 0.0), (.74, 1.0)])     # feine waagrechte Kratzer
    col = n.mix(n.math('MULTIPLY', scr, .5), col, (.05, .05, .052))
    col = n.mix(n.math('MULTIPLY', n.ramp(geo.outputs['Pointiness'], [(.62, 0.0), (.75, 1.0)]), .5), col, (.06, .06, .062))
    n.to(col, 'Base Color')
    r = n.math('ADD', n.math('MULTIPLY', n.noise(1.6, 3, .5), .08), n.math('MULTIPLY', streak, .06))
    n.to(n.math('ADD', r, .34), 'Roughness')
    n.set(spec=.30)
    wave = n.noise(1.3, 2, .5)
    h = n.math('ADD', n.math('MULTIPLY', fine, .85), n.math('MULTIPLY', n.noise(38, 4, .6), .15))
    n.to(n.bump(h, .035, .0004, n.bump(wave, .06, .02)), 'Normal')
    return n.m


@cached
def m_wrinkle():
    """Schrumpflack der Instrumentenfront."""
    n = N('wrinkle')
    v = n.new('TexVoronoi')
    v.inputs['Scale'].default_value = 1500
    n.link(n.tc.outputs['Object'], v.inputs['Vector'])
    f = n.noise(900, 2, .5)
    h = n.math('ADD', n.math('MULTIPLY', v.outputs['Distance'], .6), n.math('MULTIPLY', f, .4))
    d = dirt(n, 14)
    n.to(n.mix(n.ramp(d, [(.4, 0.0), (.8, 1.0)]), (.013, .013, .014), (.03, .029, .028)), 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', d, .2), .42), 'Roughness')
    n.to(n.bump(h, .55, .0005), 'Normal')
    n.set(spec=.4)
    return n.m


@cached
def m_enamel():
    """Schwarzer Einbrennlack der Gehäuse: glänzend, Staub auf den Oberseiten."""
    n = N('enamel')
    d = dirt(n, 9)
    geo = n.new('NewGeometry')
    sep = n.new('SeparateXYZ')
    n.link(geo.outputs['Normal'], sep.inputs[0])
    dust = n.math('MULTIPLY', n.ramp(sep.outputs['Z'], [(.35, 0.0), (.95, 1.0)]), n.ramp(n.noise(40, 4, .7), [(.2, .35), (.8, 1.0)]))
    col = n.mix(n.ramp(d, [(.45, 0.0), (.85, 1.0)]), (.006, .006, .007), (.026, .025, .024))
    col = n.mix(n.math('MULTIPLY', dust, .6), col, (.13, .125, .115))
    wear = n.math('MULTIPLY', n.ramp(geo.outputs['Pointiness'], [(.60, 0.0), (.72, 1.0)]), n.ramp(n.noise(90, 5, .7), [(.42, 0.0), (.62, 1.0)]))
    n.to(n.mix(wear, col, (.24, .21, .18)), 'Base Color')        # an den Kanten scheint das Metall durch
    n.to(wear, 'Metallic')
    n.to(n.math('ADD', n.math('ADD', n.math('MULTIPLY', d, .28), n.math('MULTIPLY', dust, .5)), .14), 'Roughness')
    n.to(n.bump(n.noise(120, 4, .6), .05, .0004), 'Normal')
    n.set(coat=.35, coatr=.12)
    return n.m


@cached
def m_copper(tarnish=.55):
    """Angelaufenes Kupfer der Zierringe."""
    n = N('copper%.2f' % tarnish)
    d = n.noise(60, 6, .7)
    k = n.ramp(d, [(.5 - tarnish * .35, 0.0), (.9 - tarnish * .3, 1.0)])
    n.to(n.mix(k, (.78, .33, .12), (.15, .07, .03)), 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', k, .28), .24), 'Roughness')
    n.to(n.math('SUBTRACT', 1.0, n.math('MULTIPLY', k, .35)), 'Metallic')
    n.to(n.bump(n.noise(400, 3, .5), .12, .0002), 'Normal')
    return n.m


@cached
def m_busbar():
    """Gezogene Kupferschiene: durchgehend metallisch, längs gestreift, großflächig braun angelaufen."""
    n = N('busbar')
    v = n.coords((.6, 30, 30))
    st = n.noise(8, 4, .55, vec=v)
    lf = n.noise(2.4, 3, .5)
    k = n.ramp(n.math('ADD', n.math('MULTIPLY', st, .45), n.math('MULTIPLY', lf, .55)), [(.36, 0.0), (.70, 1.0)])
    n.to(n.mix(k, (.80, .34, .13), (.40, .17, .07)), 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', k, .16), .24), 'Roughness')
    n.set(metal=1.0)
    n.to(n.bump(n.noise(50, 2, .5, vec=v), .05, .0003), 'Normal')
    return n.m


@cached
def m_brass(tarnish=.4):
    n = N('brass%.2f' % tarnish)
    d = n.noise(45, 6, .7)
    k = n.ramp(d, [(.5 - tarnish * .3, 0.0), (.95 - tarnish * .3, 1.0)])
    n.to(n.mix(k, (.80, .58, .25), (.26, .17, .07)), 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', k, .3), .2), 'Roughness')
    n.to(n.math('SUBTRACT', 1.0, n.math('MULTIPLY', k, .3)), 'Metallic')
    n.to(n.bump(n.noise(300, 3, .5), .1, .0002), 'Normal')
    return n.m


@cached
def m_steel(rough=.3):
    n = N('steel%.2f' % rough)
    d = n.noise(70, 5, .6)
    n.set(col=(.56, .57, .58), metal=1.0)
    n.to(n.math('ADD', n.math('MULTIPLY', d, .2), rough - .08), 'Roughness')
    n.to(n.bump(n.noise(500, 2, .5), .08, .0002), 'Normal')
    return n.m


@cached
def m_bakelite():
    """Schwarzbraunes Pressmaterial der Griffe."""
    n = N('bakelite')
    d = dirt(n, 25)
    n.to(n.mix(d, (.012, .009, .008), (.035, .022, .016)), 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', d, .2), .12), 'Roughness')
    n.set(coat=.5, coatr=.1)
    return n.m


@cached
def m_plain(name, col, metal=0.0, rough=.5, coat=0.0, emit=None, es=0.0):
    n = N(name)
    n.set(col=col, metal=metal, rough=rough, coat=coat)
    if emit:
        n.set(emit=emit, es=es)
    return n.m


@cached
def m_image(path, rough=.5, coat=0.0, aged=.5, name=None, spec=None, gain=1.0):
    """Bedruckte Fläche (Zifferblatt, Schild) mit leichter Vergilbung.

    spec: Glanz der Oberfläche (klein = matt, die Druckfarbe bleibt unter starkem Licht schwarz).
    gain: Helligkeit des Blatts (unter 1, damit es im Strahlerlicht nicht ausbrennt)."""
    n = N(name or os.path.basename(path))
    t = n.new('TexImage')
    t.image = bpy.data.images.load(path, check_existing=True)
    t.interpolation = 'Cubic'
    t.extension = 'EXTEND'
    n.link(n.tc.outputs['UV'], t.inputs['Vector'])
    d = dirt(n, 30)
    tint = n.mix(n.math('MULTIPLY', d, aged), (1, 1, 1), (.80, .72, .56))
    col = n.mix(1.0, t.outputs[0], tint, 'MULTIPLY')
    if gain != 1.0:
        col = n.mix(1.0, col, (gain, gain, gain), 'MULTIPLY')
    n.to(col, 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', d, .15), rough - .07), 'Roughness')
    n.set(coat=coat, coatr=.15)
    if spec is not None:
        n.set(spec=spec)
    return n.m


@cached
def m_glass(k=.95):
    """Dünnes Fensterglas: spiegelt nach Fresnel, sonst durchsichtig, mit Wischschleier.

    k: Stärke der Spiegelung; die Instrumente nehmen weniger, damit die Skala lesbar bleibt."""
    n = N('glass' if k == .95 else 'glass%d' % round(k * 100))
    tr = n.n.new('ShaderNodeBsdfTransparent')
    gl = n.n.new('ShaderNodeBsdfGlossy')
    d = dirt(n, 40)
    n.link(n.math('ADD', n.math('MULTIPLY', n.ramp(d, [(.5, 0.0), (.9, 1.0)]), .08), .012), gl.inputs['Roughness'])
    fr = n.n.new('ShaderNodeFresnel')
    fr.inputs[0].default_value = 1.5
    mx = n.n.new('ShaderNodeMixShader')
    n.link(n.math('ADD', n.math('MULTIPLY', fr.outputs[0], k), n.math('MULTIPLY', n.ramp(d, [(.55, 0.0), (.95, 1.0)]), .025 * k / .95)), mx.inputs[0])
    n.link(tr.outputs[0], mx.inputs[1])
    n.link(gl.outputs[0], mx.inputs[2])
    n.link(mx.outputs[0], n.o.inputs[0])
    return n.m


@cached
def m_castblack():
    """Schwarz gestrichener Guss der Maschine: Pinsellack, Staub auf den Oberseiten."""
    n = N('castblack')
    d = dirt(n, 1.6)
    geo = n.new('NewGeometry')
    sep = n.new('SeparateXYZ')
    n.link(geo.outputs['Normal'], sep.inputs[0])
    top = n.ramp(sep.outputs['Z'], [(.55, 0.0), (.95, 1.0)])
    dust = n.math('MULTIPLY', top, n.ramp(n.noise(5, 5, .7), [(.3, 0.2), (.8, 1.0)]))
    col = n.mix(n.ramp(d, [(.35, 0.0), (.8, 1.0)]), (.0085, .0085, .009), (.02, .02, .021))
    n.to(n.mix(n.math('MULTIPLY', dust, .55), col, (.11, .105, .095)), 'Base Color')
    n.to(n.math('ADD', n.math('ADD', n.math('MULTIPLY', d, .25), n.math('MULTIPLY', dust, .45)), .2), 'Roughness')
    h = n.math('ADD', n.math('MULTIPLY', n.noise(55, 5, .65), .6), n.math('MULTIPLY', n.noise(420, 2, .5), .4))
    n.to(n.bump(h, .22, .0012), 'Normal')
    n.set(coat=.12, coatr=.2)
    return n.m


@cached
def m_floor():
    """Bodenplatten aus Naturstein in wechselnden warmen Farben (Rost, Ocker, Grau), seidenmatt, mit Fugen."""
    n = N('floor')
    br = n.new('TexBrick')
    br.offset = .5
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = .004
    br.inputs['Mortar Smooth'].default_value = .2
    br.inputs['Brick Width'].default_value = .6
    br.inputs['Row Height'].default_value = .3
    br.inputs['Color1'].default_value = (0, 0, 0, 1)
    br.inputs['Color2'].default_value = (1, 1, 1, 1)
    br.inputs['Mortar'].default_value = (.5, .5, .5, 1)
    n.link(n.tc.outputs['Object'], br.inputs['Vector'])
    # zufällige Farbe je Platte über Voronoi-Zellen im Plattenraster
    vz = n.new('TexWhiteNoise')
    vz.noise_dimensions = '2D'
    snap = n.new('VectorMath')
    snap.operation = 'SNAP'
    snap.inputs[1].default_value = (.3, .3, 1)
    n.link(n.tc.outputs['Object'], snap.inputs[0])
    n.link(snap.outputs[0], vz.inputs['Vector'])
    pal = n.ramp(vz.outputs['Value'], [(0, (.27, .25, .23)), (.25, (.34, .24, .18)), (.45, (.40, .25, .18)), (.62, (.22, .25, .24)), (.8, (.38, .31, .24)), (1, (.26, .24, .22))])
    vein = n.noise(3.5, 9, .72, dist=1.6)
    col = n.mix(n.math('MULTIPLY', n.ramp(vein, [(.42, 0.0), (.62, 1.0)]), .5), pal, n.mix(.5, pal, (.5, .47, .42)))
    col = n.mix(br.outputs['Fac'], col, (.06, .058, .055))
    n.to(col, 'Base Color')
    n.to(n.math('ADD', n.math('MULTIPLY', br.outputs['Fac'], .5), n.math('ADD', n.math('MULTIPLY', n.noise(2.5, 4, .6), .22), .20)), 'Roughness')
    n.to(n.bump(n.math('SUBTRACT', n.math('MULTIPLY', n.noise(12, 6, .7), .15), br.outputs['Fac']), .25, .002), 'Normal')
    n.set(spec=.5)
    return n.m


@cached
def m_plaster(col=(.72, .7, .64)):
    """Verputzte Wand: fleckig, stellenweise abgewaschen."""
    n = N('plaster%r' % (col,))
    d = n.noise(.9, 8, .7, dist=.2)
    k = n.ramp(d, [(.3, 0.0), (.8, 1.0)])
    n.to(n.mix(k, col, tuple(c * .9 for c in col)), 'Base Color')
    n.set(rough=.9)
    n.to(n.bump(n.math('ADD', n.math('MULTIPLY', n.noise(30, 6, .7), .6), n.math('MULTIPLY', d, .4)), .5, .004), 'Normal')
    return n.m


@cached
def m_whitepaint():
    n = N('whitepaint')
    n.set(col=(.78, .78, .76), rough=.45)
    n.to(n.bump(n.noise(60, 4, .6), .1, .0008), 'Normal')
    return n.m


def emitter(name, col, strength):
    n = N(name)
    e = n.n.new('ShaderNodeEmission')
    e.inputs[0].default_value = (*col, 1)
    e.inputs[1].default_value = strength
    n.link(e.outputs[0], n.o.inputs[0])
    return n.m


# ---------------------------------------------------------------- Kleinteile
def bolt(x, z, y=0, r=.011, m=None, seed=None):
    """Tafelschraube mit Hutmutter."""
    m = m or m_enamel()
    a = (seed if seed is not None else random.random()) * math.pi / 3
    v, f = [], []
    for k, (rr, h) in enumerate(((r, 0), (r, r * .7), (r * .82, r * .9))):
        for i in range(6):
            t = a + i * math.pi / 3
            v.append((x + rr * math.cos(t), y - h, z + rr * math.sin(t)))
    for k in range(2):
        for i in range(6):
            f.append((k * 6 + i, k * 6 + (i + 1) % 6, (k + 1) * 6 + (i + 1) % 6, (k + 1) * 6 + i))
    o = mesh('nut', v, f, m, smooth=False)
    lathe([(r * .8, r * .85), (r * .78, r * 1.25), (r * .6, r * 1.6), (r * .3, r * 1.8), (0, r * 1.85)], m, (x, y, z), seg=24, ang=60, name='cap')
    lathe([(r * 1.25, 0), (r * 1.25, r * .12), (0, r * .12)], m, (x, y, z), seg=24, name='washer')
    return o


def screw(x, z, y=0, r=.004, m=None):
    """Schlitzschraube mit Linsenkopf."""
    m = m or m_brass()
    lathe([(r, 0), (r, r * .25), (r * .8, r * .5), (r * .4, r * .65), (0, r * .7)], m, (x, y, z), seg=20, name='screw')
    box(x - r * .85, x + r * .85, y - r * .75, y - r * .45, z - r * .12, z + r * .12, m_plain('slot', (.01, .01, .01), 0, .6), 0, rot=(0, random.uniform(0, 3), 0), name='slot')


# ---------------------------------------------------------------- Raum und Licht
def room(depth=14.0, width=26.0, height=8.5, windows=True, floor_y1=1.5):
    """Sendesaal um die Tafel herum: Boden, Decke, Fensterwand hinter der Kamera.

    Der Raum sorgt für glaubhafte Spiegelungen im Glas und im Lack und für das weiche
    Tageslicht. Die Fenster leuchten selbst (Himmelslicht), dazu kommt die Sonne."""
    box(-width / 2, width / 2, -depth, floor_y1, -.3, 0, m_floor(), 0, name='floor')
    box(-width / 2, width / 2, -depth, floor_y1, height, height + .3, m_whitepaint(), 0, name='ceil')
    box(-width / 2, width / 2, -depth - .4, -depth, 0, height, m_plaster(), 0, name='wall_front')
    box(-width / 2 - .4, -width / 2, -depth, floor_y1, 0, height, m_plaster(), 0, name='wall_l')
    box(width / 2, width / 2 + .4, -depth, floor_y1, 0, height, m_plaster(), 0, name='wall_r')
    box(-width / 2, width / 2, floor_y1, floor_y1 + .4, 0, height, m_plaster(), 0, name='wall_back')
    # Deckenträger
    for i in range(-3, 4):
        box(i * 3.4 - .1, i * 3.4 + .1, -depth, floor_y1, height - .45, height, m_whitepaint(), .01, name='beam')
    sky = emitter("sky", (.80, .90, 1.0), 4.0)
    if windows:
        # hohe Fenster in der Wand gegenüber der Tafel und links
        for i in range(-3, 4):
            cx = i * 3.4 + 1.7
            for a, b in ((1.1, 4.4), (5.6, 7.4)):
                box(cx - .95, cx + .95, -depth + .001, -depth + .03, a, b, sky, 0, name='win')
                for q in (-1, 0, 1):   # Sprossen
                    box(cx + q * .63 - .025, cx + q * .63 + .025, -depth + .03, -depth + .07, a, b, m_whitepaint(), 0, name='bar')
                for zz in [a + (b - a) * j / 4 for j in range(5)]:
                    box(cx - .95, cx + .95, -depth + .03, -depth + .07, zz - .025, zz + .025, m_whitepaint(), 0, name='bar')
        for j in range(3):
            cy = -depth + 2.2 + j * 3.6
            box(-width / 2 + .001, -width / 2 + .03, cy - 1.0, cy + 1.0, 1.1, 4.4, sky, 0, name='win')
            for q in (-1, 0, 1):
                box(-width / 2 + .03, -width / 2 + .07, cy + q * .66 - .025, cy + q * .66 + .025, 1.1, 4.4, m_whitepaint(), 0, name='bar')
    w = bpy.data.worlds.new('w')
    S.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = next((x for x in w.node_tree.nodes if x.type == 'BACKGROUND'), None)
    bg.inputs[0].default_value = (.6, .7, .9, 1)
    bg.inputs[1].default_value = .05


def area(loc, to, sx, sy, energy, col=(1, 1, 1), name='area', spread=None):
    l = bpy.data.lights.new(name, 'AREA')
    l.shape = 'RECTANGLE'
    l.size, l.size_y, l.energy, l.color = sx, sy, energy, col
    if spread is not None:
        l.spread = math.radians(spread)
    o = link(bpy.data.objects.new(name, l))
    o.location = loc
    o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def spot(loc, to, energy, col=(1, .78, .55), size=50, blend=.6, r=.03, name='spot'):
    l = bpy.data.lights.new(name, 'SPOT')
    l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = energy, col, math.radians(size), blend, r
    o = link(bpy.data.objects.new(name, l))
    o.location = loc
    o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def camera(dist, cz, lens, target_z=None, shift=True, fstop=None, focus=None, cx=0.0, sensor=36.0):
    """Kamera vor der Tafel. Mit shift bleibt sie waagrecht, das Bild wird nach oben/unten verschoben
    (stürzende Linien wie bei einer Fachkamera vermieden)."""
    c = bpy.data.cameras.new('cam')
    o = link(bpy.data.objects.new('cam', c))
    c.sensor_width = sensor
    c.lens = lens
    o.location = (cx, -dist, cz)
    if shift:
        o.rotation_euler = (math.pi / 2, 0, 0)
        if target_z is not None:
            # Bildmitte auf target_z legen
            c.shift_y = (target_z - cz) / dist * lens / sensor
    else:
        o.rotation_euler = (Vector((cx, 0, target_z if target_z is not None else cz)) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()
    if fstop:
        c.dof.use_dof = True
        c.dof.aperture_fstop = fstop
        c.dof.focus_distance = focus or dist
    c.clip_start = .05
    c.clip_end = 200
    S.camera = o
    return o
