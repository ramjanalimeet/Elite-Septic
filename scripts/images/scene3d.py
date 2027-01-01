"""Building blocks for the 3D hero scenes: materials, ground, plants, buildings, septic parts, machines.

Units are metres. The camera looks along +y; the ground is cut open at y = 0 so the septic
system is visible below the lawn. Everything is modelled here from scratch.
"""
import math

import bpy  # first: it provides bmesh and mathutils
import bmesh
import numpy as np
from mathutils import Matrix, Vector

RNG = np.random.default_rng(7)
MATS = {}


def reset(seed=7):
    global RNG
    bpy.ops.wm.read_factory_settings(use_empty=True)
    RNG = np.random.default_rng(seed)
    MATS.clear()


# ---------- materials ----------
def rgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def mat(name, color, rough=.6, metal=0, color2=None, scale=6, bump=0, bscale=60, emit=0, alpha=1, trans=0, tex='noise', stretch=(1, 1, 1), coat=0):
    """Principled material, optionally blending two colours through a procedural texture."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = rgb(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Alpha'].default_value = alpha
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = rgb(color)
        b.inputs['Emission Strength'].default_value = emit
    if color2 or bump:
        tc, mp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = stretch
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    if color2:
        if tex == 'brick':  # the texture works in the x-y plane, so turn it to face the camera
            mp.inputs['Rotation'].default_value = (math.pi / 2, 0, 0)
            t = nt.nodes.new('ShaderNodeTexBrick')
            t.inputs['Color1'].default_value = rgb(color)
            t.inputs['Color2'].default_value = rgb(color2)
            t.inputs['Mortar'].default_value = rgb('b9b0a2')
            t.inputs['Scale'].default_value = scale
            t.inputs['Mortar Size'].default_value = .012
            t.inputs['Brick Width'].default_value = .5
            t.inputs['Row Height'].default_value = .17
            nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
            nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        else:
            t = nt.nodes.new('ShaderNodeTexNoise')
            t.inputs['Scale'].default_value = scale
            t.inputs['Detail'].default_value = 8
            t.inputs['Roughness'].default_value = .65
            r = nt.nodes.new('ShaderNodeValToRGB')
            r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .35, .65
            r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = rgb(color), rgb(color2)
            nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
            nt.links.new(t.outputs['Fac'], r.inputs['Fac'])
            nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = bscale
        n.inputs['Detail'].default_value = 6
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = .05
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
        nt.links.new(n.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    MATS[name] = m
    return m


def soil(tone='brown'):
    a, b = {'brown': ('3a281b', '735640'), 'red': ('5a2412', 'a9532b'), 'sand': ('7a5a38', 'c29a66')}[tone]
    return mat('soil-' + tone, a, .95, color2=b, scale=1.6, bump=.9, bscale=5, stretch=(1, 1, 2.2))


concrete = lambda: mat('concrete', '8f8d86', .85, color2='b7b4ab', scale=3, bump=.25, bscale=30)
pvc = lambda: mat('pvc', 'f1f1ec', .28, coat=.3)
green = lambda: mat('lid', '1c6a46', .42, color2='227a52', scale=20)
steel = lambda: mat('steel', '9aa0a3', .3, 1)
dark = lambda: mat('dark', '17191a', .5)
yellow = lambda: mat('yellow', 'f0ae14', .35, color2='e5a310', scale=3, coat=.4)
white = lambda: mat('white', 'f0f0ec', .5)


# ---------- meshes ----------
def add(mesh, name, material=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    if material:
        mesh.materials.append(material)
    if smooth:
        mesh.shade_smooth()
    return o


def box(size, loc, material, bevel=.02, rot=(0, 0, 0), name='box'):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * .45), segments=2, affect='EDGES')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return add(me, name, material, loc, rot)


def prism(pts, depth, loc, material, axis='y', bevel=.02, name='prism', rot=(0, 0, 0)):
    """Extrudes a polygon given in the x-z plane along y."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return add(me, name, material, loc, rot)


def tube(pts, r, material, name='tube', inner=None):
    """Smooth pipe through the given points."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = r, 8, True
    sp = cu.splines.new('POLY')
    pts = [Vector(p) for p in pts]
    fine = [pts[0]]
    for i in range(1, len(pts) - 1):  # round the corners
        a, p, b = pts[i - 1], pts[i], pts[i + 1]
        d = min(r * 2.2, (p - a).length / 2, (b - p).length / 2)
        s, t = p + (a - p).normalized() * d, p + (b - p).normalized() * d
        fine += [s * (1 - u) ** 2 + p * 2 * u * (1 - u) + t * u * u for u in np.linspace(0, 1, 9)]
    fine.append(pts[-1])
    sp.points.add(len(fine) - 1)
    for q, p in zip(sp.points, fine):
        q.co = (*p, 1)
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    cu.materials.append(material)
    sp.use_smooth = True
    return o


def cyl(r, h, loc, material, rot=(0, 0, 0), r2=None, seg=48, bevel=.01, name='cyl'):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if bevel:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .9], offset=bevel, segments=2, affect='EDGES')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = add(me, name, material, loc, rot, smooth=True)
    me.set_sharp_from_angle(angle=.6)
    return o


def sphere(r, loc, material, sub=3, scale=(1, 1, 1), name='sphere'):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = add(me, name, material, loc, smooth=True)
    o.scale = scale
    return o


def raw(verts, faces, name, material):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist() if hasattr(verts, 'tolist') else verts, [], faces.tolist() if hasattr(faces, 'tolist') else faces)
    me.materials.append(material)
    return me


def instance(mesh, loc, rot=(0, 0, 0), scale=1):
    o = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    o.scale = (scale,) * 3 if np.isscalar(scale) else scale
    return o


def rocks(n, xr, yr, zr, size, material, sub=1):
    """Irregular stones scattered in a box; one joined mesh."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    base = np.array([v.co[:] for v in bm.verts])
    faces = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    V, F = [], []
    for i in range(n):
        s = RNG.uniform(*size) * RNG.uniform(.6, 1.2, 3)
        a = RNG.uniform(0, 6.3)
        rot = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        V.append((base * (1 + RNG.normal(0, .12, (len(base), 1))) * s) @ rot + [RNG.uniform(*xr), RNG.uniform(*yr), RNG.uniform(*zr)])
        F.append(faces + i * len(base))
    return add(raw(np.vstack(V), np.vstack(F), 'rocks', material), 'rocks')


# ---------- ground ----------
def lump(x, y):
    return .05 * np.sin(x * .9 + 1) * np.cos(y * .7) + .03 * np.sin(x * 2.3 + y * 1.7)


def ground(tone='brown', depth=4.2, hole=None, grass=170000, dry=0, xr=(-16, 16)):
    """Lawn with a cut face at y = 0. hole = (x0, x1, y1, floor z) leaves an open excavation."""
    s = soil(tone)
    lawn = mat('lawn', '4a6824', .95, color2='64852f', scale=.5)
    spans = [(xr[0], xr[1], 0)] if not hole else [(xr[0], hole[0], 0), (hole[1], xr[1], 0), (hole[0], hole[1], hole[2])]
    for x0, x1, y0 in spans:  # cut face, as a rough displaced sheet
        nx, nz = int((x1 - x0) * 12), int(depth * 12)
        X, Z = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(-depth, 0, nz))
        Y = y0 + .05 * np.sin(X * 3.1 + Z * 2) * np.sin(Z * 4.7 + X) + RNG.normal(0, .012, X.shape) + .06
        Zt = Z + np.where(Z > -.01, lump(X, Y), 0)
        sheet(X, Y, Zt, 'cut', s)
        sheet(X[-6:], Y[-6:] - .025, Zt[-6:], 'topsoil', mat('topsoil', '20150c', .95, color2='3a2817', scale=5, bump=.8, bscale=14))
    if hole:
        x0, x1, y1, z0 = hole
        for x in (x0, x1):
            Y, Z = np.meshgrid(np.linspace(0, y1, 30), np.linspace(z0, 0, 30))
            sheet(x + .05 * np.sin(Y * 4 + Z * 3) + RNG.normal(0, .012, Y.shape), Y, Z, 'side', s)
        for x in (x0 - .35, x1 + .35):  # solid soil behind the rough walls, so no light leaks through
            box((.5, y1, -z0 - .06), (x, y1 / 2 + .1, z0 / 2 - .05), s, 0)
        X, Y = np.meshgrid(np.linspace(x0 - .1, x1 + .1, 40), np.linspace(-.1, y1 + .1, 30))
        sheet(X, Y, z0 + RNG.normal(0, .015, X.shape), 'floor', s)
        box((x1 - x0 + .1, .3, depth + z0), ((x0 + x1) / 2, .15, (z0 - depth) / 2), s, .02)
    X, Y = np.meshgrid(np.linspace(xr[0] - 30, xr[1] + 30, 300), np.linspace(0, 70, 160))
    o = sheet(X, Y, lump(X, Y), 'lawn', lawn)
    if hole:
        cutter = box((hole[1] - hole[0], hole[2] * 2, 2), ((hole[0] + hole[1]) / 2, 0, 0), None, 0)
        m = o.modifiers.new('hole', 'BOOLEAN')
        m.object, m.operation = cutter, 'DIFFERENCE'
        m.solver = 'FLOAT' if 'FLOAT' in m.bl_rna.properties['solver'].enum_items else 'EXACT'
        cutter.hide_render = True
    rocks(150, xr, (.0, .08), (-depth, -.45), (.02, .09), mat('stone', '8b7d6b', .9, color2='b5a790', scale=9), 2)
    # grass: every blade is a bent triangle pair
    n = grass
    gx = RNG.uniform(xr[0], xr[1], n)
    gy = 26 * RNG.random(n) ** 1.9
    if hole:
        keep = ~((gx > hole[0] - .15) & (gx < hole[1] + .15) & (gy < hole[2] + .2))
        gx, gy = gx[keep], gy[keep]
        n = len(gx)
    h = RNG.uniform(.05, .13, n) * (1 + gy * .03)
    a, lean = RNG.uniform(0, 6.283, n), RNG.uniform(.1, .7, n) * h
    w = .006 + gy * .0011
    gz = lump(gx, gy) - .01
    dx, dy = np.cos(a), np.sin(a)
    V = np.empty((n, 5, 3))
    for i, (side, t, ww) in enumerate([(-1, 0, 1), (1, 0, 1), (1, .55, .75), (-1, .55, .75), (0, 1, 0)]):
        V[:, i, 0] = gx - dy * w * side * ww + dx * lean * t * t
        V[:, i, 1] = gy + dx * w * side * ww + dy * lean * t * t
        V[:, i, 2] = gz + h * t
    idx = np.arange(n)[:, None] * 5
    k = RNG.random(n)
    shades = [('4f7a24', 0, .5), ('6b9430', .5, .85), ('93a548' if not dry else 'b6a45a', .85, 1)]
    for c, lo, hi in shades:
        sel = idx[(k >= lo) & (k < hi)]
        fs = np.hstack([sel + 0, sel + 1, sel + 2, sel + 3]).tolist() + np.hstack([sel + 3, sel + 2, sel + 4]).tolist()
        add(raw(V.reshape(-1, 3), fs, 'grass' + c, mat('blade' + c, c, .55)), 'grass')


def sheet(X, Y, Z, name, material):
    X, Y, Z = np.broadcast_arrays(X, Y, Z)
    r, c = X.shape
    i = np.arange(r * c).reshape(r, c)
    f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    return add(raw(np.stack([X, Y, Z], -1).reshape(-1, 3), f, name, material), name, smooth=True)


# ---------- plants ----------
def cards(points, size, material, name):
    n = len(points)
    a, b = RNG.normal(size=(n, 3)), RNG.normal(size=(n, 3))
    a /= np.linalg.norm(a, axis=1)[:, None]
    b -= (a * b).sum(1)[:, None] * a
    b /= np.linalg.norm(b, axis=1)[:, None]
    s = size * RNG.uniform(.6, 1.3, (n, 1))
    V = np.stack([points - a * s, points - b * s * .45, points + a * s, points + b * s * .45], 1).reshape(-1, 3)
    return raw(V, np.arange(n * 4).reshape(-1, 4), name, material)


def oak(seed=0, leaves=46000, tint=('3f6b22', '5c8a2e')):
    """Returns (trunk mesh, leaf meshes) for instancing."""
    P = []
    for _ in range(34):
        c = np.array([*RNG.normal(0, 1.25, 2), RNG.uniform(2.6, 5.6)])
        c[:2] *= 1.15 - abs(c[2] - 3.9) * .22
        d = RNG.normal(size=(leaves // 34, 3))
        d /= np.linalg.norm(d, axis=1)[:, None]
        P.append(c + d * RNG.uniform(.45, .95) * RNG.random((len(d), 1)) ** .25)
    P = np.vstack(P)
    k = RNG.random(len(P)) < .55
    return [trunk(.19, 3.6), cards(P[k], .062, mat('leaf' + tint[0], tint[0], .5), 'leaf'), cards(P[~k], .062, mat('leaf' + tint[1], tint[1], .5), 'leaf')]


def trunk(r, h):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=r, radius2=r * .45, depth=h, matrix=Matrix.Translation((0, 0, h / 2)))
    me = bpy.data.meshes.new('trunk')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat('bark', '3d2a1c', .95, color2='6b4d35', scale=9, bump=.8, bscale=14, stretch=(4, 4, .6)))
    return me


def pine(h=13, needles=26000):
    """Loblolly pine: tall bare trunk, airy crown."""
    P = []
    for i in range(70):
        t = RNG.random() ** .8
        z = h * (.42 + .58 * t)
        L = (2.5 * (1 - t) ** .7 + .35) * RNG.uniform(.6, 1.1)
        a = RNG.uniform(0, 6.283)
        m = needles // 70
        s = RNG.random(m) ** .55
        c = np.stack([np.cos(a) * L * s, np.sin(a) * L * s, z + .25 * L * s - .3 * L * s * s], 1)
        P.append(c + RNG.normal(0, .17, (m, 3)))
    P = np.vstack(P)
    k = RNG.random(len(P)) < .6
    return [trunk(.2, h), cards(P[k], .15, mat('needle1', '24451f', .6), 'needle'), cards(P[~k], .15, mat('needle2', '3c6229', .6), 'needle')]


def plant(parts, loc, scale=1, rot=None):
    r = RNG.uniform(0, 6.3) if rot is None else rot
    for p in parts:
        instance(p, loc, (0, 0, r), scale)


def shrub(loc, r=.45, color='37602a'):
    d = RNG.normal(size=(5200, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    P = d * r * RNG.random((5200, 1)) ** .2 * (1, 1, .8)
    o = add(cards(P, .04, mat('shrub' + color, color, .6), 'shrub'), 'shrub', loc=(loc[0], loc[1], loc[2] + r * .7))
    return o


def woods(y=24, n=46, xr=(-34, 34), tint=('3f6b22', '5c8a2e')):
    ps, os_ = [pine(13), pine(15)], [oak(tint=tint), oak(tint=tint)]
    for i in range(n):
        x = xr[0] + (xr[1] - xr[0]) * (i + RNG.random()) / n
        yy = y + RNG.uniform(0, 12)
        if RNG.random() < .6:
            plant(ps[i % 2], (x, yy, 0), RNG.uniform(.75, 1.1))
        else:
            plant(os_[i % 2], (x, yy, 0), RNG.uniform(.95, 1.5))
    if y < 40:  # a far treeline closes the gaps under the crowns
        for x in np.linspace(xr[0] * 2, xr[1] * 2, 44):
            plant(os_[int(x) % 2], (x, y + RNG.uniform(17, 24), -3.2), RNG.uniform(1.5, 2))
    return ps, os_


# ---------- buildings ----------
def window(x, y, z, w=1.0, h=1.3, glow=.9, shutters=None):
    box((w + .16, .08, h + .16), (x, y - .03, z), white(), .01)
    g = mat(f'glass{glow}', 'ffc873' if glow else '243038', .08, emit=glow)
    box((w, .05, h), (x, y - .065, z), g, 0)
    box((.04, .05, h), (x, y - .09, z), white(), .005)
    box((w, .05, .04), (x, y - .09, z), white(), .005)
    if shutters:
        for s in (-1, 1):
            box((.3, .05, h + .12), (x + s * (w / 2 + .27), y - .04, z), shutters, .01)


def house(x=4, y=7, w=10, d=6, style='brick', glow=.9, roof='3a3f42', porch=True):
    """Single-storey East Texas ranch house with a front gable and porch."""
    wall = {'brick': lambda: mat('brick', '8a4a36', .9, color2='a8654c', scale=3.2, tex='brick', stretch=(1, 1, 1)),
            'cream': lambda: mat('cream', 'e6dcc6', .7, color2='ddd1b8', scale=2), 'blue': lambda: mat('blue', '6f8794', .7, color2='627a87', scale=2),
            'white': lambda: mat('wallwhite', 'ece9e0', .7, color2='e2ded2', scale=2)}[style]()
    shingle = mat('roof' + roof, roof, .9, color2='5a5f60', scale=14, bump=.7, bscale=26, stretch=(1, 3, 3))
    h, f = 2.8, y - d / 2
    box((w + .3, d + .3, .3), (x, y, .1), concrete(), .02)
    box((w, d, h), (x, y, .2 + h / 2), wall, .01)
    if style != 'brick':  # lap siding shadow lines
        for i in range(14):
            box((w + .02, .03, .012), (x, f - .01, .4 + i * .19), mat('lap', '8d8778', .8), 0)
    rise = 1.75
    for s in (-1, 1):  # two roof slopes
        L = math.hypot(d / 2 + .6, rise)
        box((w + 1.1, L, .14), (x, y + s * (d / 2 + .6) / 2, .2 + h + rise / 2 + .02), shingle, .01, (s * -math.atan2(rise, d / 2 + .6), 0, 0))
    for s in (-1, 1):
        o = prism([(-d / 2, 0), (d / 2, 0), (0, rise * .9)], .12, (x + s * (w / 2 - .06), y, .2 + h), white(), rot=(0, 0, math.pi / 2), bevel=0)
    box((w + 1.15, .06, .2), (x, f - .6, .2 + h - .02), white(), .01)
    # front gable
    gx, gw = x + w * .27, w * .36
    box((gw, 1.5, h), (gx, f - .6, .2 + h / 2), wall, .01)
    gr = gw / 2 + .4
    gh = 1.5
    prism([(-gw / 2, 0), (gw / 2, 0), (0, gh * .88)], .1, (gx, f - 1.3, .2 + h), mat('gable', 'e9e5da', .7), bevel=0)
    for s in (-1, 1):
        box((math.hypot(gr, gh), 4.2, .13), (gx + s * gr / 2, f + .55, .2 + h + gh / 2 + .03), shingle, .01, (0, s * math.atan2(gh, gr), 0))
    sh = mat('shutter', '23413d', .6)
    window(gx, f - 1.36, 1.75, 1.7, 1.45, glow, sh)
    window(x - w * .36, f, 1.8, 1.05, 1.35, glow, sh)
    window(x - w * .36 + 1.9, f, 1.8, 1.05, 1.35, glow, sh)
    dx = x + w * .02
    box((1.15, .1, 2.25), (dx, f - .03, 1.35), white(), .01)
    box((.95, .1, 2.1), (dx, f - .07, 1.28), mat('door', '7c2f1e', .45), .02)
    sphere(.04, (dx + .36, f - .16, 1.25), mat('brass', 'd1a545', .25, 1), 2)
    if porch:
        pw = w * .52
        px = x - w * .5 + pw / 2
        box((pw, 1.9, .22), (px, f - .95, .12), concrete(), .02)
        box((pw + .4, 2.3, .12), (px, f - 1.0, 2.86), shingle, .01, (.13, 0, 0))
        box((pw + .2, .14, .22), (px, f - 1.95, 2.62), white(), .01)
        for i in range(4):
            box((.16, .16, 2.4), (px - pw / 2 + .15 + i * (pw - .3) / 3, f - 1.92, 1.4), white(), .015)
        lamp((dx, f - .9, 2.45), 45 if glow else 0)
    box((.8, .8, 2.2), (x + w * .1, y + 1.2, 5), mat('brick', '8a4a36', .9, color2='a8654c', scale=3.2, tex='brick'), .01)
    for i in range(7):
        sx = x - w / 2 + .5 + i * w / 6.4
        if abs(sx - dx) > .9:
            shrub((sx, f - (2.3 if sx < gx - gw / 2 else 1.9), .05), RNG.uniform(.32, .5), ['37602a', '4b7331', '2d5230'][i % 3])


def barn(x, y):
    red = mat('barn', '7d2118', .8, color2='6a1a12', scale=2, bump=.3, bscale=8, stretch=(6, 1, .3))
    prism([(-4, 0), (4, 0), (4, 3.4), (2.6, 5), (0, 6), (-2.6, 5), (-4, 3.4)], 8, (x, y, 0), red, bevel=.02)
    tin = mat('tin', '8f9799', .35, .8)
    for a, b in [((-4.3, 3.2), (-2.6, 5.1)), ((-2.7, 5.05), (0, 6.12)), ((0, 6.12), (2.7, 5.05)), ((2.6, 5.1), (4.3, 3.2))]:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        box((L, 8.6, .08), (x + (a[0] + b[0]) / 2, y, (a[1] + b[1]) / 2 + .03), tin, .005, (0, -math.atan2(b[1] - a[1], b[0] - a[0]), 0))
    for s in (-1, 1):
        box((1.5, .08, 2.7), (x + s * .78, y - 4.05, 1.35), red, .01)
        for r in (-1, 1):
            box((.12, .06, 2.9), (x + s * .78, y - 4.11, 1.35), white(), .005, (0, r * .5, 0))
    box((3.3, .06, .14), (x, y - 4.1, 2.75), white(), .005)


def fence(x0, x1, y, rails=3):
    w = mat('wood', '6d5843', .9, color2='8a7358', scale=6, stretch=(.5, 5, 5))
    for x in np.arange(x0, x1, 2.2):
        box((.13, .13, 1.35), (x, y, .6), w, .01)
    for i in range(rails):
        box((x1 - x0, .05, .13), ((x0 + x1) / 2, y - .07, .35 + i * .4), w, .008)


def lake(y=14, tone='34586b'):
    o = box((90, 40, .1), (0, y + 20, .09), mat('lake', tone, .04, bump=.12, bscale=3, stretch=(.4, 2, 1)), 0)
    return o


def dock(x, y):
    w = mat('wood', '6d5843', .9, color2='8a7358', scale=6, stretch=(.5, 5, 5))
    for i in range(26):
        box((1.7, .24, .05), (x, y + i * .27, .5), w, .008)
    for i in range(4):
        for s in (-1, 1):
            cyl(.08, 1.5, (x + s * .8, y + i * 2.2, .25), w)


# ---------- septic parts ----------
def tank(x, w=3.2, h=1.7, top=-.55, y=-.1, d=1.7, open_front=True, filled=True, risers=True):
    """Two-compartment concrete tank, sliced open towards the camera."""
    c, t = concrete(), .11
    z0 = top - h
    box((w, d, t), (x, y + d / 2, z0 + t / 2), c)
    box((w, d, t), (x, y + d / 2, top - t / 2), c)
    box((w, t, h), (x, y + d - t / 2, top - h / 2), c)
    for s in (-1, 1):
        box((t, d, h), (x + s * (w / 2 - t / 2), y + d / 2, top - h / 2), c)
    mid = x + w * .14
    box((t, d, h * .74), (mid, y + d / 2, z0 + h * .37), c)
    if filled:
        for (a, b, clear) in ((x - w / 2 + t, mid - t / 2, 0), (mid + t / 2, x + w / 2 - t, 1)):
            cx, cw, yd = (a + b) / 2, b - a, d - t - .05
            s = .2 if clear else .36
            water = mat('effluent%d' % clear, '3f7f86' if clear else '5a6a3e', .06, color2='4f949a' if clear else '68763f', scale=2, coat=1)
            box((cw, yd, s), (cx, y + .05 + yd / 2, z0 + t + s / 2), mat('sludge', '2a1a0e', .7, color2='4a3320', scale=7, bump=.9, bscale=16), .01)
            box((cw, yd, h * .66 - s), (cx, y + .05 + yd / 2, z0 + t + s + (h * .66 - s) / 2), water, .005)
            if not clear:
                box((cw, yd - .02, .09), (cx, y + .04 + yd / 2, z0 + t + h * .66 + .035), mat('scum', '9a7a46', .8, color2='c0a067', scale=9, bump=.9, bscale=25), .01)
    if risers:
        for rx in (x - w * .27, x + w * .32):
            riser(rx, y + d * .5, top)


def riser(x, y, z0, z1=.1, r=.34, lid=True):
    g = green()
    cyl(r, z1 - z0, (x, y, (z0 + z1) / 2), g)
    for i in range(5):
        cyl(r + .025, .03, (x, y, z0 + .1 + i * (z1 - z0) / 5), g)
    if lid:
        cyl(r + .07, .07, (x, y, z1 + .035), g, bevel=.02)
        for i in range(6):
            a = i * math.pi / 3
            cyl(.022, .03, (x + (r + .02) * math.cos(a), y + (r + .02) * math.sin(a), z1 + .08), steel(), seg=8, bevel=0)
        for s in (-1, 1):
            box((.5, .035, .03), (x, y + s * .11, z1 + .08), g, .008)


def drainfield(x0, x1, z=-1.05, y=-.06):
    g = mat('gravel', '9b968c', .9, color2='c6c1b5', scale=12)
    rocks(2300, (x0, x1), (y - .1, y + .55), (z - .42, z + .12), (.03, .075), g, 1)
    tube([(x0 - .3, y + .02, z), (x1, y + .02, z)], .075, pvc())
    for x in np.arange(x0 + .15, x1 - .1, .3):
        cyl(.014, .02, (x, y - .055, z - .01), dark(), (math.pi / 2, 0, 0), seg=12, bevel=0)
    drop = mat('drop', '4fa3b5', .05, coat=1)
    for x in np.arange(x0 + .2, x1, .3):
        for k in range(2):
            sphere(.022, (x + RNG.uniform(-.05, .05), y - .13, z - .2 - k * .3 - RNG.uniform(0, .15)), drop, 2, (1, 1, 1.6))


def panel(x, y, alarm=False):
    """Aerobic control panel on a post."""
    cyl(.05, 1.5, (x, y, .75), steel())
    box((.5, .2, .62), (x, y - .08, 1.45), mat('panel', 'b9bfc0', .4, .3), .03)
    box((.4, .02, .5), (x, y - .19, 1.45), mat('panel2', 'd5dadb', .4, .2), .01)
    sphere(.07, (x, y - .08, 1.82), mat('alarm%d' % alarm, 'ff2a14' if alarm else '7c1d14', .2, emit=40 if alarm else 0), 3)
    if alarm:
        lamp((x, y - .35, 1.95), 60, 'ff3018', .08)


def sprinkler(x, y):
    cyl(.05, .35, (x, y, .18), dark())
    cyl(.07, .08, (x, y, .36), mat('purple', '6a3f9a', .4))
    P = []
    for i in range(9000):
        a, t = RNG.uniform(0, 6.283), RNG.random()
        R = 3.1 * RNG.uniform(.85, 1.05)
        P.append((math.cos(a) * R * t, math.sin(a) * R * t * .9, .4 + 3.6 * t * (1 - t) * 1.15 + RNG.normal(0, .03)))
    o = add(cards(np.array(P), .014, mat('spray', 'eef8ff', .1, emit=.5), 'spray'), 'spray', loc=(x, y, 0))


# ---------- machines ----------
def excavator(x, y, rot=0, arm=((0, 0), (1.9, 2.7), (4.0, 1.5), (4.3, .2)), bucket=True, scale=1):
    """arm = boom foot, boom tip, stick tip in the machine's own x-z plane. Faces +x before rotation."""
    before = set(bpy.data.objects)
    Y, D = yellow(), dark()
    for s in (-1, 1):
        prism([(-1.5, .1), (-1.25, 0), (1.25, 0), (1.5, .1), (1.65, .38), (1.5, .68), (1.25, .78), (-1.25, .78), (-1.5, .68), (-1.65, .38)], .5, (0, s * .95, 0), D, bevel=.03)
        for i in range(17):
            box((.07, .54, .05), (-1.35 + i * .169, s * .95, .8), mat('track', '2b2d2e', .6, .4), .008)
            box((.07, .54, .05), (-1.35 + i * .169, s * .95, 0), mat('track', '2b2d2e', .6, .4), .008)
        for i in range(5):
            cyl(.2, .06, (-1.1 + i * .55, s * 1.21, .36), steel(), (math.pi / 2, 0, 0))
    cyl(.6, .25, (0, 0, .9), D)
    prism([(-1.75, 0), (1.0, 0), (1.0, .55), (-.1, .95), (-1.6, .95), (-1.75, .75)], 2.1, (0, 0, 1.0), Y, bevel=.06)
    box((.5, 2.0, .8), (-1.6, 0, 1.45), mat('weight', '2a2c2d', .5), .08)
    for i in range(5):
        box((.5, .02, .04), (-1.0, -1.06, 1.3 + i * .11), D, 0)
    glass = mat('cab', '16262c', .05, coat=1)
    prism([(-.55, 0), (.75, 0), (.95, .55), (.7, 1.45), (-.5, 1.45)], .95, (.1, -.55, 1.55), glass, bevel=.04)
    for px, pz in ((-.5, 0), (.62, 0)):
        for s in (-.5, .5):
            box((.07, .05, 1.5), (px + .1, -.55 + s * .96, 2.3), Y, .01)
    box((1.35, 1.05, .08), (.15, -.55, 3.04), Y, .03)
    cyl(.05, .5, (-1.2, .6, 2.2), D)
    ax, ay = .8, .35
    pts = [(ax + a, 1.5 + b) for a, b in arm]

    def beam(p, q, w0, w1, width):
        L, a = math.hypot(q[0] - p[0], q[1] - p[1]), math.atan2(q[1] - p[1], q[0] - p[0])
        prism([(-.15, -w0 / 2), (L * .5, -w0 * .55), (L + .12, -w1 / 2), (L + .12, w1 / 2), (L * .45, w0 * .75), (-.15, w0 / 2)], width, (p[0], ay, p[1]), Y, bevel=.025, rot=(0, -a, 0))
        for e in (p, q):
            cyl(.11, width + .1, (e[0], ay, e[1]), steel(), (math.pi / 2, 0, 0))
    beam(pts[0], pts[1], .48, .3, .32)
    beam(pts[1], pts[2], .34, .22, .26)

    def ram(p, q):
        m = tuple((a + b) / 2 for a, b in zip(p, q))
        tube([(p[0], ay, p[1]), (m[0], ay, m[1])], .075, D)
        tube([(m[0], ay, m[1]), (q[0], ay, q[1])], .045, mat('chrome', 'e3e6e8', .08, 1))
    ram((pts[0][0] + .45, pts[0][1] - .3), ((pts[0][0] + pts[1][0]) / 2 + .1, (pts[0][1] + pts[1][1]) / 2 - .1))
    ram(((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2 + .35), (pts[1][0] + .15, pts[1][1] + .25))
    tip = pts[2]
    if bucket:
        bk = mat('bucket', '4a4b4b', .5, .6, color2='6d5a45', scale=5)
        prism([(-.1, .1), (.25, .05), (.35, -.4), (.1, -.85), (-.35, -.95), (-.75, -.7), (-.55, -.62), (-.3, -.75), (0, -.7), (.18, -.38), (.1, -.1)], .95, (tip[0], ay, tip[1]), bk, bevel=.015)
        for s in (-1, 1):
            prism([(-.1, .05), (.25, .05), (.35, -.4), (.1, -.85), (-.35, -.95), (-.75, -.7)], .05, (tip[0], ay + s * .47, tip[1]), bk, bevel=.01)
        for i in range(5):
            box((.2, .07, .05), (tip[0] - .8, ay - .4 + i * .2, tip[1] - .7), steel(), .01, (0, .5, 0))
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(scale, 4)
    for o in set(bpy.data.objects) - before:
        bpy.context.view_layer.update()
        o.matrix_world = M @ o.matrix_world
    return M @ Vector((tip[0], ay, tip[1]))


def van(x, y, rot=0, lights=False):
    """White service van with a green stripe; no lettering."""
    before = set(bpy.data.objects)
    W = mat('vanwhite', 'f3f4f2', .2, coat=1)
    prism([(-2.6, .4), (2.35, .4), (2.6, .6), (2.6, 1.0), (2.45, 1.22), (1.75, 1.4), (1.05, 2.25), (.8, 2.42), (-2.45, 2.42), (-2.6, 2.25)], 1.95, (0, 0, 0), W, bevel=.07)
    g = mat('cab', '16262c', .05, coat=1)
    for s in (-1, 1):
        prism([(.15, 1.4), (1.5, 1.4), (.95, 2.15), (.15, 2.15)], .03, (0, s * .985, 0), g, bevel=.01)
        box((4.9, .02, .16), (-.05, s * .985, .98), mat('stripe', '1c6a46', .35), 0)
        box((4.9, .02, .05), (-.05, s * .985, 1.12), mat('stripe2', 'f4c542', .35), 0)
        box((.03, .02, 1.6), (.05, s * .985, 1.4), dark(), 0)
        for wx in (-1.6, 1.65):
            cyl(.38, .26, (wx, s * .88, .38), dark(), (math.pi / 2, 0, 0), bevel=.04)
            cyl(.22, .28, (wx, s * .89, .38), steel(), (math.pi / 2, 0, 0))
        box((.06, .34, .18), (2.58, s * .7, .92), mat('lamp%d' % lights, 'fff1cf', .1, emit=60 if lights else .4), .02)
    prism([(1.72, 1.42), (1.8, 1.42), (1.12, 2.2), (1.04, 2.2)], 1.6, (.04, 0, .02), g, bevel=0)
    box((.1, 1.9, .2), (2.6, 0, .55), dark(), .03)
    for i in (-.55, .55):
        tube([(-2.3, i, 2.6), (.5, i, 2.6)], .035, steel())
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, 'Z')
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects) - before:
        o.matrix_world = M @ o.matrix_world
    if lights:
        for s in (-.7, .7):
            p = M @ Vector((2.8, s, .92))
            l = bpy.data.lights.new('head', 'SPOT')
            l.energy, l.spot_size, l.color, l.shadow_soft_size = 900, 1.0, (1, .88, .68), .08
            o = bpy.data.objects.new('head', l)
            bpy.context.collection.objects.link(o)
            o.location = p
            o.rotation_euler = (math.radians(80), 0, rot - math.pi / 2)


def chain(a, b):
    a, b = Vector(a), Vector(b)
    n = int((b - a).length / .09)
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        sphere(.032, p, steel(), 1)


def dirt_pile(x, y, r=1.8, h=1.2, tone='brown'):
    a, t = np.meshgrid(np.linspace(0, 2 * math.pi, 70), np.linspace(0, 1, 30))
    R = r * t * (1 + .12 * np.sin(3 * a) + .08 * np.sin(7 * a + 1))
    Z = h * (1 - t ** 1.25) + RNG.normal(0, .03, a.shape) * (t < .98)
    sheet(x + R * np.cos(a), y + R * np.sin(a) * .8, Z - .03, 'pile', soil(tone))
    rocks(120, (x - r * 1.1, x + r * 1.1), (y - r * .9, y + r * .4), (.0, .1), (.03, .1), soil(tone), 1)


def toolbox(x, y, z=.05, rot=0):
    r = mat('red', 'b3261c', .35, coat=.4)
    box((.6, .3, .26), (x, y, z + .13), r, .02, (0, 0, rot))
    box((.62, .32, .07), (x, y, z + .29), dark(), .02, (0, 0, rot))
    tube([(x - .15, y, z + .33), (x - .15, y, z + .41), (x + .15, y, z + .41), (x + .15, y, z + .33)], .016, steel())


# ---------- light and camera ----------
def lamp(loc, watts, color='ffc27a', size=.12):
    l = bpy.data.lights.new('lamp', 'POINT')
    l.energy, l.color, l.shadow_soft_size = watts, rgb(color)[:3], size
    o = bpy.data.objects.new('lamp', l)
    bpy.context.collection.objects.link(o)
    o.location = loc


def area(loc, target, watts, size, color='ffffff'):
    l = bpy.data.lights.new('area', 'AREA')
    l.energy, l.size, l.color = watts, size, rgb(color)[:3]
    o = bpy.data.objects.new('area', l)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def sky(elev=24, azim=-50, strength=.16, night=False, sun=3.2, warm='ffe2b8'):
    w = bpy.data.worlds.new('sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    stops = [(0, 'f3d9ab'), (.07, 'dfe3dc'), (.22, '8dbbdc'), (.7, '3f7fb8')] if not night else [(0, '5a5f86'), (.06, '303d68'), (.25, '131d3c'), (.8, '070b1a')]
    if elev < 12 and not night:
        stops = [(0, 'ffb45e'), (.06, 'f7b98a'), (.2, 'a9a9c9'), (.6, '4d6fa5')]
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], rgb(stops[0][1])
    el[1].position, el[1].color = stops[-1][0], rgb(stops[-1][1])
    for p, c in stops[1:-1]:
        el.new(p).color = rgb(c)
    # soft clouds
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.4, 1.4, 7)
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = 2.6, 9
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = .52, .74
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs['Color2'].default_value = rgb('fff6ea' if not night else '39456b')
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], mix.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mix.inputs['Color1'])
    nt.links.new(mix.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength if night else .75
    l = bpy.data.lights.new('sun', 'SUN')
    l.energy, l.angle = (.25, .05) if night else (sun, .018)
    l.color = rgb('9fb4ff' if night else warm)[:3]
    o = bpy.data.objects.new('sun', l)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim))


def camera(loc, target, lens=35, focus=None, fstop=5.6):
    c = bpy.data.cameras.new('cam')
    c.lens, c.clip_end = lens, 400
    o = bpy.data.objects.new('cam', c)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o
    if focus:
        c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, focus, fstop


def render(path, w=1920, h=820, samples=96, exposure=0, look='AgX - Medium High Contrast'):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device, s.cycles.samples, s.cycles.use_denoising = 'CPU', samples, True
    s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold = True, .03
    s.cycles.max_bounces, s.cycles.sample_clamp_indirect = 6, 4
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.view_settings.view_transform = 'AgX'
    try:
        s.view_settings.look = look
    except TypeError:
        pass
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = 'PNG'
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def half_pipe(x0, x1, z, r, material, y=0, t=.07):
    """Large pipe sliced lengthwise, so the camera looks inside."""
    for rad in (r, r - t):
        A, X = np.meshgrid(np.linspace(-math.pi / 2, math.pi / 2, 40), np.linspace(x0, x1, 60))
        sheet(X, y + rad * np.cos(A), z + rad * np.sin(A), 'pipe', material)
    for s in (-1, 1):  # cut edges
        box((x1 - x0, .03, t), ((x0 + x1) / 2, y, z + s * (r - t / 2)), mat('cutedge', 'ffffff', .4), .008)


def roots(x, z, r, n=26, y=0):
    w = mat('root', '5b3d22', .9, color2='8a6540', scale=12)
    for i in range(n):
        p = np.array([x + RNG.uniform(-.35, .35), y + RNG.uniform(.05, r * .6), z + r * 1.05])
        pts = [p + (0, 0, .5), p]
        for k in range(6):
            p = p + [RNG.normal(0, .1), RNG.normal(0, .05), -r * .26 * RNG.uniform(.5, 1.2)]
            p[1] = max(.03 + y, p[1])
            p[2] = max(p[2], z - r * .85)
            pts.append(p)
        tube([tuple(q) for q in pts], RNG.uniform(.008, .024), w)


def puddle(x, y, rx, ry, tone='1d2422'):
    a, t = np.meshgrid(np.linspace(0, 2 * math.pi, 60), np.linspace(0, 1, 8))
    k = t * (1 + .18 * np.sin(3 * a) + .1 * np.sin(5 * a + 2))
    sheet(x + rx * k * np.cos(a), y + ry * k * np.sin(a), np.full(a.shape, .12), 'puddle', mat('puddle' + tone, tone, .03, coat=1, bump=.05, bscale=6))


def bale(x, y, rot=0):
    cyl(.75, 1.3, (x, y, .75), mat('hay', 'b08a3c', .95, color2='d6b366', scale=14, bump=.9, bscale=40), (math.pi / 2, 0, rot), bevel=.08)


def spot(loc, target, watts, angle=.5, color='fff2d8', size=.03):
    l = bpy.data.lights.new('spot', 'SPOT')
    l.energy, l.spot_size, l.color, l.shadow_soft_size, l.spot_blend = watts, angle, rgb(color)[:3], size, .5
    o = bpy.data.objects.new('spot', l)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
