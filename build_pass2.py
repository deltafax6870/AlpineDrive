"""Mercedes-Benz 300 E • second pass. Run with Blender 4.5 LTS in background mode.
Default output is a new project beside this file. Rebuilds use numbered copies.
"""

import bpy
import math
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
from pathlib import Path

out = Path(__file__).resolve().parent
if not bpy.app.background:
    raise RuntimeError("Run the builder in background mode to preserve open work.")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "300 E   •   W124   •   II"
sc.unit_settings.system = "METRIC"
sc.render.engine = "CYCLES"
sc.cycles.samples = 48
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.054
sc.cycles.adaptive_min_samples = 6
sc.cycles.use_denoising = True
sc.cycles.denoising_quality = "HIGH"
sc.cycles.denoising_prefilter = "ACCURATE"
sc.cycles.max_bounces = 5
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 3
sc.cycles.transparent_max_bounces = 10
sc.cycles.sample_clamp_indirect = 6
sc.cycles.use_light_tree = True
sc.cycles.blur_glossy = 0.6
sc.cycles.tile_size = 1088
sc.cycles.use_auto_tile = True
sc.render.resolution_x = 3840
sc.render.resolution_y = 2160
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_depth = "16"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 20
for prop in dir(sc.render):
    if prop.startswith("use_stamp"):
        setattr(sc.render, prop, False)


sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "PNG"
sc.render.film_transparent = False
tau = 2 * pi
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
axles = [-1.51, 1.29]


def group(name):
    global col
    col = bpy.data.collections.new(name)
    sc.collection.children.link(col)
    return col


def obj(name, data, mat=None):
    o = bpy.data.objects.new(name, data)
    col.objects.link(o)
    if mat:
        data.materials.append(mat)
    return o


def shader(name, c, me=0, ro=0.4, coat=0, texture=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*c, 1)
    n = m.node_tree.nodes
    l = m.node_tree.links.new
    p = next(q for q in n if q.type == "BSDF_PRINCIPLED")
    for k, v in [
        ("Base Color", (*c, 1)),
        ("Metallic", me),
        ("Roughness", ro),
        ("Coat Weight", coat),
        ("Coat Roughness", 0.105),
    ]:
        p.inputs[k].default_value = v
    if texture:
        scale, depth, contrast, stretch = texture
        t = n.new("ShaderNodeTexCoord")
        t.location = (-1100, 100)
        a = n.new("ShaderNodeVectorMath")
        a.operation = "MULTIPLY"
        a.inputs[1].default_value = stretch
        a.location = (-900, 100)
        l(t.outputs["Object"], a.inputs[0])
        q = n.new("ShaderNodeTexNoise")
        q.location = (-700, 100)
        q.inputs["Scale"].default_value = scale
        q.inputs["Detail"].default_value = 3.5
        l(a.outputs[0], q.inputs["Vector"])
        r = n.new("ShaderNodeValToRGB")
        r.location = (-460, 220)
        for el, fac, pos in zip(r.color_ramp.elements, [1 - contrast, 1 + contrast], [0.23, 0.77]):
            el.position = pos
            el.color = (*(v * fac for v in c), 1)
        l(q.outputs["Fac"], r.inputs[0])
        l(r.outputs[0], p.inputs["Base Color"])
        b = n.new("ShaderNodeBump")
        b.location = (-400, -110)
        b.inputs["Strength"].default_value = 0.32
        b.inputs["Distance"].default_value = depth
        l(q.outputs[0], b.inputs["Height"])
        l(b.outputs[0], p.inputs["Normal"])
    return m


def glaze(name, c, vis, rough=0.07):
    m = shader(name, c, 0.38, rough, 0.36)
    n = m.node_tree.nodes
    l = m.node_tree.links.new
    p = next(q for q in n if q.type == "BSDF_PRINCIPLED")
    p.location = (-350, 0)
    t = n.new("ShaderNodeBsdfTransparent")
    t.location = (-330, 220)
    t.inputs[0].default_value = (0.78, 0.89, 0.92, 1)
    a = n.new("ShaderNodeMixShader")
    a.location = (50, 100)
    a.inputs[0].default_value = vis
    l(p.outputs[0], a.inputs[1])
    l(t.outputs[0], a.inputs[2])
    l(a.outputs[0], next(q for q in n if q.type == "OUTPUT_MATERIAL").inputs["Surface"])
    next(q for q in n if q.type == "OUTPUT_MATERIAL").location = (290, 100)
    m.diffuse_color = (*c, 0.52)
    return m


paint = shader(
    "929 • Nautical blue | mica + clearcoat",
    (0.013, 0.042, 0.102),
    0.7,
    0.212,
    0.695,
    (1050, 0.000014, 0.20, (1, 1, 1)),
)
sacco = shader(
    "Contrast • satin blue grey", (0.056, 0.083, 0.123), 0.5, 0.29, 0.32, (410, 0.00004, 0.09, (1, 1, 1))
)
chrome = shader("Polished chrome", (0.66, 0.72, 0.79), 0.98, 0.103, 0.31)
alloy = shader(
    "Alloy • fine silver cast", (0.5, 0.545, 0.59), 0.72, 0.279, 0.22, (530, 0.00004, 0.10, (1, 1, 1))
)
black = shader("Cavity", (0.003, 0.004, 0.005), 0.04, 0.52)
seal = shader("EPDM • window seals", (0.012, 0.015, 0.018), 0.05, 0.36)
rub = shader(
    "Anthracite • textured bumper", (0.022, 0.027, 0.032), 0.07, 0.39, 0, (440, 0.00024, 0.19, (1, 1, 1))
)
tyre = shader(
    "Vulcanised rubber • sidewalls",
    (0.018, 0.021, 0.024),
    0.025,
    0.5,
    0,
    (700, 0.00018, 0.22, (1, 1, 1)),
)
tread = shader("Raised rubber", (0.032, 0.035, 0.038), 0, 0.51, 0, (490, 0.00022, 0.17, (1, 1, 1)))
darkmetal = shader("Grille • graphite", (0.047, 0.057, 0.064), 0.68, 0.32)
glass = glaze("Solar glass • blue green", (0.025, 0.041, 0.049), 0.695, 0.056)
lens = glaze("Headlight • pressed glass", (0.33, 0.42, 0.49), 0.745, 0.096)
reflect = shader("Parabolic silver", (0.77, 0.82, 0.84), 0.885, 0.122)
amber = shader(
    "Turn signal • amber prism",
    (0.75, 0.105, 0.0015),
    0.37,
    0.173,
    0.77,
    (170, 0.00029, 0.36, (1, 1, 1)),
)
red = shader(
    "Stop lens • garnet", (0.39, 0.005, 0.009), 0.34, 0.215, 0.7, (155, 0.00056, 0.39, (1, 1, 1))
)
clear = shader("Reverse • frosted acrylic", (0.57, 0.6, 0.57), 0.31, 0.29, 0.58)
white = shader("Plate • retroreflective ivory", (0.79, 0.805, 0.78), 0.21, 0.32)
blue = shader("Enamel • cobalt", (0.004, 0.017, 0.061), 0.33, 0.26)
gold = shader("Enamel • golden", (0.91, 0.55, 0.02), 0.24, 0.3)
tan = shader(
    "Mushroom • grained leather", (0.396, 0.279, 0.176), 0.02, 0.48, 0.1, (510, 0.00048, 0.17, (1, 1, 1))
)
stitch = shader("Leather piping", (0.23, 0.141, 0.08), 0, 0.52)
dash = shader(
    "Dashboard • soft vinyl", (0.047, 0.043, 0.04), 0.025, 0.47, 0, (360, 0.00025, 0.135, (1, 1, 1))
)
wood = shader(
    "Zebrano • lacquer", (0.257, 0.072, 0.024), 0.05, 0.28, 0.45, (8, 0.00008, 0.79, (1, 1, 29))
)


def mesh(name, vs, fs, m, smooth=True):
    d = bpy.data.meshes.new(name)
    d.from_pydata(vs, [], fs)
    d.update()
    o = obj(name, d, m)
    if smooth:
        d.polygons.foreach_set("use_smooth", [True] * len(d.polygons))
    return o


def bevel(o, r, n=3):
    if r:
        v = o.modifiers.new("Edge radii", "BEVEL")
        v.width = r
        v.segments = n
        v.harden_normals = True
        v.limit_method = "ANGLE"
        v.angle_limit = 0.43
        w = o.modifiers.new("Face normals", "WEIGHTED_NORMAL")
        w.keep_sharp = True
    return o


def box(name, c, d, m, r=0.006, rot=None):
    a, b, h = [s / 2 for s in d]
    v = [(x, y, z) for z in (-h, h) for y in (-b, b) for x in (-a, a)]
    o = mesh(
        name,
        v,
        [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (1, 3, 7, 5), (0, 4, 6, 2)],
        m,
        False,
    )
    o.location = c
    if rot:
        o.rotation_euler = rot
    return bevel(o, min(r, min(d) * 0.48), 10 if r > 0.028 else 5 if r > 0.009 else 3)


def tube(name, pts, r, m, loop=False, res=2):
    d = bpy.data.curves.new(name, "CURVE")
    d.dimensions = "3D"
    d.bevel_depth = r
    d.bevel_resolution = res
    d.use_fill_caps = True
    sp = d.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    sp.points.foreach_set("co", [v for p in pts for v in (*p, 1)])
    sp.use_cyclic_u = loop
    return obj(name, d, m)


def grid(name, rows, m, flip=False, wrap=False):
    k = len(rows[0])
    f = []
    for j in range(len(rows) - 1):
        for i in range(k if wrap else k - 1):
            a = j * k + i
            b = j * k + (i + 1) % k
            face = (a, b, b + k, a + k)
            f.append(face[::-1] if flip else face)
    return mesh(name, [v for row in rows for v in row], f, m)


def steps(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def lathe(name, c, profile, m, axis=Y, n=80):
    U, V = (X, Z) if axis == Y else ((Y, Z) if axis == X else (X, Y))
    return grid(
        name,
        [
            [
                (
                    c[0] + u[0] * r * cos(a) + v[0] * r * sin(a) + axis[0] * d,
                    c[1] + u[1] * r * cos(a) + v[1] * r * sin(a) + axis[1] * d,
                    c[2] + u[2] * r * cos(a) + v[2] * r * sin(a) + axis[2] * d,
                )
                for a in steps(0, tau, n)[:-1]
                for u, v in [(U, V)]
            ]
            for r, d in profile
        ],
        m,
        axis == Y,
        True,
    )


def cyl(name, c, r, h, m, axis=Z, b=0.001, n=48):
    return lathe(
        name,
        c,
        [(0, -h / 2), (r - b, -h / 2), (r, -h / 2 + b), (r, h / 2 - b), (r - b, h / 2), (0, h / 2)],
        m,
        axis,
        n,
    )


def ring(name, c, r, w, m, axis=Y, n=88):
    return lathe(name, c, [(r + w * cos(a), w * sin(a)) for a in steps(0, tau, 10)], m, axis, n)


def ball(name, c, d, m):
    return lathe(name, c, [(d[0] * cos(a), d[1] * sin(a)) for a in steps(-pi / 2, pi / 2, 18)], m, Z, 36)


def text(name, s, c, size, m, u, v, depth=0.00055):
    d = bpy.data.curves.new(name, "FONT")
    d.body = s
    d.align_x = "CENTER"
    d.align_y = "CENTER"
    d.size = size
    d.extrude = depth
    d.bevel_depth = 0.00017
    d.bevel_resolution = 1
    o = obj(name, d, m)
    o.location = c
    o.rotation_euler = Matrix((u, v, Vector(u).cross(Vector(v)))).transposed().to_euler()
    return o


def interp(x, table):
    for (a, b), (c, d) in zip(table, table[1:]):
        if x <= c:
            return b + (d - b) * max(0, (x - a) / (c - a))
    return table[-1][-1]


def outline(pts, r=0.023, N=5):
    vs = []
    for i, p in enumerate(pts):
        o = Vector(p)
        u = Vector(pts[i - 1]) - o
        v = Vector(pts[(i + 1) % len(pts)]) - o
        a = o + u.normalized() * min(r, u.length * 0.43)
        b = o + v.normalized() * min(r, v.length * 0.43)
        vs.extend([tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * o + t * t * b) for t in steps(0, 1, N)])
    return vs


def path(pts, n=6, loop=False):
    return [
        tuple((1 - t) * a + t * b for a, b in zip(p, q))
        for p, q in zip(pts, pts[1:] + (pts[:1] if loop else []))
        for t in steps(0, 1, n)[:-1]
    ] + ([] if loop else [pts[-1]])


def star(c, r, wire, m, U, V):
    u = Vector(U)
    v = Vector(V)
    C = Vector(c)
    tube(
        "Star • bezel",
        [C + r * (u * cos(a) + v * sin(a)) for a in steps(0, tau, 64)[:-1]],
        wire,
        m,
        True,
    )
    for a in [pi / 2, pi / 2 + tau / 3, pi / 2 - tau / 3]:
        e = u * cos(a) + v * sin(a)
        f = u * sin(a) - v * cos(a)
        P = [
            C + r * e,
            C + 0.114 * r * f,
            C - 0.12 * r * e,
            C - 0.114 * r * f,
            C + 0.10 * r * e + wire * 1.5 * u.cross(v),
        ]
        mesh("Star • facets", P, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], m, False)
        tube("Star • spoke", [C, C + r * e], wire * 0.7, m)


# Monotone cubic interpolation. Body cross sections share tangents at the stations.
def fair(x, table):
    if x <= table[0][0]:
        return table[0][1]
    if x >= table[-1][0]:
        return table[-1][1]

    def slope(i):
        a, b = table[i]
        c, d = table[i + 1]
        return (d - b) / (c - a)

    def tangent(i):
        if i == 0:
            return slope(0)
        if i == len(table) - 1:
            return slope(i - 1)
        a, b = slope(i - 1), slope(i)
        return 2 * a * b / (a + b) if a * b > 0 else 0

    for i, ((a, b), (c, d)) in enumerate(zip(table, table[1:])):
        if x <= c:
            h = c - a
            t = (x - a) / h
            return (
                b
                + (d - b) * t * t * (3 - 2 * t)
                + h * t * (1 - t) * ((1 - t) * tangent(i) - t * tangent(i + 1))
            )


def fade(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def signpow(v, n):
    return math.copysign(abs(v) ** n, v)


def squircle(u, v, w, h, p=0.48, count=64):
    return [(u + w * signpow(cos(a), p), v + h * signpow(sin(a), p)) for a in steps(0, tau, count)[:-1]]


def band(name, crosses, material, ends=False, flip=False):
    ob = grid(name, crosses, material, flip, True)
    if ends:
        for p in [crosses[0], crosses[-1]]:
            mesh(name + " • end", p, [tuple(range(len(p)))], material, False)
    return ob


bright = shader("Satin aluminium • window mouldings", (0.40, 0.443, 0.48), 0.91, 0.206, 0.12)
charcoal = shader("Rubber • graphite edge", (0.015, 0.017, 0.019), 0.21, 0.308)
piano = shader("Piano black • pillar enamel", (0.007, 0.009, 0.012), 0.37, 0.22, 0.3)
nickel = shader("Nickel • satin", (0.31, 0.347, 0.361), 0.93, 0.243)
ivory = shader("Silkscreen • ivory", (0.87, 0.823, 0.73), 0.06, 0.29)
bronze = shader("Tungsten warm • dichroic", (0.634, 0.541, 0.34), 0.78, 0.156, 0.32)
dusk = shader("Lens • smoked edge", (0.019, 0.024, 0.024), 0.51, 0.187, 0.65)
wireMat = shader("Radiator • etched core", (0.006, 0.009, 0.011), 0.36, 0.42)
edge_red = shader("Tail • garnet edge", (0.134, 0.002, 0.001), 0.37, 0.192, 0.57)
orange = shader("Lens • deep amber", (0.304, 0.032, 0.0011), 0.34, 0.216, 0.57)
perforated = shader(
    "Seats • perforated nappa", (0.357, 0.248, 0.163), 0.015, 0.49, 0.06, (395, 0.00054, 0.27, (1, 1, 1))
)
# Metallic base with grazing-angle colour shift beneath a smooth clearcoat.
n = paint.node_tree.nodes
l = paint.node_tree.links.new
p = next(q for q in n if q.type == "BSDF_PRINCIPLED")
p.inputs["Coat Roughness"].default_value = 0.093
p.inputs["Coat IOR"].default_value = 1.465
p.inputs["Specular IOR Level"].default_value = 0.35
f = n.new("ShaderNodeLayerWeight")
f.location = (-690, 440)
f.inputs["Blend"].default_value = 0.265
a = n.new("ShaderNodeMixRGB")
a.location = (-150, 390)
l(f.outputs["Facing"], a.inputs[0])
l(p.inputs["Base Color"].links[0].from_socket, a.inputs[1])
a.inputs[2].default_value = (0.042, 0.135, 0.242, 1)
l(a.outputs[0], p.inputs["Base Color"])
# Reflective glass gains reflectivity at low incidence.
n = glass.node_tree.nodes
l = glass.node_tree.links.new
p = next(q for q in n if q.type == "BSDF_PRINCIPLED")
p.inputs["Metallic"].default_value = 0.19
p.inputs["Coat Weight"].default_value = 0.18
f = n.new("ShaderNodeFresnel")
f.inputs[0].default_value = 1.5
f.location = (-650, 475)
a = n.new("ShaderNodeMapRange")
a.location = (-292, 465)
a.inputs["To Min"].default_value = 0.744
a.inputs["To Max"].default_value = 0.031
l(f.outputs[0], a.inputs[0])
l(a.outputs[0], next(q for q in n if q.type == "MIX_SHADER").inputs[0])
next(q for q in n if q.type == "BSDF_TRANSPARENT").inputs[0].default_value = (0.72, 0.814, 0.816, 1)


group("01   Bodywork   |   steel panels")


def width(x):
    return fair(
        x,
        [
            (-2.267, 0.727),
            (-2.244, 0.771),
            (-2.185, 0.805),
            (-2.04, 0.837),
            (-1.68, 0.86),
            (-0.92, 0.863),
            (0.1, 0.863),
            (1.54, 0.86),
            (2.07, 0.842),
            (2.235, 0.816),
            (2.28, 0.78),
            (2.30, 0.739),
        ],
    )


def belt(x):
    return fair(
        x,
        [
            (-2.267, 0.753),
            (-2.18, 0.767),
            (-1.76, 0.812),
            (-1.24, 0.849),
            (-0.92, 0.866),
            (0.35, 0.892),
            (1.59, 0.935),
            (2.18, 0.941),
            (2.30, 0.911),
        ],
    )


def arch(x):
    t = min(abs(x - a) for a in axles)
    if t < 0.322:
        return 0.318 + 0.357 * max(0, 1 - (t / 0.354) ** 2.14) ** 0.5
    return fair(
        t,
        [
            (0.298, 0.515),
            (0.322, 0.471),
            (0.339, 0.412),
            (0.352, 0.344),
            (0.367, 0.218),
            (0.375, 0.183),
            (0.39, 0.182),
        ],
    )


def side(x, z):
    offset = fair(
        z,
        [
            (0.17, -0.072),
            (0.31, -0.028),
            (0.473, -0.006),
            (0.54, -0.0005),
            (0.601, 0),
            (0.725, -0.010),
            (0.825, -0.026),
            (0.96, -0.056),
        ],
    )
    # Arch pressings blend into the wing. Roll-over at the top of the shoulder.
    d = min(abs(x - a) for a in axles)
    lip = math.hypot(d, max(0, z - 0.316)) - 0.352
    flare = (
        0
        if lip > 0.14
        else (
            0.013 * math.exp(-(((lip + 0.005) / 0.057) ** 2))
            + 0.0027 * math.exp(-(((lip - 0.013) / 0.011) ** 2))
        )
        * fade((z - 0.215) / 0.24)
    )
    k = belt(x) - z
    swage = 0.0023 * math.exp(-(((k - 0.061) / 0.016) ** 2))
    return (
        width(x)
        + offset
        + flare
        + swage
        - fair(k, [(0, 0.025), (0.005, 0.017), (0.017, 0.008), (0.036, 0.002), (0.06, 0)])
    )


def deck(x, t):
    z = belt(x)
    u = abs(t)
    hood = fade((-x - 0.98) / 0.12) * fade((x + 2.268) / 0.10)
    crease = 0.448 + 0.025 * (x + 2)
    shut = 0.755 + 0.035 * cos(x * 1.6)
    ridges = hood * (
        0.007 * fade((crease + 0.039 - u) / 0.068)
        + 0.0021 * math.exp(-(((u - crease) / 0.016) ** 2))
        - 0.0024 * math.exp(-(((u - shut) / 0.009) ** 2))
    )
    return (
        x,
        t * side(x, z),
        z + (0.047 + 0.009 * cos(x * 2)) * (1 - t * t) + 0.020 * (1 - u**15) + ridges,
    )


xs = sorted(
    set(
        steps(-2.267, 2.30, 450)
        + [
            a + s * t
            for a in axles
            for s in (-1, 1)
            for t in [0, 0.09, 0.16, 0.219, 0.269, 0.313, 0.337, 0.352, 0.367, 0.375, 0.39]
        ]
    )
)


def cross(x, s):
    h = arch(x)
    z = belt(x)

    def outer(k):
        u = max(0, min(1, (0.48 - k) / 0.21))
        f = max(0, min(1, (abs(x) - 2.07) / 0.16))
        return (x - math.copysign(0.077 * u * f, x), s * (side(x, k) - 0.013 * u * f), k)

    return [
        outer(k)
        for k in steps(h, z - 0.085, 36)
        + [
            z - t
            for t in (
                0.08,
                0.073,
                0.067,
                0.062,
                0.06,
                0.058,
                0.054,
                0.048,
                0.041,
                0.034,
                0.028,
                0.021,
                0.014,
                0.009,
                0.005,
                0.002,
                0,
            )
        ]
    ]


for s in (-1, 1):
    grid("Shoulder • formed wheel returns", [cross(x, s) for x in xs], paint, s < 0)
    for a in axles:
        P = steps(a - 0.375, a + 0.375, 196)
        grid(
            "Wheelhouse • inner liner",
            [
                [
                    (x, s * (side(x, arch(x)) - d), arch(x) - h)
                    for d, h in [(0, 0), (0.014, 0.014), (0.198, 0.016), (0.253, 0.055)]
                ]
                for x in P
            ],
            black,
        )
        tube(
            "Rolled wing edge", [(x, s * (side(x, arch(x)) + 0.001), arch(x)) for x in P], 0.0054, paint
        )
        tube(
            "Inner arch seal",
            [(x, s * (side(x, arch(x)) - 0.006), arch(x) - 0.008) for x in P],
            0.004,
            seal,
        )

    def stripe(name, points, r, m, dy=0.002, loop=False):
        return tube(name, [(x, s * (side(x, z) + dy), z) for x, z in path(points, 9, loop)], r, m, loop)

    stripe("Swage • upper crease", [(x, belt(x) - 0.062) for x in steps(-2.19, 2.24, 20)], 0.001, paint)
    for start, end in [(-2.203, -1.51), (-1.51, 1.29), (1.29, 2.24)]:
        P = [x for x in xs if start < x < end and arch(x) < 0.499]
        rows = []
        for x in P:
            h = max(0.192, arch(x))
            rows.append(
                [
                    (x, s * (side(x, h + (k - h) * t) + o), h + (k - h) * t)
                    for k, t, o in [
                        (0.499, 0, 0.005),
                        (0.499, 0.03, 0.014),
                        (0.499, 0.21, 0.022),
                        (0.499, 0.55, 0.023),
                        (0.499, 0.9, 0.019),
                        (0.499, 0.97, 0.017),
                        (0.499, 1, 0.007),
                    ]
                ]
            )
        grid("Sacco • lower door moulding", rows, sacco, s < 0)
        for z, r, m, d in [
            (0.507, 0.007, seal, 0.006),
            (0.502, 0.0045, chrome, 0.013),
            (0.489, 0.005, sacco, 0.016),
        ]:
            stripe("Waist • bright insert", [(x, z) for x in P[::2]], r, m, d)
    box("Rocker cover", (-0.11, s * 0.806, 0.195), (2.057, 0.083, 0.089), sacco, 0.023)
    box("Sill • lower lip", (-0.11, s * 0.81, 0.155), (2.08, 0.048, 0.027), seal, 0.009)
    for i, x in enumerate([-0.966, 0.157, 1.104]):
        pts = [(x, belt(x)), (x - 0.022, 0.781), (x - 0.038, 0.558), (x - 0.039, 0.51)]
        if i == 2:
            pts = [
                (x, belt(x)),
                (1.103, 0.828),
                (1.09, 0.72),
                (1.058, 0.653),
                (1.007, 0.574),
                (0.971, 0.51),
            ]
        stripe("Shut line • doors", pts, 0.0031, black)
        stripe(
            "Shut line • moulding",
            [pts[-1], (pts[-1][0] - 0.035, 0.349), (min(0.916, pts[-1][0] - 0.051), 0.209)],
            0.003,
            seal,
            0.021,
        )
    for j, x in enumerate([-0.036, 0.914]):
        z = 0.749 + 0.027 * x

        def hp(u, v, d):
            return (x + u, s * (side(x + u, z + v) + d), z + v + 0.024 * u)

        band(
            "Handle • moulded escutcheon",
            [
                [hp(u, v, d) for u, v in squircle(0, 0, w, h, 0.41)]
                for w, h, d in [
                    (0.112, 0.031, 0),
                    (0.11, 0.029, 0.006),
                    (0.092, 0.026, 0.008),
                    (0.081, 0.021, 0.006),
                    (0.001, 0.001, 0.004),
                ]
            ],
            charcoal,
            True,
        )
        band(
            "Handle • curved pull",
            [
                [hp(u - 0.009, v, d + b) for b, v in squircle(0, 0, 0.011, 0.013, 0.5, 28)]
                for u, d in [
                    (-0.087, 0.005),
                    (-0.086, 0.013),
                    (-0.079, 0.022),
                    (-0.068, 0.028),
                    (-0.047, 0.031),
                    (0, 0.032),
                    (0.056, 0.031),
                    (0.071, 0.028),
                    (0.078, 0.021),
                    (0.078, 0.006),
                ]
            ],
            rub,
            True,
        )
        tube(
            "Handle • upper inlay",
            [
                hp(u - 0.009, 0.008, 0.0095 + v)
                for u, v in [
                    (-0.085, 0.011),
                    (-0.081, 0.019),
                    (-0.071, 0.026),
                    (-0.047, 0.031),
                    (0, 0.032),
                    (0.059, 0.031),
                    (0.075, 0.027),
                    (0.081, 0.012),
                ]
            ],
            0.0026,
            bright,
        )
        box(
            "Handle • end",
            hp(0.091, 0, 0.017),
            (0.039, 0.034, 0.043),
            seal,
            0.009,
            (0, -0.026, 0.008 * s),
        )
        if j == 0:
            cyl("Lock • rim", hp(0.091, 0, 0.034), 0.011, 0.004, chrome, Y, 0.001, 40)
            cyl("Lock • inset", hp(0.091, 0, 0.036), 0.008, 0.002, nickel, Y, 0.0004, 32)
            tube("Lock • slot", [hp(0.091, v, 0.037) for v in [-0.005, 0.005]], 0.0012, black)

    # Side repeater and rocker access caps.
    def lens_side(x, z, w, h, o, m):
        P = [
            (x + u, s * (side(x + u, z + v) + o), z + v + 0.035 * u)
            for u, v in squircle(0, 0, w, h, 0.44)
        ]
        tube("Repeater • bezel", P, 0.0025, m, True)
        grid(
            "Repeater • optic",
            [
                [
                    (
                        x + u * t,
                        s * (side(x + u * t, z + v * t) + o + 0.004 * (1 - t * t)),
                        z + v * t + 0.035 * u * t,
                    )
                    for u, v in squircle(0, 0, w, h, 0.44)
                ]
                for t in steps(0.001, 1, 8)
            ],
            m,
            False,
            True,
        )

    lens_side(-1.157, 0.679, 0.055, 0.02, 0.003, seal)
    lens_side(-1.157, 0.679, 0.05, 0.0155, 0.007, amber)
    for x in steps(-1.2, -1.114, 17):
        tube(
            "Repeater • fluting",
            [(x, s * (side(x, z) + 0.011), z) for z in [0.669, 0.689]],
            0.00105,
            amber,
        )
    for x in [-0.961, 0.754]:
        tube(
            "Jack port • cover",
            [(x + u, s * 0.847, 0.191 + v) for u, v in squircle(0, 0, 0.044, 0.023, 0.29)],
            0.0013,
            seal,
            True,
        )

    if s > 0:
        stripe(
            "Fuel flap",
            outline([(1.537, 0.718), (1.738, 0.725), (1.738, 0.852), (1.537, 0.848)]),
            0.0028,
            seal,
            0.002,
            True,
        )
    for start, end, t in [(-2.26, -0.963, 0.755), (1.53, 2.3, 0.716)]:
        tube(
            "Bonnet / boot • reveal",
            [deck(x, s * (t + 0.035 * cos(x * 1.6))) for x in steps(start, end, 42)],
            0.00265,
            black,
        )


for lo, hi, t0, t1 in [
    (-2.267, -1.02, -1, 1),
    (-1.02, 1.65, -1, -0.915),
    (-1.02, 1.65, 0.915, 1),
    (1.65, 2.30, -1, 1),
]:
    grid(
        "Bonnet • scuttle • rear deck",
        [
            [deck(x, t) for t in steps(t0, t1, 160 if t1 - t0 > 1 else 10)]
            for x in [lo] + [v for v in xs if lo < v < hi] + [hi]
        ],
        paint,
        True,
    )
for x in [-2.267, 2.30]:
    grid(
        "End panel",
        [
            [
                (x - math.copysign(0.077 * max(0, min(1, (0.48 - z) / 0.21)), x), t * side(x, z), z)
                for t in steps(-1, 1, 100)
            ]
            for z in steps(0.194, belt(x), 16)
        ]
        + [[deck(x, t) for t in steps(-1, 1, 100)]],
        paint,
    )
box("Undertray", (0.015, 0, 0.259), (4.425, 1.278, 0.156), black, 0.035)
# Greenhouse
group("02   Glass   |   pillars & seals")


def gy(x, z):
    return 0.805 - 0.315 * (z - 0.87) - 0.095 * (z - 0.87) ** 2 - 0.016 * (x - 0.12) ** 2


def roofz(x):
    return 1.442 - 0.064 * (x - 0.37) ** 2


def roofedge(x):
    return roofz(x) - 0.039


def window(name, pts, m, s, off=0, r=0.019, trim=True):
    pts = path(outline(pts, r), 4, True)

    def trans(p, d=0):
        x, z = p
        return (x, s * (gy(x, z) + off + d), z)

    center = tuple(sum(a) / len(pts) for a in zip(*pts))
    rows = [
        [trans(tuple((1 - t) * a + t * b for a, b in zip(center, p))) for p in pts]
        for t in steps(0, 1, 10)
    ]
    grid(name, rows, m, False, True)
    if trim:
        tube("Vulcanised surround", [trans(p, 0.001) for p in pts], 0.011, seal, True)
        tube("Anodised • window reveal", [trans(p, 0.0105) for p in pts], 0.0027, bright, True)


for s in [-1, 1]:
    window(
        "Front door • glazing",
        [(-0.894, 0.891), (-0.293, 1.329), (-0.226, 1.351), (0.124, 1.365), (0.147, 0.915)],
        glass,
        s,
        0.004,
        0.036,
    )
    window(
        "Rear door • glazing",
        [(0.233, 0.917), (0.209, 1.365), (0.925, 1.336), (1.118, 0.943)],
        glass,
        s,
        0.004,
        0.036,
    )
    window(
        "Quarterlight",
        [(1.152, 0.945), (0.971, 1.328), (1.068, 1.295), (1.415, 0.951)],
        glass,
        s,
        0.002,
        0.025,
    )
    window(
        "A pillar",
        [
            (-1.031, 0.845),
            (-0.36, 1.358),
            (-0.246, 1.39),
            (-0.206, 1.359),
            (-0.28, 1.333),
            (-0.888, 0.887),
            (-0.87, 0.849),
        ],
        paint,
        s,
        -0.002,
        0.018,
        False,
    )
    window(
        "B pillar",
        [(0.142, 0.88), (0.114, 1.38), (0.215, 1.386), (0.24, 0.88)],
        seal,
        s,
        -0.003,
        0.006,
        False,
    )
    window(
        "C pillar",
        [(0.901, 1.357), (1.071, 1.393), (1.704, 0.923), (1.378, 0.913), (1.392, 0.961), (1.045, 1.308)],
        paint,
        s,
        -0.001,
        0.014,
        False,
    )
    window(
        "Quarter division",
        [(0.918, 1.342), (0.974, 1.333), (1.159, 0.929), (1.11, 0.921)],
        seal,
        s,
        -0.004,
        0.004,
        False,
    )
    window(
        "Cant rail",
        [
            (-0.326, 1.329),
            (-0.326, 1.366),
            (-0.15, 1.402),
            (0.4, 1.411),
            (0.975, 1.395),
            (1.1, 1.34),
            (1.083, 1.292),
            (0.955, 1.332),
            (0.204, 1.361),
            (-0.208, 1.35),
        ],
        paint,
        s,
        -0.003,
        0.017,
        False,
    )
    rail = [
        (-1.012, 0.86),
        (-0.364, 1.351),
        (-0.285, 1.383),
        (0.11, 1.404),
        (0.52, 1.408),
        (0.964, 1.389),
        (1.073, 1.364),
        (1.638, 0.944),
    ]
    tube(
        "Drip rail • satin alloy",
        [(x, s * (gy(x, z) + 0.006), z) for x, z in path(rail, 10)],
        0.0065,
        bright,
    )
    P = [(-1.02, 0.862), (-0.891, 0.89), (0.15, 0.912), (1.429, 0.949), (1.571, 0.931)]
    grid(
        "Door tops",
        [
            [
                (x, s * (gy(x, z) + d), z + h)
                for d, h in [(0, 0.004), (0.009, -0.007), (0.012, -0.033), (0.004, -0.065)]
            ]
            for x, z in path(P, 14)
        ],
        paint,
    )
    for w, m, d in [(0.012, seal, 0), (0.0048, bright, 0.011)]:
        tube("Beltline trim", [(x, s * (gy(x, z) + d), z) for x, z in path(P, 12)], w, m)
    tube(
        "B pillar • division",
        [(x, s * (gy(x, z) + 0.002), z) for x, z in [(0.181, 0.913), (0.163, 1.4)]],
        0.003,
        black,
    )


def roof(x, t):
    return (x, t * gy(x, roofedge(x)), roofz(x) - 0.018 * t * t - 0.021 * t**10)


grid(
    "Roof • crown",
    [[roof(x, t) for t in steps(-1, 1, 48)] for x in steps(-0.332, 1.075, 55)],
    paint,
    True,
)
for s in [-1, 1]:
    tube("Roof channel", [roof(x, 0.93 * s) for x in steps(-0.321, 1.068, 50)], 0.006, seal)
tube(
    "Sunroof • seam",
    [
        roof(x, t)
        for x, t in path(
            outline([(-0.176, -0.71), (-0.176, 0.71), (0.548, 0.71), (0.548, -0.71)], 0.041), 7, True
        )
    ],
    0.0031,
    seal,
    True,
)


def pane(s, k, t):
    x0, x1 = (-1.075 + 0.103 * t * t, -0.332) if s < 0 else (1.711 - 0.093 * t * t, 1.075)
    x = x0 * (1 - k) + x1 * k
    z0 = (0.918 if s < 0 else 0.979) - 0.055 * t * t
    z = z0 * (1 - k) + roof(x1, t)[2] * k + 0.043 * k * (1 - k)
    y = t * (gy(x0, z0) * (1 - k) + gy(x1, roofedge(x1)) * k)
    return (x, y, z)


for s in [-1, 1]:
    grid(
        "Windscreen" if s < 0 else "Backlight",
        [[pane(s, k, t) for t in steps(-1, 1, 42)] for k in steps(0, 1, 22)],
        glass,
        s < 0,
    )
    for k in [0, 1]:
        tube("Glass seal", [pane(s, k, t) for t in steps(-1, 1, 44)], 0.014, seal)
    for t in [-1, 1]:
        tube("Pillar • outer pressing", [pane(s, k, t) for k in steps(0, 1, 30)], 0.025, paint)
        tube("Glass side seal", [pane(s, k, t * 0.956) for k in steps(0, 1, 24)], 0.011, seal)
for k in steps(0.1, 0.9, 15):
    tube("Heated rear screen", [pane(1, k, t) for t in steps(-0.92, 0.92, 24)], 0.00048, stitch)


def wiper(k, t):
    x, y, z = pane(-1, k, t)
    return (x - 0.013, y, z + 0.011)


# Windscreen • graduated sun band and screen-printed perimeter.
glass_top = glaze("Windscreen • tinted upper edge", (0.015, 0.036, 0.038), 0.78, 0.08)
n = glass_top.node_tree.nodes
l = glass_top.node_tree.links.new
t = n.new("ShaderNodeTexCoord")
t.location = (-930, 0)
a = n.new("ShaderNodeSeparateXYZ")
a.location = (-730, 0)
l(t.outputs["Generated"], a.inputs[0])
r = n.new("ShaderNodeValToRGB")
r.location = (-480, 455)
r.color_ramp.elements[0].color = (1, 1, 1, 1)
r.color_ramp.elements[1].color = (0.28, 0.47, 0.49, 1)
l(a.outputs["Z"], r.inputs[0])
l(r.outputs[0], next(q for q in n if q.type == "BSDF_TRANSPARENT").inputs[0])
l(r.outputs[0], next(q for q in n if q.type == "MIX_SHADER").inputs[0])


def ws(k, t, d):
    x, y, z = pane(-1, k, t)
    return (x - 0.58 * d, y, z + 0.81 * d)


grid(
    "Windscreen • sun band",
    [[ws(k, t, -0.002) for t in steps(-0.968, 0.968, 54)] for k in steps(0.775, 0.992, 13)],
    glass_top,
    True,
)
for s in [-1, 1]:

    def screen_border(k, t):
        x, y, z = pane(s, k, t)
        return (x - 0.002 * s, y, z - 0.003)

    for q in [-1, 1]:
        grid(
            "Screen • frit",
            [[screen_border(k, t * q) for t in steps(0.946, 0.997, 6)] for k in steps(0, 1, 25)],
            seal,
        )
    for end in [0, 1]:
        grid(
            "Screen • border",
            [
                [screen_border(k, t) for t in steps(-0.95, 0.95, 50)]
                for k in ([0.0, 0.032] if end == 0 else [0.975, 1])
            ],
            seal,
        )
# Plenum grilles and washer hardware
for q in [-1, 1]:

    def vent_pt(t, k, h=0):
        x = -1.075 + 0.103 * t * t - k
        X, Y, Z = deck(x, q * t)
        return (X, Y, Z + 0.003 + h)

    grid(
        "Scuttle • cowling",
        [[vent_pt(t, k) for t in steps(0.055, 0.88, 55)] for k in steps(-0.041, 0.064, 9)],
        rub,
    )
    for t in steps(0.108, 0.826, 43):
        tube("Scuttle • slot", [vent_pt(t, k, 0.0005) for k in [0.009, 0.051]], 0.0036, black, False, 1)
    box("Washer • nozzle", deck(-1.288, 0.35 * q), (0.027, 0.024, 0.014), charcoal, 0.006)
tube(
    "Wiper • rubber blade",
    [ws(0.048 + 0.062 * t, t, 0.012) for t in steps(0.018, 0.914, 38)],
    0.005,
    seal,
)
for a, b in [(0.042, 0.475), (0.475, 0.885)]:
    tube(
        "Wiper • spring",
        [ws(0.05 + 0.062 * t, t, 0.017 + 0.017 * sin(pi * (t - a) / (b - a))) for t in steps(a, b, 20)],
        0.004,
        charcoal,
    )
    for t in [a, b]:
        tube(
            "Blade • clip", [ws(0.05 + 0.062 * t, t, 0.012), ws(0.05 + 0.062 * t, t, 0.021)], 0.005, rub
        )
tube(
    "Monowiper • telescopic arm",
    [
        ws(k, t, h)
        for k, t, h in [
            (0.015, 0, 0.025),
            (0.051, 0.16, 0.037),
            (0.069, 0.32, 0.04),
            (0.081, 0.478, 0.038),
            (0.082, 0.48, 0.021),
        ]
    ],
    0.009,
    charcoal,
)
tube(
    "Monowiper • beam",
    [ws(k, t, h) for k, t, h in [(0.017, 0.01, 0.026), (0.032, 0.08, 0.033), (0.06, 0.215, 0.038)]],
    0.014,
    rub,
)
ball("Monowiper • pivot", ws(0.028, 0.003, 0.025), (0.062, 0.029), seal)
for s in [-1, 1]:
    window(
        "Mirror • sail",
        [(-0.921, 0.886), (-0.711, 1.033), (-0.709, 0.878)],
        seal,
        s,
        0.018,
        0.012,
        False,
    )
    # The driver's housing is longer and lower than the passenger's.
    half = 0.117 if s < 0 else 0.097
    high = 0.066 if s < 0 else 0.074
    yc = 0.824 + half

    def mirror(d, u, v):
        return (-0.777 + d + 0.197 * u, s * (yc + u - 0.182 * d), 0.979 + v + 0.037 * u - 0.05 * d)

    def casing(name, profile, material):
        return band(
            name,
            [
                [mirror(d, u, v) for u, v in squircle(0, 0, half * w, high * h, 0.48, 80)]
                for d, w, h in profile
            ],
            material,
            True,
        )

    box(
        "Mirror • pedestal",
        (-0.794, s * 0.835, 0.953),
        (0.111, 0.157, 0.065),
        seal,
        0.026,
        (0, 0.09, s * 0.18),
    )
    for j in range(3):
        box(
            "Mirror • rubber bellows",
            (-0.798, s * (0.821 + 0.012 * j), 0.96),
            (0.117, 0.008, 0.076),
            rub,
            0.003,
            (0, -0.03, 0),
        )
    casing(
        "Mirror • aerodynamic shell",
        [
            (-0.084, 0.025, 0.028),
            (-0.081, 0.428, 0.448),
            (-0.074, 0.72, 0.69),
            (-0.062, 0.88, 0.88),
            (-0.043, 0.963, 0.961),
            (-0.016, 0.999, 1),
            (0.02, 1, 0.997),
            (0.036, 0.995, 0.993),
        ],
        paint,
    )
    casing(
        "Mirror • black gasket",
        [
            (0.035, 1, 1),
            (0.04, 1.004, 1.006),
            (0.051, 1, 0.998),
            (0.056, 0.969, 0.956),
            (0.054, 0.921, 0.88),
            (0.049, 0.907, 0.865),
        ],
        charcoal,
    )
    casing(
        "Mirror • glass",
        [(0.053, 0.903, 0.848), (0.055, 0.901, 0.844), (0.059, 0.49, 0.452), (0.061, 0.025, 0.025)],
        chrome,
    )


# 15-hole cast alloys with recessed lug seats
group("03   Wheels   |   6½ J × 15")


def wheel():
    c = (0, 0, 0)

    def spin(n, p, m, res=120):
        return lathe(n, c, p, m, Y, res)

    prof = [
        (0.194, -0.077),
        (0.204, -0.091),
        (0.236, -0.099),
        (0.262, -0.099),
        (0.286, -0.094),
        (0.304, -0.083),
        (0.312, -0.068),
        (0.313, -0.06),
        (0.308, -0.055),
        (0.308, -0.051),
        (0.313, -0.049),
        (0.314, -0.021),
        (0.307, -0.019),
    ]
    spin("195 / 65 R15 • casing", prof + [(0.307, 0.019)] + [(r, -d) for r, d in prof[::-1]], tyre, 128)
    spin(
        "Tread • undertread", [(0.307, -0.02), (0.314, -0.016), (0.314, 0.016), (0.307, 0.02)], tyre, 128
    )
    vs = []
    fs = []
    for i in range(86):
        for j, (lo, hi) in enumerate(
            [(-0.083, -0.055), (-0.05, -0.02), (-0.016, 0.016), (0.02, 0.05), (0.055, 0.083)]
        ):
            a = tau * (i + 0.17 * (j % 2)) / 86
            k = len(vs)
            for h in [-0.002, 0.002]:
                for y, t in [(lo, 0), (lo, 0.059), (hi, 0.059), (hi, 0)]:
                    r = 0.314 + h - max(0, abs(y) - 0.066) * 0.46
                    b = a + t + abs(y) * 0.73
                    vs.append((r * cos(b), y, r * sin(b)))
            fs.extend(
                [
                    tuple(k + q for q in f)
                    for f in [(4, 5, 6, 7), (1, 2, 6, 5), (0, 4, 7, 3), (3, 7, 6, 2), (0, 1, 5, 4)]
                ]
            )
    mesh("Tread • chevron blocks", vs, fs, tread, False)
    for r, y, w in [
        (0.213, -0.094, 0.0019),
        (0.219, -0.096, 0.0009),
        (0.239, -0.099, 0.001),
        (0.278, -0.0967, 0.0014),
        (0.285, -0.094, 0.0009),
    ]:
        ring("Sidewall • mould rib", (0, y, 0), r, w, tread)
    # Molded texture and lettering on the sidewall.
    for r, b in [(0.223, -0.0956), (0.231, -0.0982), (0.273, -0.0981)]:
        ring("Tyre • sidewall rule", (0, b, 0), r, 0.00066, tread, n=120)
    for a0 in [0, pi]:
        verts = []
        faces = []
        for ang in steps(-0.828, 0.828, 101):
            k = len(verts)
            for a, d in [
                (ang - 0.002, 0.224),
                (ang + 0.002, 0.224),
                (ang + 0.019, 0.237),
                (ang + 0.015, 0.237),
            ]:
                verts.append((cos(a + a0) * d, -0.097 - (d - 0.224) * 0.19, sin(a + a0) * d))
            faces.append((k, k + 1, k + 2, k + 3))
        mesh("Tyre • bead striations", verts, faces, tread, False)
    for label, off, size in [
        ("TOURING", 0, 0.028),
        ("195/65 R15  91V", pi, 0.019),
        ("RADIAL", pi / 2, 0.014),
        ("TUBELESS", -pi / 2, 0.014),
    ]:
        for i, ch in enumerate(label):
            a = off + (i - (len(label) - 1) / 2) * size * 3.78
            text(
                "Sidewall • deboss",
                ch,
                (0.257 * sin(a), -0.1000, 0.257 * cos(a)),
                size,
                tread,
                (cos(a), 0, -sin(a)),
                (sin(a), 0, cos(a)),
                0.00073,
            )
    spin(
        "Rim • rolled outer lip",
        [
            (0.19, 0.085),
            (0.2, 0.083),
            (0.202, -0.078),
            (0.207, -0.09),
            (0.205, -0.098),
            (0.198, -0.101),
            (0.194, -0.1),
            (0.192, -0.093),
            (0.186, -0.086),
            (0.178, -0.086),
            (0.175, -0.091),
        ],
        alloy,
        120,
    )
    ring("Machined lip", (0, -0.099, 0), 0.201, 0.0021, chrome)
    spin("Barrel", [(0.198, -0.084), (0.19, -0.057), (0.19, 0.08), (0.199, 0.085)], darkmetal, 120)
    spin("Brake • hat", [(0, 0.015), (0.179, 0.015), (0.185, 0)], black, 120)
    spin("Brake • rotor", [(0.03, -0.037), (0.14, -0.037), (0.14, -0.044), (0.03, -0.044)], darkmetal)
    box("Caliper", (0.113, -0.051, 0.006), (0.055, 0.034, 0.116), darkmetal, 0.013)
    spin(
        "Face • domed centre",
        [
            (0.132, -0.089),
            (0.127, -0.09),
            (0.111, -0.094),
            (0.089, -0.096),
            (0.077, -0.093),
            (0.064, -0.083),
            (0.041, -0.081),
            (0, -0.081),
        ],
        alloy,
        120,
    )

    def pos(a, r, d):
        return (r * cos(a), d, r * sin(a))

    for i in range(15):
        a = i * tau / 15

        def shape(p, r, d):
            return [
                pos(
                    a + math.copysign(abs(cos(t)) ** p, cos(t)) * w,
                    r + math.copysign(abs(sin(t)) ** p, sin(t)) * h,
                    d,
                )
                for t in steps(0, tau, 32)[:-1]
            ]

        # tangent-angle/radius map
        rows = []
        for w, h, r, p, d in [
            (pi / 15, 0.022, 0.153, 0.001, -0.089),
            (0.171, 0.020, 0.153, 0.40, -0.09),
            (0.148, 0.0165, 0.153, 0.44, -0.089),
            (0.135, 0.015, 0.153, 0.46, -0.084),
            (0.121, 0.013, 0.153, 0.48, -0.063),
        ]:
            if p < 0.01:
                rows.append(
                    [
                        pos(
                            a + w * cos(t) / max(abs(cos(t)), abs(sin(t))),
                            r + h * sin(t) / max(abs(cos(t)), abs(sin(t))),
                            d,
                        )
                        for t in steps(0, tau, 32)[:-1]
                    ]
                )
            else:
                rows.append(shape(p, r, d))
        grid("Vent • radiused casting", rows, alloy, False, True)
        grid(
            "Vent • inner wall",
            [rows[-1], [(x, -0.054, z) for x, y, z in rows[-1]]],
            darkmetal,
            False,
            True,
        )
    for i in range(5):
        a = tau * i / 5 + 0.32
        cyl("Bolt • counterbore", pos(a, 0.056, -0.085), 0.013, 0.004, black, Y, 0.0015)
        cyl("Bolt • hexagon", pos(a, 0.056, -0.088), 0.008, 0.008, bright, Y, 0.001, 6)
    ring("Hub • reveal", (0, -0.083, 0), 0.036, 0.0022, seal)
    cyl("Hub • cap", (0, -0.086, 0), 0.035, 0.009, alloy, Y, 0.002)
    cyl("Hub • blue enamel", (0, -0.091, 0), 0.029, 0.004, blue, Y, 0.001)
    ring("Hub • bright edge", (0, -0.093, 0), 0.029, 0.0011, chrome)
    star((0, -0.094, 0), 0.024, 0.00182, alloy, X, Z)
    cyl("Valve", (0.182, -0.097, 0), 0.004, 0.019, seal, Y)


wheel()
parts = list(col.objects)
for s in [-1, 1]:
    for a in axles:
        root = obj(("Front" if a < 0 else "Rear") + (" • left" if s < 0 else " • right"), None)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 0.077
        root.location = (a, s * 0.744, 0.311)
        root.rotation_euler.z = (pi if s > 0 else 0) + (radians(-5.75) if a < 0 else 0)
        for p in parts:
            o = p if a > 0 and s > 0 else p.copy()
            if o != p:
                col.objects.link(o)
            o.parent = root
# bumper wraps
group("04   Bumpers   |   brightwork")
for s in [-1, 1]:

    def wrap(z, off):
        x = 2.34 + off
        P = [
            (x, 0, z),
            (x - 0.006, 0.37, z),
            (x - 0.024, 0.675, z),
            (x - 0.041, 0.761, z),
            (x - 0.066, 0.805, z),
            (x - 0.102, 0.834, z),
            (x - 0.164, 0.85, z),
            (2.073, 0.858, z),
        ]
        stop = 1.894 if s < 0 else 1.672
        P += [
            (stop + 0.064, 0.865, z),
            (stop + 0.018, 0.864, z),
            (stop + 0.005, 0.861, z),
            (stop, 0.849, z),
            (stop, 0.835, z),
        ]

        # Smooth the corner without moving the end tangent.
        dense = [P[0]]
        for i in range(len(P) - 1):
            a, b, c, e = (Vector(P[max(0, min(j, len(P) - 1))]) for j in [i - 1, i, i + 1, i + 2])
            tangent = (c - a).normalized() * (c - b).length
            other = (e - b).normalized() * (c - b).length
            for t in steps(0, 1, 8)[1:]:
                dense.append(
                    b.lerp(c, t * t * (3 - 2 * t)) + t * (1 - t) * ((1 - t) * tangent - t * other)
                )
        P = dense
        return [
            (s * a, d * b + (off - 0.008) * d * min(1, b / 0.82) ** 9, z)
            for d in [-1, 1]
            for a, b, z in (P[:0:-1] if d < 0 else P)
        ]

    for name, prof, m in [
        (
            "Apron",
            [
                (0.171, -0.114),
                (0.175, -0.047),
                (0.183, -0.024),
                (0.202, -0.017),
                (0.278, -0.012),
                (0.309, -0.021),
                (0.342, -0.021),
                (0.38, -0.027),
                (0.45, -0.038),
                (0.473, -0.047),
                (0.48, -0.052),
                (0.48, -0.115),
            ],
            sacco,
        ),
        (
            "Bumper • impact strip",
            [
                (0.319, -0.032),
                (0.329, 0.008),
                (0.343, 0.023),
                (0.355, 0.028),
                (0.412, 0.028),
                (0.436, 0.022),
                (0.448, 0.011),
                (0.456, -0.044),
            ],
            rub,
        ),
    ]:
        rows = [wrap(z, d) for z, d in prof]
        grid(name, rows, m, s < 0)
        for j in [0, -1]:
            end = [row[j] for row in rows]
            mesh("Bumper • return", end, [tuple(range(len(end)))], m, False)
    for z, d, r, m in [
        (0.46, 0.003, 0.0065, chrome),
        (0.469, -0.01, 0.004, seal),
        (0.322, -0.001, 0.005, seal),
        (0.181, -0.023, 0.006, rub),
    ]:
        tube("Bumper • edging", wrap(z, d), r, m)
    if s < 0:
        for u in [-1, 1]:
            for z in [0.233, 0.274]:

                def vent(v, h):
                    dx = interp(v, [(0, 0), (0.37, 0.006), (0.675, 0.024), (0.76, 0.041)])
                    return (-2.333 + dx - (z - 0.235) * 0.061, u * v, z + h)

                for v1, v2 in [(0.010, 0.201), (0.217, 0.429), (0.445, 0.654)]:
                    q = outline([(v1, -0.014), (v2, -0.014), (v2, 0.014), (v1, 0.014)], 0.009)
                    points = [vent(v, h) for v, h in path(q, 4, True)]
                    grid(
                        "Intake • slots",
                        [[vent(v, h) for v in steps(v1, v2, 14)] for h in [-0.014, 0.014]],
                        black,
                    )
                    tube("Intake • inset lip", points, 0.0034, sacco, True)
                    for v in steps(v1 + 0.013, v2 - 0.013, 12):
                        tube(
                            "Intake • mesh",
                            [vent(v, h) for h in [-0.011, 0.011]],
                            0.0013,
                            darkmetal,
                            False,
                            1,
                        )
        box("Air dam", (-2.258, 0, 0.166), (0.076, 1.418, 0.027), rub, 0.012)
    else:
        for y in [-0.58, -0.498]:
            cyl("Exhaust tip", (2.26, y, 0.149), 0.036, 0.181, darkmetal, X, 0.004)
            cyl("Exhaust • bore", (2.352, y, 0.149), 0.03, 0.003, black, X)
            ring("Exhaust • rim", (2.353, y, 0.149), 0.032, 0.003, chrome, X, 44)


def plate(s, x, z):
    u = (0, s, 0)
    box("Number plate • frame", (x, 0, z), (0.029, 0.539, 0.13), seal, 0.011)
    box("Number plate • enamel", (x + s * 0.016, 0, z), (0.007, 0.517, 0.111), white, 0.003)
    box("Plate • euroband", (x + s * 0.02, -s * 0.237, z), (0.003, 0.041, 0.107), blue, 0.001)
    for a in steps(0, tau, 12)[:-1]:
        cyl(
            "Union",
            (x + s * 0.022, s * (-0.237 + 0.012 * cos(a)), z + 0.024 + 0.012 * sin(a)),
            0.0018,
            0.001,
            gold,
            X,
            0.0003,
            8,
        )
    text("Plate • D", "D", (x + s * 0.022, -s * 0.237, z - 0.021), 0.031, white, u, Z)
    # Individually placed pressed characters and raised perimeter.
    for ch, v in zip("SW124", [-0.169, -0.038, 0.059, 0.128, 0.198]):
        o = text("Plate • emboss", ch, (x + s * 0.0205, s * v, z - 0.001), 0.106, black, u, Z, 0.0009)
        o.scale.x = 0.705 if ch == "W" else 0.857
        o.data.bevel_depth = 0.00156
    tube(
        "Plate • keyline",
        [
            (x + s * 0.02, s * t, z + v)
            for t, v in outline(
                [(-0.255, -0.052), (0.255, -0.052), (0.255, 0.052), (-0.255, 0.052)], 0.009
            )
        ],
        0.00185,
        seal,
        True,
    )
    for t in [-0.196, 0.226]:
        cyl("Plate • rivet", (x + s * 0.022, s * t, z + 0.039), 0.0036, 0.0024, nickel, X, 0.0006, 16)
    for k, h in enumerate([0.019, -0.018]):
        cyl("Plate • seal", (x + s * 0.023, -s * 0.107, z + h), 0.014, 0.002, [gold, alloy][k], X)
        for a in steps(0, tau, 18)[:-1]:
            tube(
                "Seal • registration ticks",
                [(x + s * 0.025, s * (-0.107 + r * cos(a)), z + h + r * sin(a)) for r in [0.008, 0.011]],
                0.0004,
                charcoal,
                False,
                1,
            )
        cyl("Plate • roundel", (x + s * 0.024, -s * 0.107, z + h), 0.0045, 0.001, seal, X, 0.0003, 12)
        ring("Plate • seal", (x + s * 0.024, -s * 0.107, z + h), 0.012, 0.001, darkmetal, X, 28)


plate(-1, -2.376, 0.383)
plate(1, 2.324, 0.662)


group("05   Lighting   |   grille & insignia")


def nose(y, z):
    return -2.357 + 0.134 * (z - 0.48) + 0.055 * y * y


def surround(y0, y1, z0, z1, d, r=0.035):
    return [
        (nose(y, z) + d, y, z)
        for y, z in path(outline([(-y0, z0), (y0, z0), (y1, z1), (-y1, z1)], r, 9), 6, True)
    ]


# Chrome shell rolled around a tapered opening, with a recessed waffle matrix.
band(
    "Radiator • deep chrome surround",
    [
        surround(0.354, 0.379, 0.479, 0.831, 0.047, 0.064),
        surround(0.354, 0.378, 0.478, 0.831, 0.021, 0.064),
        surround(0.351, 0.375, 0.48, 0.831, 0.006, 0.065),
        surround(0.344, 0.37, 0.485, 0.83, -0.002, 0.063),
        surround(0.333, 0.358, 0.493, 0.822, -0.007, 0.057),
        surround(0.322, 0.345, 0.501, 0.803, -0.009, 0.047),
        surround(0.318, 0.341, 0.505, 0.799, -0.005, 0.046),
        surround(0.316, 0.339, 0.507, 0.796, 0.002, 0.044),
        surround(0.316, 0.339, 0.507, 0.796, 0.023, 0.044),
    ],
    chrome,
)
tube("Radiator • rubber bed", surround(0.354, 0.377, 0.48, 0.831, 0.039, 0.064), 0.006, seal, True)
tube("Grille • inner trim", surround(0.318, 0.341, 0.505, 0.799, 0.004, 0.045), 0.0032, bright, True)


def width_g(z):
    return 0.316 + 0.079 * (z - 0.506)


def gpoint(t, z, d):
    y = t * width_g(z)
    return (nose(y, z) + d, y, z)


grid(
    "Grille • shadow box",
    [[gpoint(t, z, 0.026) for t in steps(-1.02, 1.02, 32)] for z in [0.5, 0.802]],
    wireMat,
    True,
)
for i, t in enumerate(steps(-0.98, 0.98, 46)):
    grid(
        "Grille • vertical fins",
        [
            [
                gpoint(t + u, z, d)
                for u, d in [(-0.006, 0.026), (-0.006, 0.012), (0.006, 0.012), (0.006, 0.026)]
            ]
            for z in [0.507, 0.798]
        ],
        charcoal,
    )
for z in steps(0.511, 0.793, 20):
    grid(
        "Grille • louvre",
        [
            [
                gpoint(t, z + h, d)
                for h, d in [
                    (-0.0023, 0.024),
                    (-0.0022, 0.009),
                    (-0.001, 0.0065),
                    (0.001, 0.0065),
                    (0.002, 0.009),
                    (0.003, 0.024),
                ]
            ]
            for t in steps(-1, 1, 28)
        ],
        darkmetal,
    )
for z in steps(0.564, 0.738, 3):
    grid(
        "Grille • chrome lamella",
        [
            [
                gpoint(t, z + h, d)
                for h, d in [
                    (-0.004, 0.01),
                    (-0.0035, 0),
                    (-0.0025, -0.002),
                    (0.002, -0.002),
                    (0.0035, 0),
                    (0.004, 0.009),
                ]
            ]
            for t in steps(-1.016, 1.016, 36)
        ],
        chrome,
    )
grid(
    "Grille • centre stile",
    [
        [
            (nose(y, z) + d, y, z)
            for y, d in [
                (-0.008, 0.016),
                (-0.008, -0.002),
                (-0.006, -0.006),
                (-0.002, -0.008),
                (0.002, -0.008),
                (0.006, -0.006),
                (0.008, -0.002),
                (0.008, 0.016),
            ]
        ]
        for z in [0.501, 0.802]
    ],
    chrome,
)
# Domed stand and spring loaded hood ornament.
lathe(
    "Mascot • base",
    (-2.294, 0, 0.829),
    [(0.029, 0), (0.03, 0.002), (0.027, 0.007), (0.021, 0.01), (0.007, 0.011), (0, 0.012)],
    chrome,
    Z,
    64,
)
cyl("Mascot • enamel", (-2.294, 0, 0.839), 0.021, 0.003, blue)
ring("Mascot • ring", (-2.294, 0, 0.841), 0.019, 0.0013, chrome, Z)
cyl("Mascot • pivot", (-2.294, 0, 0.846), 0.011, 0.012, chrome, Z, 0.002)
tube("Mascot • stem", [(-2.294, 0, 0.846), (-2.29, 0, 0.868)], 0.0043, chrome)
star((-2.284, 0, 0.909), 0.045, 0.003, bright, (0, -1, 0), (0.132, 0, 0.991))
for s in [-1, 1]:
    grid(
        "Radiator • bonnet return",
        [
            [
                (
                    nose(0, 0.831) + 0.014 + u * 0.075,
                    s * y,
                    0.828 - 0.003 * u - 0.018 * u * (y / 0.369) ** 2,
                )
                for y in steps(0.0, 0.369, 36)
            ]
            for u in steps(0, 1, 10)
        ],
        chrome,
        s < 0,
    )

    # Surface coordinates follow the corner radius, including the amber side return.
    def lamp(y, z, d=0):
        k = max(0, y - 0.691)
        f = min(1, k / 0.132)
        return (
            -2.336 + 0.123 * (z - 0.55) + 0.061 * y * y + 0.13 * k + 5.28 * k * k + d * (1 - f),
            s * (y + 0.012 * f - d * f),
            z - 0.012 * f,
        )

    def edge(y, z, w, h, r=0.012, d=0):
        return [
            lamp(t, v, d)
            for t, v in path(
                outline([(y - w, z - h), (y + w, z - h), (y + w, z + h), (y - w, z + h)], r, 7), 5, True
            )
        ]

    def face(name, lo, hi, z0, z1, d, m):
        return grid(
            name, [[lamp(y, z, d) for y in steps(lo, hi, 45)] for z in steps(z0, z1, 6)], m, s > 0
        )

    face("Headlight • tray", 0.337, 0.718, 0.526, 0.76, 0.044, black)
    face("Headlight • top return", 0.34, 0.713, 0.745, 0.751, 0.006, seal)
    band(
        "Headlight • rear casting",
        [
            edge(0.521, 0.645, 0.18, 0.111, 0.02, 0.039),
            edge(0.521, 0.645, 0.18, 0.111, 0.02, 0.003),
            edge(0.521, 0.645, 0.174, 0.106, 0.017, -0.002),
            edge(0.521, 0.645, 0.171, 0.103, 0.016, 0.001),
        ],
        seal,
    )
    band(
        "Headlight • silvered surround",
        [
            edge(0.521, 0.645, 0.171, 0.103, 0.016, 0.001),
            edge(0.521, 0.645, 0.166, 0.099, 0.015, 0.003),
            edge(0.521, 0.645, 0.159, 0.092, 0.014, 0.011),
            edge(0.521, 0.645, 0.158, 0.09, 0.015, 0.028),
        ],
        reflect,
    )
    face("Headlight • reflector base", 0.357, 0.692, 0.548, 0.746, 0.039, bright)
    # Twin optics with individual fluted parabolic dishes, collars and bulb caps.
    for ix, (y, r, h) in enumerate([(0.434, 0.067, 0.079), (0.592, 0.086, 0.083)]):
        z = 0.647
        loops = []
        for u in steps(0.099, 1, 18):
            ring_points = []
            for a in steps(0, tau, 96)[:-1]:
                t = u * r * signpow(cos(a), 1 - 0.46 * u**3)
                k = u * h * signpow(sin(a), 1 - 0.46 * u**3)
                depth = 0.038 - 0.029 * u * u + 0.00031 * u * math.cos(a * 24)
                ring_points.append(lamp(y + t, z + k, depth))
            loops.append(ring_points)
        grid("Optic • dipped beam" if ix else "Optic • wide beam", loops, reflect, False, True)
        tube("Optic • rolled rim", loops[-1], 0.0026, bright, True)
        tube(
            "Optic • joint",
            [lamp(t, v, 0.015) for t, v in squircle(y, z, r + 0.003, h + 0.003, 0.55)],
            0.0025,
            dusk,
            True,
        )
        tube(
            "Halogen • reflector neck",
            [lamp(t, v, 0.032) for t, v in squircle(y, z, 0.022, 0.022, 1)],
            0.0022,
            nickel,
            True,
        )
        ball("Halogen • bulb", lamp(y, z, 0.022), (0.011, 0.012), bronze)
        ball("Halogen • glare cap", lamp(y, z, 0.009), (0.012, 0.012), nickel)
        tube(
            "Halogen • support",
            [lamp(y, z, 0.01), lamp(y + 0.002, 0.615, 0.015), lamp(y + 0.002, 0.575, 0.018)],
            0.0021,
            nickel,
        )
    tube("Headlight • partition", [lamp(0.504, z, 0.007) for z in [0.56, 0.736]], 0.0029, bright)
    # A single pressed glass sheet. Its lenticular arcs change pitch across the beam zones.
    for j, (z0, z1, count) in enumerate(
        [
            (0.544, 0.568, 52),
            (0.568, 0.589, 41),
            (0.589, 0.66, 63),
            (0.66, 0.709, 48),
            (0.709, 0.727, 39),
            (0.727, 0.746, 45),
        ]
    ):
        rows = []
        for t in (0, 0.09, 0.5, 0.91, 1):
            row = []
            z = z0 + t * (z1 - z0)
            for i in range(count * 6 + 1):
                u = i / (count * 6)
                y = 0.351 + 0.34 * u
                depth = (
                    -0.0036
                    - 0.0032 * sin(pi * u) ** 2
                    - 0.00047 * sin(pi * (i % 6) / 6) ** 2
                    - 0.00025 * sin(pi * t)
                )
                row.append(lamp(y, z, depth))
            rows.append(row)
        grid("Pressed glass • beam zone", rows, lens, s > 0)
        if j > 0:
            tube(
                "Lens • horizontal cut",
                [lamp(y, z0, -0.0065) for y in steps(0.355, 0.687, 52)],
                0.00042,
                bright,
            )
    tube("Lens • polished edge", edge(0.521, 0.645, 0.169, 0.1, 0.013, -0.005), 0.0023, lens, True)
    for stamp, y in [("BOSCH", 0.611), ("H4", 0.458)]:
        label = text(
            "Lens • glass marks",
            stamp,
            lamp(y, 0.73, -0.008),
            0.009,
            bright,
            (-s * 0.061, -1, 0),
            (0.122, 0, 0.993),
            0.00012,
        )
        label.data.bevel_depth = 0.000058
    tube(
        "Optic • stamp circle",
        [lamp(y, z, -0.009) for y, z in squircle(0.415, 0.731, 0.008, 0.008, 1, 28)],
        0.00052,
        bright,
        True,
    )
    text(
        "Optic • mark",
        "E1",
        lamp(0.415, 0.731, -0.009),
        0.008,
        bright,
        (0, -1, 0),
        (0.122, 0, 0.993),
        0.00015,
    )
    for y in [0.376, 0.667]:
        for z in [0.564, 0.725]:
            cyl("Lens • index", lamp(y, z, -0.007), 0.003, 0.003, reflect, X, 0.0004, 16)
    # Amber turn signal with moulded prisms and a darker peripheral seal.
    face("Corner • back", 0.69, 0.823, 0.534, 0.755, 0.005, orange)
    for j, (z0, z1) in enumerate(
        [(0.542, 0.566), (0.566, 0.599), (0.599, 0.692), (0.692, 0.719), (0.719, 0.745)]
    ):
        rows = []
        for z in steps(z0, z1, 5):
            row = []
            for i in range(145):
                y = 0.696 + 0.124 * i / 144
                row.append(
                    lamp(
                        y,
                        z,
                        -0.005
                        - 0.00195 * sin(pi * i / 6) ** 2
                        - 0.0007 * sin(pi * (z - z0) / (z1 - z0)),
                    )
                )
            rows.append(row)
        grid("Indicator • catadioptric flutes", rows, amber, s > 0)
        tube(
            "Indicator • prism break",
            [lamp(y, z0, -0.005) for y in steps(0.698, 0.82, 36)],
            0.0014,
            orange,
        )
    for y in [0.694, 0.821]:
        tube("Lamp • seal", [lamp(y, z, -0.005) for z in [0.536, 0.749]], 0.0032, seal)
    for z in [0.536, 0.75]:
        tube("Lamp • trim", [lamp(y, z, -0.002) for y in steps(0.359, 0.82, 64)], 0.005, seal)
    # Painted return below the lamps and metal brow into the wings.
    grid(
        "Front • valance",
        [
            [lamp(y, z, d) for y in steps(0.342, 0.82, 76)]
            for z, d in [
                (0.472, 0.016),
                (0.477, -0.002),
                (0.5, -0.004),
                (0.529, -0.003),
                (0.533, 0.001),
                (0.535, 0.018),
            ]
        ],
        paint,
        s > 0,
    )
    brow = []
    for k in steps(0, 1, 12):
        row = []
        for y in steps(0.345, 0.821, 69):
            p = Vector(lamp(y, 0.754, 0.001))
            u = min(1, y / side(-2.267, belt(-2.267)))
            x = -2.267 + 0.147 * fade((y - 0.674) / 0.147)
            q = Vector(deck(x, u))
            q.y = s * (y + 0.011 * fade((y - 0.69) / 0.13))
            q.z = max(0.762, 0.803 - 0.04 * fade((y - 0.352) / 0.381))
            q.x += 0.009
            v = p.lerp(q, k)
            v.z += (q.z - 0.754) * 0.265 * sin(pi * k)
            row.append(v)
        brow.append(row)
    grid("Wing • brow", brow, paint, s > 0)
    # Bosch headlight wash/wipe assembly.
    y = 0.396
    cyl("Wash/wipe • fulcrum", lamp(y, 0.511, -0.012), 0.014, 0.023, seal, X, 0.003, 32)
    cyl("Wash/wipe • spindle", lamp(y, 0.511, -0.025), 0.008, 0.013, nickel, X, 0.002, 24)
    tube(
        "Wash/wipe • arm",
        [
            lamp(t, z, -0.032)
            for t, z in [(0.396, 0.511), (0.426, 0.523), (0.492, 0.562), (0.547, 0.569)]
        ],
        0.0054,
        charcoal,
    )
    tube("Wash/wipe • jet", [lamp(0.438, 0.532, -0.035), lamp(0.448, 0.546, -0.035)], 0.0034, rub)
    tube(
        "Wash/wipe • blade",
        [lamp(t, 0.565 + (t - 0.539) * 0.019, -0.013) for t in steps(0.411, 0.676, 30)],
        0.0053,
        seal,
    )
    tube(
        "Wash/wipe • yoke",
        [
            lamp(t, 0.568, -0.017 - 0.012 * sin(pi * (t - 0.443) / 0.204))
            for t in steps(0.443, 0.647, 28)
        ],
        0.0036,
        charcoal,
    )
    cyl("Wash/wipe • pivot", lamp(0.547, 0.569, -0.028), 0.0057, 0.008, charcoal, X, 0.001, 18)

    # ribbed corner rear lamps
    def rear(y, z, d):
        k = max(0, y - 0.71)
        f = min(1, k / 0.115)
        return (2.349 - 0.062 * y * y - 7.45 * k * k + d * (1 - f), s * (y + 0.013 * f + d * f), z)

        grid(
            "Tail • reflector bed",
            [[rear(y, z, -0.019) for y in steps(0.356, 0.82, 62)] for z in [0.533, 0.756]],
            black,
        )

    for z in [0.536, 0.605, 0.678, 0.753]:
        tube(
            "Tail • recessed border",
            [rear(y, z, -0.006) for y in steps(0.36, 0.825, 70)],
            0.006,
            edge_red,
        )
    for j, (z0, z1, m) in enumerate([(0.533, 0.605, red), (0.607, 0.677, red), (0.679, 0.754, amber)]):
        for lo, hi, material in (
            [(0.364, 0.489, clear), (0.49, 0.825, m)] if j == 2 else [(0.364, 0.825, m)]
        ):
            grid(
                "Tail • fluted lens",
                [
                    [rear(y, z, d) for y in steps(lo, hi, 52)]
                    for z, d in [
                        (z0, -0.013),
                        (z0 + 0.007, 0),
                        (z0 + 0.019, 0.004),
                        (z1 - 0.012, 0.002),
                        (z1, -0.013),
                    ]
                ],
                material,
                s < 0,
            )
            for z in steps(z0 + 0.011, z1 - 0.015, 8):
                tube(
                    "Tail • prismatic rib",
                    [rear(y, z, 0.003) for y in steps(lo, hi, 65)],
                    0.00145,
                    material,
                    res=1,
                )
    for z in [0.529, 0.759]:
        tube("Lamp • perimeter", [rear(y, z, 0) for y in steps(0.36, 0.826, 42)], 0.006, seal)
    for y in [0.36, 0.825]:
        tube("Lens • outer seal", [rear(y, z, 0.002) for z in [0.53, 0.756]], 0.005, seal)
    tube(
        "Boot • shut line",
        [
            (2.309, s * 0.353, 0.524),
            (2.309, s * 0.353, 0.769),
            (2.308, s * 0.585, 0.788),
            (2.302, s * 0.593, 0.952),
        ],
        0.004,
        black,
    )
box("Boot • black inset", (2.304, 0, 0.647), (0.029, 0.715, 0.244), rub, 0.014)
box("Boot • handle", (2.332, 0, 0.774), (0.049, 0.638, 0.033), chrome, 0.009)
cyl("Boot • button", (2.359, 0, 0.773), 0.014, 0.013, seal, X)
star((2.313, 0, 0.864), 0.05, 0.0033, chrome, Y, Z)
for name, y in zip("300E", [-0.546, -0.501, -0.454, -0.391]):
    glyph = text("Boot • raised badge", name, (2.302, y, 0.86), 0.073, chrome, Y, Z, 0.0031)
    glyph.data.bevel_depth = 0.00115
    glyph.scale.x = 0.902
box("Boot • hand recess", (2.326, 0, 0.749), (0.039, 0.451, 0.021), black, 0.006)
for y in (-0.177, 0.177):
    box("Number plate • illumination", (2.341, y, 0.757), (0.024, 0.086, 0.011), clear, 0.004)
cyl("Aerial • foot", deck(1.894, -0.826), 0.025, 0.016, seal, Z, 0.0022)
cyl(
    "Aerial • ferrule",
    Vector(deck(1.894, -0.826)) + Vector((0, 0, 0.01)),
    0.015,
    0.013,
    bright,
    Z,
    0.0012,
)
cyl("Aerial • cap", Vector(deck(1.894, -0.826)) + Vector((0, 0, 0.019)), 0.009, 0.011, chrome, Z, 0.001)

group("06   Cabin   |   leather & Zebrano")
box("Carpet", (0.24, 0, 0.357), (2.57, 1.537, 0.088), dash, 0.04)
for s in [-1, 1]:
    y = s * 0.389
    box("Door card", (-0.014, s * 0.768, 0.65), (1.875, 0.091, 0.465), tan, 0.039)
    box("Door • cap", (0.137, s * 0.76, 0.854), (2.162, 0.117, 0.088), dash, 0.029, (0, -0.025, 0))
    box("Veneer", (0.137, s * 0.707, 0.806), (2.12, 0.024, 0.057), wood, 0.008, (0, -0.025, 0))
    for x in [-0.25, 0.703]:
        box("Door • pull", (x, s * 0.678, 0.635), (0.41, 0.082, 0.072), tan, 0.023)
        box("Door • latch", (x - 0.15, s * 0.69, 0.757), (0.15, 0.036, 0.049), seal, 0.009)
        box("Door • lever", (x - 0.15, s * 0.665, 0.761), (0.09, 0.017, 0.017), chrome, 0.006)
    for x, z in [(0.047, 0.514), (0.992, 0.556)]:
        rear = x > 0.5
        angle = 0.26 if rear else 0.21
        u = 0.21 if rear else 0.132
        box("Seat • cushion", (x - 0.164, y, z), (0.539, 0.558, 0.144), tan, 0.064, (0, 0.081, 0))
        box("Seat • back", (x + 0.073, y, z + 0.313), (0.165, 0.542, 0.611), tan, 0.071, (0, angle, 0))
        for sign in [-1, 1]:
            box(
                "Seat • bolster",
                (x + 0.013, y + sign * 0.219, z + 0.291),
                (0.17, 0.123, 0.562),
                tan,
                0.059,
                (0, angle, 0),
            )
            tube(
                "Seat • piping",
                [
                    (x - 0.073 + sin(angle) * t, y + sign * 0.181, z + 0.298 + cos(angle) * t)
                    for t in [-0.24, 0.241]
                ],
                0.003,
                stitch,
            )
            cyl("Headrest • post", (x + u, y + sign * 0.087, z + 0.635), 0.009, 0.159, chrome, Z)
        for k in range(-3, 4):
            box(
                "Seat • fluted hide",
                (x - 0.006, y + k * 0.05, z + 0.304),
                (0.056, 0.0493, 0.473),
                perforated,
                0.022,
                (0, angle, 0),
            )
            box(
                "Seat • squab",
                (x - 0.2, y + k * 0.05, z + 0.067),
                (0.383, 0.0493, 0.038),
                perforated,
                0.016,
                (0, 0.081, 0),
            )
        # Curved, padded restraints with inset colour-matched piping.
        hx = x + u
        hz = z + (0.664 if not rear else 0.612)

        def head(d, k):
            pts = []
            for a in steps(0, tau, 60)[:-1]:
                q = 0.164 * k * signpow(cos(a), 0.51)
                h = 0.08 * k * signpow(sin(a), 0.53)
                pts.append(
                    (
                        hx + d - 0.019 * (q / 0.164) ** 2 + 0.144 * h,
                        y + q,
                        hz + h + 0.008 * (q / 0.164) ** 2,
                    )
                )
            return pts

        band(
            "Head restraint",
            [
                head(d, k)
                for d, k in [
                    (-0.073, 0.02),
                    (-0.072, 0.58),
                    (-0.065, 0.83),
                    (-0.048, 0.965),
                    (-0.016, 1),
                    (0.018, 0.99),
                    (0.048, 0.945),
                    (0.064, 0.81),
                    (0.071, 0.54),
                    (0.074, 0.02),
                ]
            ],
            tan,
            True,
        )
        tube("Headrest • piping", head(-0.045, 0.975), 0.0018, stitch, True)
        tube("Headrest • seam", head(0.052, 0.931), 0.0014, stitch, True)
        if not rear:
            box(
                "Seat • back pocket",
                (x + 0.164, y, z + 0.236),
                (0.038, 0.401, 0.235),
                tan,
                0.016,
                (0, angle, 0),
            )
            tube(
                "Seat • pocket binding",
                [
                    (x + 0.211 - 0.016 * (w / 0.2) ** 2, y + w, z + 0.346 + 0.016 * (w / 0.2) ** 2)
                    for w in steps(-0.2, 0.2, 23)
                ],
                0.004,
                stitch,
            )
        # Continuous seatbelt webbing, guide, and tongue receiver.
        rail_x = 0.177 if not rear else 1.2
        guide = (rail_x, 0.657 * s, 1.172 if not rear else 1.106)
        box("Seat belt • swivel", guide, (0.076, 0.031, 0.071), rub, 0.014, (0, 0.16, 0))
        grid(
            "Seat belt • woven strap",
            [
                [(x1 + d, 0.65 * s, h) for d in [-0.022, 0.022]]
                for x1, h in [
                    (rail_x, guide[2]),
                    (rail_x - 0.028, 1.06),
                    (rail_x - 0.092, 0.88),
                    (rail_x - 0.196, 0.59),
                    (rail_x - 0.21, 0.455),
                ]
            ],
            dash,
        )
        box(
            "Seat belt • buckle",
            (x - 0.088, y - s * 0.296, z + 0.1),
            (0.052, 0.039, 0.115),
            seal,
            0.012,
            (0, -0.23, 0),
        )
        box(
            "Seat belt • release",
            (x - 0.099, y - s * 0.296, z + 0.154),
            (0.035, 0.026, 0.012),
            red,
            0.003,
            (0, -0.23, 0),
        )


box("Rear • centre", (1.063, 0, 0.824), (0.212, 0.264, 0.612), tan, 0.051, (0, 0.26, 0))
box("Parcel shelf", (1.437, 0, 0.931), (0.556, 1.492, 0.079), dash, 0.029)
box("Dash • crash pad", (-0.806, 0, 0.824), (0.512, 1.477, 0.153), dash, 0.062)
box("Dash • fascia", (-0.662, 0, 0.717), (0.25, 1.436, 0.167), tan, 0.031)
box("Fascia • Zebrano", (-0.529, 0, 0.771), (0.036, 1.391, 0.093), wood, 0.014)
box("Clock binnacle", (-0.672, -0.382, 0.888), (0.285, 0.453, 0.172), dash, 0.072)
box("Instruments", (-0.523, -0.382, 0.881), (0.021, 0.393, 0.121), black, 0.01)
for y, r in [(-0.502, 0.046), (-0.382, 0.057), (-0.262, 0.046)]:
    ring("Instrument ring", (-0.51, y, 0.879), r, 0.0026, alloy, X)
    for a in steps(-0.7, pi + 0.7, 26):
        tube(
            "Gauge • division",
            [(-0.507, y + d * cos(a), 0.879 + d * sin(a)) for d in [r * 0.81, r * 0.95]],
            0.00084,
            white,
        )
    tube("Gauge • needle", [(-0.504, y, 0.879), (-0.504, y - 0.75 * r, 0.87)], 0.0015, amber)
cyl("Steering column", (-0.461, -0.382, 0.781), 0.05, 0.183, dash, X, 0.007)
U = Vector(Y)
V = Vector((-0.34, 0, 0.94))
C = Vector((-0.357, -0.382, 0.813))
tube(
    "Steering • leather rim",
    [C + 0.187 * (U * cos(a) + V * sin(a)) for a in steps(0, tau, 88)[:-1]],
    0.018,
    dash,
    True,
    4,
)
for a in [0.25, -0.81, pi - 0.25, pi + 0.81]:
    tube("Steering • spoke", [C + d * (U * cos(a) + V * sin(a)) for d in [0.041, 0.18]], 0.023, dash)
box("Airbag", C, (0.075, 0.229, 0.151), dash, 0.032, (0, -0.345, 0))
star(C + Vector((0.039, 0, 0.014)), 0.029, 0.002, chrome, U, V)
box("Centre tunnel", (-0.062, 0, 0.511), (0.93, 0.242, 0.231), dash, 0.031)
box("Console • veneer", (-0.188, 0, 0.627), (0.485, 0.223, 0.027), wood, 0.012)
box("Shift gate", (-0.189, 0, 0.645), (0.179, 0.134, 0.014), black, 0.006)
cyl("Selector", (-0.181, 0, 0.696), 0.011, 0.108, chrome)
box("Selector • leather", (-0.181, 0, 0.757), (0.089, 0.041, 0.071), dash, 0.019)
box("Armrest", (0.136, 0, 0.684), (0.346, 0.205, 0.139), tan, 0.048)
box("Centre stack", (-0.486, 0, 0.736), (0.106, 0.285, 0.322), wood, 0.017, (0, -0.29, 0))


# Dashboard. Work in the inclined plane of the centre fascia.
def face_x(z):
    return -0.423 - 0.305 * (z - 0.736)


def panel_box(name, y, z, w, h, material, offset=0.0, depth=0.014, b=0.003):
    return box(name, (face_x(z) + offset, y, z), (depth, w, h), material, b, (0, -0.29, 0))


def lettering(name, body, y, z, size, material=ivory, xoff=0.016):
    return text(name, body, (face_x(z) + xoff, y, z), size, material, Y, (-0.286, 0, 0.958), 0.00019)


def ventbank(y, z, x, w=0.104, h=0.056):
    box("Air vent • frame", (x, y, z), (0.028, w + 0.014, h + 0.014), rub, 0.007)
    box("Air vent • opening", (x + 0.015, y, z), (0.008, w, h), black, 0.003)
    for k in steps(-h * 0.386, h * 0.386, 6):
        box(
            "Air vent • louvre",
            (x + 0.022, y, z + k),
            (0.012, w - 0.004, 0.0034),
            dash,
            0.001,
            (0, -0.26, 0),
        )
    for k in [-0.285, 0.28]:
        box(
            "Air vent • vertical blade",
            (x + 0.019, y + w * k, z),
            (0.009, 0.0028, h - 0.004),
            charcoal,
            0.0012,
        )
    box("Air vent • tab", (x + 0.032, y, z + 0.006), (0.013, 0.022, 0.009), rub, 0.002)
    box("Air vent • index", (x + 0.039, y, z + 0.006), (0.0015, 0.014, 0.0021), bright, 0.0005)


for sig in [-1, 1]:
    ventbank(0.645 * sig, 0.832, -0.524, 0.11, 0.066)
    ventbank(0.067 * sig, 0.863, face_x(0.863) - 0.002, 0.112, 0.055)
    box("Sun visor", (-0.252, 0.302 * sig, 1.356), (0.161, 0.436, 0.034), tan, 0.014, (0, -0.118, 0))
    for x in [-0.259, 0.632]:
        tube(
            "Grab handle",
            [
                (x + k, sig * (0.607 + b), 1.319 + h)
                for k, b, h in [
                    (-0.076, 0.024, 0.018),
                    (-0.073, -0.012, 0.0),
                    (-0.057, -0.014, -0.006),
                    (0.057, -0.014, -0.006),
                    (0.073, -0.012, 0.0),
                    (0.076, 0.024, 0.018),
                ]
            ],
            0.008,
            tan,
        )
    grid(
        "Door • pillar lining",
        [[(x, sig * (gy(x, z) - 0.016), z) for x in [0.148, 0.206]] for z in steps(0.878, 1.36, 20)],
        tan,
    )
grid(
    "Headlining",
    [
        [(x, y, z - 0.018) for x, y, z in [roof(x, t) for t in steps(-0.993, 0.993, 37)]]
        for x in steps(-0.323, 1.049, 31)
    ],
    tan,
)
box("Reading lamps", (-0.217, 0, 1.37), (0.161, 0.173, 0.03), tan, 0.012)
box("Reading lamps • lens", (-0.207, 0, 1.352), (0.111, 0.125, 0.009), clear, 0.004)
box("Lid • glovebox", (-0.524, 0.395, 0.685), (0.051, 0.463, 0.126), tan, 0.012)
box("Glovebox • pull", (-0.501, 0.395, 0.708), (0.026, 0.155, 0.036), dash, 0.011)
cyl("Glovebox • lock", (-0.487, 0.404, 0.708), 0.009, 0.006, nickel, X, 0.0009, 24)
for x in [-0.884, -0.803]:
    for s in [-1, 1]:
        box("Windscreen • demister vent", (x, s * 0.395, 0.900), (0.019, 0.487, 0.006), seal, 0.003)
        for u in steps(-0.23, 0.23, 18):
            box("Demister • vanes", (x, s * 0.395 + u, 0.903), (0.017, 0.002, 0.001), dash, 0.0004)
# Hazard, defogger and rocker switches.
panel_box("Controls", 0, 0.798, 0.253, 0.041, black)
for i, y in enumerate(steps(-0.106, 0.106, 7)):
    panel_box("Rocker switch", y, 0.798, 0.029, 0.031, red if i == 3 else charcoal, 0.011, 0.012)
    if i == 3:
        tube(
            "Hazard",
            [(face_x(z) + 0.022, t, z) for t, z in [(-0.008, 0.794), (0, 0.807), (0.008, 0.794)]],
            0.00085,
            white,
            True,
        )
    else:
        panel_box("Symbol", y, 0.799, 0.011, 0.007, bright, 0.017, 0.001)
        panel_box("Symbol • field", y, 0.799, 0.009, 0.004, black, 0.018, 0.001)
panel_box("Heating and ventilation", 0, 0.734, 0.246, 0.071, seal)
for i, y in enumerate([-0.083, 0, 0.083]):
    z = 0.734
    cyl("Climate • collar", (face_x(z) + 0.011, y, z), 0.029, 0.011, charcoal, X, 0.002, 40)
    cyl("Climate • knob", (face_x(z) + 0.019, y, z), 0.02, 0.021, rub, X, 0.004, 40)
    ring("Climate • ring", (face_x(z) + 0.021, y, z), 0.023, 0.00095, nickel, X, 48)
    box(
        "Climate • paddle",
        (face_x(z) + 0.033, y, z),
        (0.009, 0.011, 0.038),
        seal,
        0.003,
        (0.58 - i * 0.51, 0, 0),
    )
    for ang in steps(-0.57, pi + 0.57, 13):
        tube(
            "Temperature scale",
            [(face_x(z) + 0.018, y + r * cos(ang), z + r * sin(ang)) for r in [0.024, 0.028]],
            0.00087,
            ivory if i == 1 else blue if ang > pi / 2 else red,
        )
panel_box("Cassette radio", 0, 0.651, 0.208, 0.069, seal, 0.008)
panel_box("Cassette • slot", 0.028, 0.668, 0.129, 0.012, black, 0.017)
panel_box("Radio • LCD", 0.015, 0.645, 0.089, 0.019, wireMat, 0.024)
lettering("Radio • readout", "FM   101.4", 0.015, 0.645, 0.012, gold, 0.033)
lettering("Radio • label", "BECKER", -0.067, 0.670, 0.008, white, 0.023)
cyl("Volume", (face_x(0.643) + 0.026, -0.077, 0.646), 0.015, 0.016, rub, X, 0.002, 32)
for i in range(6):
    y = -0.032 + 0.021 * i
    panel_box("Radio • preset", y, 0.626, 0.018, 0.011, dash, 0.016)
    lettering("Preset • index", str(i + 1), y, 0.627, 0.007, white, 0.026)
for k, lab in enumerate("PRND32"):
    xx = -0.252 + 0.024 * k
    text("Selector • marking", lab, (xx, -0.052, 0.654), 0.015, ivory, X, Y, 0.0004)
tube(
    "Selector • chrome gate",
    [
        (a, b, 0.654)
        for a, b in [
            (-0.26, -0.023),
            (-0.23, -0.023),
            (-0.23, -0.006),
            (-0.21, -0.006),
            (-0.21, 0.011),
            (-0.178, 0.011),
            (-0.178, 0),
            (-0.147, 0),
            (-0.147, 0.022),
            (-0.12, 0.022),
        ]
    ],
    0.002,
    bright,
)
for y in [-0.093, 0.093]:
    for x in [-0.255, -0.19, -0.125]:
        box("Window • key", (x, y, 0.645), (0.051, 0.029, 0.016), seal, 0.004)
        box("Window • control", (x, y, 0.652), (0.041, 0.023, 0.012), rub, 0.002)
        box("Window • marking", (x, y, 0.659), (0.012, 0.006, 0.001), ivory, 0.0004)
for y, r, step in [(-0.502, 0.046, 1), (-0.382, 0.057, 20), (-0.262, 0.046, 1)]:
    speed = y == -0.382
    for i, a in enumerate(steps(pi + 0.62, -0.62, 13 if speed else 8)):
        if speed or y > -0.3:
            text(
                "Gauge • numeral",
                str(step * i),
                (-0.504, y + r * 0.698 * cos(a), 0.879 + r * 0.698 * sin(a)),
                0.009,
                white,
                Y,
                Z,
                0.00025,
            )
    cyl("Gauge • pin", (-0.502, y, 0.879), 0.0057, 0.003, seal, X, 0.0006, 28)
    if speed:
        text("Speedometer • units", "km/h", (-0.501, y, 0.857), 0.0085, white, Y, Z, 0.00022)
        text("Odometer", "1 2 4  0 0 0", (-0.501, y, 0.897), 0.0073, ivory, Y, Z, 0.00025)
for y in [-0.57, -0.532, -0.494, -0.456, -0.308, -0.27, -0.232, -0.194]:
    box("Dash • telltale", (-0.508, y, 0.83), (0.006, 0.027, 0.009), edge_red, 0.0015)
tube(
    "Indicators • stalk",
    [(-0.413, -0.388, 0.824), (-0.427, -0.539, 0.853), (-0.415, -0.601, 0.875)],
    0.009,
    dash,
)
cyl("Stalk • selector", (-0.415, -0.603, 0.875), 0.015, 0.063, charcoal, Y, 0.0022)


box("Rear-view mirror", (-0.449, 0, 1.264), (0.054, 0.259, 0.083), seal, 0.02)
tube("Mirror • mount", [(-0.459, 0, 1.277), (-0.438, 0, 1.343), (-0.332, 0, 1.39)], 0.013, seal)

group("07   Studio   |   lighting & cameras")
floor = shader(
    "Stage • smoked graphite",
    (0.032, 0.043, 0.061),
    0.23,
    0.285,
    0.066,
    (155, 0.000056, 0.052, (1, 1, 1)),
)
# Continuous curved cyclorama with a graded pool behind the car. Kept out of secondary rays.
n = floor.node_tree.nodes
l = floor.node_tree.links.new
p = next(q for q in n if q.type == "BSDF_PRINCIPLED")
p.inputs["Coat Roughness"].default_value = 0.28
out_node = next(q for q in n if q.type == "OUTPUT_MATERIAL")
out_node.location = (895, 0)
g = n.new("ShaderNodeNewGeometry")
g.location = (-1080, -442)


def vec(op, a, b, x, y):
    v = n.new("ShaderNodeVectorMath")
    v.location = (x, y)
    v.operation = op
    l(a, v.inputs[0])
    if b is not None:
        v.inputs[1].default_value = b
    return v.outputs["Value"] if op == "LENGTH" else v.outputs[0]


rad = vec("LENGTH", g.outputs["Position"], None, -790, -435)
offset = vec("SUBTRACT", g.outputs["Position"], (5.5, 9.35, -0.48), -827, -653)
shape = vec("MULTIPLY", offset, (0.100, 0.109, 0.341), -596, -653)
dist = vec("LENGTH", shape, None, -391, -673)
r = n.new("ShaderNodeValToRGB")
r.location = (-129, -632)
r.color_ramp.interpolation = "B_SPLINE"
r.color_ramp.elements[0].color = (0.478, 0.598, 0.761, 1)
r.color_ramp.elements[1].color = (0.012, 0.021, 0.041, 1)
r.color_ramp.elements.new(0.52).color = (0.141, 0.20, 0.277, 1)
l(dist, r.inputs[0])
e = n.new("ShaderNodeEmission")
e.location = (198, -547)
l(r.outputs[0], e.inputs[0])
blend = n.new("ShaderNodeMapRange")
blend.location = (-496, -398)
blend.interpolation_type = "SMOOTHERSTEP"
blend.inputs["From Min"].default_value = 2.35
blend.inputs["From Max"].default_value = 7.86
l(rad, blend.inputs[0])
lightpath = n.new("ShaderNodeLightPath")
lightpath.location = (-206, -382)
mask = n.new("ShaderNodeMath")
mask.operation = "MULTIPLY"
mask.location = (31, -258)
l(lightpath.outputs["Is Camera Ray"], mask.inputs[0])
l(blend.outputs[0], mask.inputs[1])
mix = n.new("ShaderNodeMixShader")
mix.location = (526, 4)
l(mask.outputs[0], mix.inputs[0])
l(p.outputs[0], mix.inputs[1])
l(e.outputs[0], mix.inputs[2])
l(mix.outputs[0], out_node.inputs[0])
floor.cycles.emission_sampling = "NONE"
arc = [(9.35 + 2.7 * sin(a), -0.001 + 2.7 * (1 - cos(a))) for a in steps(0, pi / 2, 48)] + [(12.05, 10)]
cyc = lathe(
    "Studio • seamless cove", (0, 0, 0), [(0, -0.001), (4, -0.001), (8, -0.001)] + arc, floor, Z, 256
)
cyc.visible_shadow = False
world = bpy.data.worlds.new("Atelier • cool skylight")
sc.world = world
world.use_nodes = True
n = world.node_tree.nodes
bg = next(q for q in n if q.type == "BACKGROUND")
bg.inputs[0].default_value = (0.508, 0.586, 0.72, 1)
bg.inputs[1].default_value = 0.229


def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def light(name, c, t, energy, w, h, color, roll=0.0, spec=True):
    d = bpy.data.lights.new(name, "AREA")
    d.shape = "RECTANGLE"
    d.size = w
    d.size_y = h
    d.energy = energy
    d.color = color
    o = obj(name, d)
    o.location = c
    aim(o, t)
    o.rotation_euler.rotate_axis("Z", radians(roll))
    o.visible_glossy = spec
    if not spec:
        d.specular_factor = 0
    return o


# Large photographic silks and long edge reflections.
light(
    "Key • overhead silk",
    (-2.54, -2.69, 5.76),
    (-0.66, 0, 0.48),
    585,
    5.8,
    2.4,
    (1, 0.917, 0.791),
    -37,
    False,
)
light(
    "Roof • white strip",
    (0.61, 1.28, 4.7),
    (-0.26, 0.3, 0.62),
    305,
    5.78,
    1.0,
    (0.865, 0.918, 1),
    -33,
    False,
)
light("Sill • side fill", (0.48, -4.65, 1.75), (0, 0, 0.71), 172, 5.2, 1.76, (0.787, 0.87, 1), 0, False)
light(
    "Rim • rear kicker",
    (3.95, 0.96, 2.54),
    (1.06, 0, 0.68),
    480,
    2.25,
    1.15,
    (0.687, 0.837, 1),
    0.0,
    False,
)
light(
    "Edge • far strip",
    (-0.74, 3.26, 2.93),
    (-0.45, 0, 0.63),
    312,
    5.02,
    0.45,
    (0.746, 0.85, 1),
    0.0,
    False,
)
light(
    "Front • vertical silk",
    (-5.1, 1.8, 1.56),
    (-1.98, 0, 0.69),
    112,
    1.72,
    2.68,
    (1, 0.94, 0.85),
    0,
    True,
)
light(
    "Wheels • rake",
    (-2.45, -3.84, 0.94),
    (-0.55, 0, 0.44),
    55,
    1.04,
    1.75,
    (0.995, 0.923, 0.813),
    0,
    True,
)


# Reflection cards with a graduated falloff, only visible in polished surfaces.
def card(name, c, t, w, h, colr, e, roll=0, cut=0.1):
    m = shader(name, colr)
    m.cycles.emission_sampling = "NONE"
    n = m.node_tree.nodes
    l = m.node_tree.links.new
    tc = n.new("ShaderNodeTexCoord")
    tc.location = (-960, 0)
    sep = n.new("ShaderNodeSeparateXYZ")
    sep.location = (-765, 0)
    l(tc.outputs["Generated"], sep.inputs[0])
    v = n.new("ShaderNodeValToRGB")
    v.location = (-522, 0)
    v.color_ramp.interpolation = "EASE"
    v.color_ramp.elements[0].color = (0, 0, 0, 1)
    v.color_ramp.elements[1].color = (0, 0, 0, 1)
    v.color_ramp.elements.new(cut).color = (*colr, 1)
    v.color_ramp.elements.new(0.86 if cut < 0.48 else 0.94).color = (*[u * 0.68 for u in colr], 1)
    l(sep.outputs[1], v.inputs[0])
    em = n.new("ShaderNodeEmission")
    em.location = (-170, 0)
    em.inputs[1].default_value = e
    l(v.outputs[0], em.inputs[0])
    l(em.outputs[0], next(q for q in n if q.type == "OUTPUT_MATERIAL").inputs[0])
    o = mesh(
        name,
        [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)],
        [(0, 1, 2, 3)],
        m,
    )
    o.location = c
    aim(o, t)
    o.rotation_euler.rotate_axis("Z", radians(roll))
    o.visible_camera = False
    o.visible_diffuse = False
    o.visible_transmission = False
    o.visible_shadow = False


card("Bank • flank", (3.4, -4.47, 1.47), (1, 0, 0.74), 8.5, 1.5, (0.725, 0.846, 1), 2.58, -4, 0.72)
card("Bank • chrome edge", (-4.96, 3.94, 0.99), (-2, 0, 0.74), 2.6, 1.8, (0.9, 0.96, 1), 2.94, 90, 0.53)
card(
    "Bank • bonnet", (0.988, 4.82, 1.67), (-1.55, 0, 0.81), 4.21, 1.25, (0.758, 0.848, 1), 1.01, -9, 0.74
)
card("Bank • overhead", (0, 1.1, 5.1), (-1, 0, 0.79), 4.62, 1.07, (1, 0.937, 0.863), 2.29, -27, 0.38)
light("Waist highlight", (1.69, -3.74, 2.19), (0.22, 0, 0.86), 74, 5.78, 0.36, (0.849, 0.94, 1), -4)
light("Edge strip", (-1.38, 3.68, 3.35), (-0.58, 0, 0.63), 47, 3.87, 0.52, (0.825, 0.9, 1), -4)
light("Crown strip", (3.03, 2.19, 3.19), (1, 0, 0.4), 58, 3.72, 0.57, (0.78, 0.925, 1), -18)
card("Bank • rim", (2.85, 2.08, 3.63), (0.48, 0, 1.24), 3.96, 0.65, (0.75, 0.879, 1), 1.58, -44, 0.42)
card("Bank • nose", (-4.82, 0.89, 2.83), (-1.7, 0, 0.5), 2.83, 1.64, (0.86, 0.934, 1), 1.34, 0, 0.69)
light(
    "Cabin • bounce",
    (0.038, -0.072, 1.303),
    (-0.45, -0.121, 0.83),
    3.1,
    0.41,
    0.23,
    (1, 0.915, 0.837),
    0,
    False,
)
cams = []


def camera(name, c, target, lens):
    d = bpy.data.cameras.new(name)
    d.lens = lens
    d.clip_start = 0.022
    d.clip_end = 200
    o = obj(name, d)
    o.location = c
    aim(o, target)
    cams.append(o)


camera("01   300 E   /   Studio", (-6.99, -7.61, 2.29), (-0.26, 0, 0.688), 70)
camera("02   Rear three-quarter", (6.61, -7.51, 2.14), (0.158, 0, 0.675), 66)
camera("03   Profile", (-0.03, -10.75, 1.19), (0, 0, 0.716), 68)
camera("04   Grille", (-5.64, -0.01, 1.13), (-1.54, 0, 0.737), 54)
camera("05   Lighting detail", (-3.44, -1.91, 1.1), (-2.25, -0.25, 0.672), 62)
camera("06   Wheel", (-2.13, -2.04, 0.505), (-1.505, -0.78, 0.339), 51)
camera("07   Interior", (0.065, 0.011, 1.145), (-0.516, -0.077, 0.823), 17)


sc.camera = cams[0]
for o in col.objects:
    o.hide_set(o.type != "CAMERA")
for o in cams:
    o.hide_set(True)
for a in bpy.context.screen.areas:
    if a.type == "VIEW_3D":
        v = a.spaces.active
        v.overlay.show_overlays = False
        v.shading.color_type = "MATERIAL"
        v.shading.light = "STUDIO"
        v.shading.studio_light = "paint.sl"
        v.shading.show_cavity = True
        v.shading.cavity_type = "WORLD"
        v.shading.curvature_ridge_factor = 1.3
        v.region_3d.view_distance = 4.8
        v.region_3d.view_location = (-0.22, 0, 0.66)
        v.region_3d.view_rotation = sc.camera.rotation_euler.to_quaternion()
for c in cams:
    c.data.passepartout_alpha = 1
sc.render.filepath = "//W124_300E_II_4K.png"
bpy.context.preferences.filepaths.save_version = 0
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == "FILE_BROWSER" and space.params:
                # Clear file browser path padding before saving the portable scene.
                space.params.directory = b"/" * 512
                space.params.directory = b"//"
target = out / "W124_300E_II.blend"
if target.exists():
    for i in range(1, 10000):
        target = out / f"W124_300E_II_{i:03d}.blend"
        if not target.exists():
            break
if target.exists():
    raise FileExistsError(target)
# Sidewalls are loaded at the contact patch. Share the deformation on all four wheels.
for title in ["195 / 65 R15 • casing", "Tread • undertread", "Tread • chevron blocks"]:
    tyre_mesh = bpy.data.objects[title].data
    for v in tyre_mesh.vertices:
        z = v.co.z
        if z < -0.283:
            strength = fade((-z - 0.283) / 0.031)
            v.co.y *= 1 + 0.021 * strength
            v.co.z = min(-0.283, max(z + 0.004 * strength, -0.312))
    tyre_mesh.update()
# Keep the car separate from the lighting rig. Existing camera shots are selectable by name.
car = bpy.data.collections.new("W124 • 300 E")
sc.collection.children.link(car)
for component in list(sc.collection.children):
    if component != car and not component.name.startswith("07"):
        car.children.link(component)
        sc.collection.children.unlink(component)
sc["Finish"] = "Nautical blue metallic • satin blue grey • mushroom leather"
sc["Wheelbase (m)"] = 2.8
sc["Edition"] = "Second pass • studio"
sc.render.filepath = "//" + target.stem + "_4K.png"
bpy.ops.wm.save_as_mainfile(filepath=str(target))
