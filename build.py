"""W124 300 E | build with Blender 4.5 LTS in an empty scene."""

import bpy, math, os, sys
from math import sin, cos, pi, sqrt, atan2, radians
from mathutils import Vector, Matrix
from pathlib import Path

out = Path(__file__).resolve().parent
if not bpy.app.background:
    raise RuntimeError("Run the builder in background mode to preserve open work.")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "W124   •   300 E"
sc.unit_settings.system = "METRIC"
sc.render.engine = "CYCLES"
sc.cycles.samples = 32
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.cycles.transparent_max_bounces = 10
sc.render.resolution_x = 1920
sc.render.resolution_y = 1200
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
    p = n.get("Principled BSDF")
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
    p = n["Principled BSDF"]
    p.location = (-350, 0)
    t = n.new("ShaderNodeBsdfTransparent")
    t.location = (-330, 220)
    t.inputs[0].default_value = (0.78, 0.89, 0.92, 1)
    a = n.new("ShaderNodeMixShader")
    a.location = (50, 100)
    a.inputs[0].default_value = vis
    l(p.outputs[0], a.inputs[1])
    l(t.outputs[0], a.inputs[2])
    l(a.outputs[0], n["Material Output"].inputs["Surface"])
    n["Material Output"].location = (290, 100)
    m.diffuse_color = (*c, 0.52)
    return m


paint = shader(
    "929 • Nautical blue | mica + clearcoat",
    (0.018, 0.054, 0.111),
    0.7,
    0.235,
    0.49,
    (1150, 0.000019, 0.25, (1, 1, 1)),
)
sacco = shader(
    "Contrast • satin blue grey", (0.093, 0.135, 0.183), 0.5, 0.29, 0.32, (410, 0.00004, 0.09, (1, 1, 1))
)
chrome = shader("Polished chrome", (0.66, 0.72, 0.79), 0.97, 0.149, 0.25)
alloy = shader(
    "Alloy • fine silver cast", (0.44, 0.48, 0.51), 0.72, 0.279, 0.22, (530, 0.00004, 0.10, (1, 1, 1))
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
tread = shader("Raised rubber", (0.027, 0.03, 0.033), 0, 0.51, 0, (490, 0.00022, 0.17, (1, 1, 1)))
darkmetal = shader("Grille • graphite", (0.047, 0.057, 0.064), 0.68, 0.32)
glass = glaze("Solar glass • blue green", (0.032, 0.051, 0.057), 0.72)
lens = glaze("Headlight • pressed glass", (0.49, 0.56, 0.57), 0.66, 0.143)
reflect = shader("Parabolic silver", (0.58, 0.63, 0.64), 0.89, 0.171)
amber = shader(
    "Turn signal • amber prism", (0.86, 0.142, 0.003), 0.33, 0.217, 0.64, (152, 0.00084, 0.46, (1, 1, 1))
)
red = shader(
    "Stop lens • garnet", (0.39, 0.005, 0.009), 0.34, 0.215, 0.7, (155, 0.00056, 0.39, (1, 1, 1))
)
clear = shader("Reverse • frosted acrylic", (0.57, 0.6, 0.57), 0.31, 0.29, 0.58)
white = shader("Plate • retroreflective ivory", (0.79, 0.805, 0.78), 0.21, 0.32)
blue = shader("Enamel • cobalt", (0.008, 0.042, 0.307), 0.33, 0.26)
gold = shader("Enamel • golden", (0.91, 0.55, 0.02), 0.24, 0.3)
tan = shader(
    "Mushroom • grained leather", (0.465, 0.333, 0.21), 0.02, 0.48, 0.1, (510, 0.00048, 0.17, (1, 1, 1))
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
    return bevel(o, min(r, min(d) * 0.48))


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


group("01   Bodywork   |   steel panels")


def width(x):
    return interp(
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
    return interp(
        x,
        [
            (-2.267, 0.747),
            (-2.18, 0.767),
            (-1.76, 0.812),
            (-1.24, 0.849),
            (-0.92, 0.866),
            (0.35, 0.892),
            (1.59, 0.935),
            (2.18, 0.941),
            (2.30, 0.927),
        ],
    )


def arch(x):
    t = min(abs(x - a) for a in axles)
    if t < 0.342:
        return 0.323 + 0.355 * max(0, 1 - (t / 0.354) ** 2.14) ** 0.5
    return interp(
        t,
        [
            (0, 0.678),
            (0.09, 0.671),
            (0.16, 0.65),
            (0.219, 0.618),
            (0.269, 0.568),
            (0.313, 0.504),
            (0.342, 0.418),
            (0.352, 0.346),
            (0.367, 0.218),
            (0.375, 0.183),
            (0.39, 0.182),
        ],
    )


def side(x, z):
    return (
        width(x)
        + interp(
            z,
            [
                (0.17, -0.068),
                (0.31, -0.027),
                (0.473, -0.005),
                (0.54, 0),
                (0.63, -0.002),
                (0.76, -0.014),
                (0.96, -0.046),
            ],
        )
        - max(0, z - belt(x) + 0.041) * 0.42
    )


def deck(x, t):
    z = belt(x)
    return (
        x,
        t * side(x, z),
        z + (0.052 + 0.012 * cos(x * 2)) * (1 - t * t) + 0.016 * (1 - abs(t) ** 12),
    )


xs = sorted(
    set(
        steps(-2.267, 2.30, 300)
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

    return [outer(k) for k in steps(h, z - 0.05, 25) + [z - 0.041, z - 0.028, z - 0.014, z - 0.005, z]]


for s in (-1, 1):
    grid("Shoulder • formed wheel returns", [cross(x, s) for x in xs], paint, s < 0)
    for a in axles:
        P = steps(a - 0.375, a + 0.375, 118)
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
            "Rolled wing edge", [(x, s * (side(x, arch(x)) + 0.002), arch(x)) for x in P], 0.0085, paint
        )
        tube(
            "Inner arch seal",
            [(x, s * (side(x, arch(x)) - 0.006), arch(x) - 0.008) for x in P],
            0.006,
            seal,
        )

    def stripe(name, points, r, m, dy=0.002, loop=False):
        return tube(name, [(x, s * (side(x, z) + dy), z) for x, z in path(points, 9, loop)], r, m, loop)

    stripe("Swage • upper crease", [(x, belt(x) - 0.062) for x in steps(-2.19, 2.24, 20)], 0.0028, paint)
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
        stripe("Shut line • doors", pts, 0.0041, black)
        stripe(
            "Shut line • moulding",
            [pts[-1], (pts[-1][0] - 0.035, 0.349), (min(0.916, pts[-1][0] - 0.051), 0.209)],
            0.0035,
            seal,
            0.021,
        )
    for x in [-0.036, 0.914]:
        z = 0.749 + 0.027 * x
        y = side(x, z)
        box("Handle • pocket", (x, s * (y + 0.003), z), (0.225, 0.021, 0.059), seal, 0.01)
        box("Handle • grip", (x - 0.009, s * (y + 0.027), z + 0.001), (0.171, 0.044, 0.036), rub, 0.014)
        box(
            "Handle • chrome reveal",
            (x - 0.009, s * (y + 0.048), z + 0.012),
            (0.169, 0.006, 0.007),
            chrome,
            0.002,
        )
        box("Handle • lock housing", (x + 0.094, s * (y + 0.019), z), (0.04, 0.036, 0.051), rub, 0.009)
        cyl("Cylinder", (x + 0.094, s * (y + 0.037), z), 0.011, 0.004, chrome, Y, 0.001, 28)
        box("Lock • slot", (x + 0.094, s * (y + 0.04), z), (0.002, 0.002, 0.012), black, 0.0005)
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
            0.0037,
            black,
        )
    tube(
        "Hood • pressed ridge",
        [deck(x, s * (0.448 + 0.025 * (x + 2))) for x in steps(-2.25, -1, 35)],
        0.0038,
        paint,
    )
for lo, hi, t0, t1 in [
    (-2.267, -1.02, -1, 1),
    (-1.02, 1.65, -1, -0.915),
    (-1.02, 1.65, 0.915, 1),
    (1.65, 2.30, -1, 1),
]:
    grid(
        "Bonnet • scuttle • rear deck",
        [[deck(x, t) for t in steps(t0, t1, 60)] for x in [lo] + [v for v in xs if lo < v < hi] + [hi]],
        paint,
        True,
    )
for x in [-2.267, 2.30]:
    grid(
        "End panel",
        [
            [
                (x - math.copysign(0.077 * max(0, min(1, (0.48 - z) / 0.21)), x), t * side(x, z), z)
                for t in steps(-1, 1, 40)
            ]
            for z in steps(0.194, belt(x), 16)
        ]
        + [[deck(x, t) for t in steps(-1, 1, 40)]],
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
        tube("Anodised • window reveal", [trans(p, 0.01) for p in pts], 0.0037, chrome, True)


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
        0.009,
        chrome,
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
    for w, m, d in [(0.014, seal, 0), (0.0058, chrome, 0.013)]:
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
        tube("Pillar • outer pressing", [pane(s, k, t) for k in steps(0, 1, 30)], 0.027, paint)
        tube("Glass side seal", [pane(s, k, t * 0.956) for k in steps(0, 1, 24)], 0.011, seal)
if True:
    for k in steps(0.1, 0.9, 15):
        tube("Heated rear screen", [pane(1, k, t) for t in steps(-0.92, 0.92, 24)], 0.00086, stitch)


def wiper(k, t):
    x, y, z = pane(-1, k, t)
    return (x - 0.013, y, z + 0.011)


tube("Monowiper • blade", [wiper(0.067 + 0.079 * t, t) for t in steps(0.027, 0.907, 32)], 0.009, seal)
tube("Monowiper • arm", [wiper(0.012, 0), wiper(0.041, 0.29), wiper(0.106, 0.49)], 0.011, rub)
ball("Monowiper • hub", wiper(0.038, 0), (0.067, 0.027), rub)
for s in [-1, 1]:
    window(
        "Mirror • sail", [(-0.91, 0.886), (-0.716, 1.025), (-0.716, 0.876)], seal, s, 0.018, 0.012, False
    )
    box(
        "Mirror pedestal",
        (-0.795, s * 0.826, 0.953),
        (0.115, 0.146, 0.063),
        rub,
        0.025,
        (0, 0.1, s * 0.23),
    )
    w = 0.209 if s < 0 else 0.171
    y = s * (0.835 + w * 0.5)
    box("Mirror • housing", (-0.786, y, 0.98), (0.111, w, 0.125), paint, 0.042, (0, 0.024, -s * 0.21))
    box(
        "Mirror • bezel", (-0.745, y, 0.98), (0.037, w - 0.008, 0.108), rub, 0.017, (0, 0.024, -s * 0.21)
    )
    box(
        "Mirror • silvered",
        (-0.725, y, 0.98),
        (0.012, w - 0.032, 0.088),
        chrome,
        0.006,
        (0, 0.024, -s * 0.21),
    )
# 15-hole cast alloys with recessed lug seats
group("03   Wheels   |   6½ J × 15")


def wheel():
    c = (0, 0, 0)

    def spin(n, p, m, res=100):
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
    for label, off, size in [("TOURING", 0, 0.022), ("195/65 R15  91V", pi, 0.014)]:
        for i, ch in enumerate(label):
            a = off + (i - (len(label) - 1) / 2) * size * 3.78
            text(
                "Sidewall • deboss",
                ch,
                (0.259 * sin(a), -0.0994, 0.259 * cos(a)),
                size,
                tread,
                (cos(a), 0, -sin(a)),
                (sin(a), 0, cos(a)),
                0.00042,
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
            (0.20944, 0.022, 0.153, 0.001, -0.089),
            (0.157, 0.018, 0.153, 0.49, -0.091),
            (0.119, 0.016, 0.153, 0.51, -0.089),
            (0.106, 0.014, 0.153, 0.54, -0.084),
            (0.100, 0.013, 0.153, 0.54, -0.069),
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
        mesh("Vent • inner shadow", rows[-1], [tuple(range(32))], black, False)
    for i in range(5):
        a = tau * i / 5 + 0.32
        cyl("Bolt • counterbore", pos(a, 0.056, -0.085), 0.013, 0.004, darkmetal, Y, 0.0015)
        cyl("Bolt • hexagon", pos(a, 0.056, -0.088), 0.008, 0.008, alloy, Y, 0.001, 6)
    ring("Hub • reveal", (0, -0.083, 0), 0.036, 0.0022, seal)
    cyl("Hub • cap", (0, -0.086, 0), 0.035, 0.009, alloy, Y, 0.002)
    cyl("Hub • blue enamel", (0, -0.091, 0), 0.029, 0.004, blue, Y, 0.001)
    star((0, -0.094, 0), 0.025, 0.0019, chrome, X, Z)
    cyl("Valve", (0.182, -0.097, 0), 0.004, 0.019, seal, Y)


wheel()
parts = list(col.objects)
for s in [-1, 1]:
    for a in axles:
        root = obj(("Front" if a < 0 else "Rear") + (" • left" if s < 0 else " • right"), None)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 0.077
        root.location = (a, s * 0.744, 0.315)
        root.rotation_euler.z = pi if s > 0 else 0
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
        P += [(1.921 if s < 0 else 1.698, 0.868, z)]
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
        (0.46, 0.003, 0.006, chrome),
        (0.469, -0.01, 0.004, seal),
        (0.322, -0.001, 0.005, seal),
        (0.181, -0.023, 0.006, rub),
    ]:
        tube("Bumper • edging", wrap(z, d), r, m)
    if s < 0:
        for u in [-1, 1]:
            for z in [0.235, 0.272]:

                def vent(v, h):
                    dx = interp(v, [(0, 0), (0.37, 0.006), (0.675, 0.024), (0.76, 0.041)])
                    return (-2.336 + dx - (z - 0.235) * 0.065, u * v, z + h)

                for v1, v2 in [(0.023, 0.233), (0.247, 0.454), (0.468, 0.66)]:
                    q = outline([(v1, -0.012), (v2, -0.012), (v2, 0.012), (v1, 0.012)], 0.009)
                    points = [vent(v, h) for v, h in path(q, 4, True)]
                    grid(
                        "Intake • slots",
                        [[vent(v, h) for v in steps(v1, v2, 14)] for h in [-0.012, 0.012]],
                        black,
                    )
                    tube("Intake • inset lip", points, 0.0033, rub, True)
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
    o = text("Plate • type", "S   W  124", (x + s * 0.021, s * 0.017, z - 0.003), 0.103, black, u, Z)
    o.scale.x = 0.945
    for k, h in enumerate([0.019, -0.018]):
        cyl("Plate • seal", (x + s * 0.023, -s * 0.093, z + h), 0.014, 0.002, [gold, alloy][k], X)
        ring("Plate • seal", (x + s * 0.024, -s * 0.093, z + h), 0.012, 0.001, darkmetal, X, 28)


plate(-1, -2.376, 0.383)
plate(1, 2.324, 0.662)
group("05   Lighting   |   grille & insignia")


def nose(y, z):
    return -2.328 + 0.145 * (z - 0.48) + 0.082 * y * y


def boundary(n, pts, r, m, off=0):
    tube(n, [(nose(y, z) + off, y, z) for y, z in path(outline(pts, 0.038, 8), 7, True)], r, m, True)


G = [(-0.33, 0.502), (0.33, 0.502), (0.361, 0.807), (-0.361, 0.807)]
box("Radiator • core", (-2.255, 0, 0.654), (0.052, 0.706, 0.321), black, 0.029, (0, 0.139, 0))
for y in steps(-0.331, 0.331, 39):
    tube(
        "Grille • vertical vane", [(nose(y, z) + 0.018, y, z) for z in [0.516, 0.799]], 0.003, darkmetal
    )
for i, z in enumerate(steps(0.526, 0.789, 20)):
    w = 0.312 + 0.034 * i / 19
    tube(
        "Grille • graphite slat",
        [(nose(y, z) + 0.012, y, z) for y in steps(-w, w, 24)],
        0.0045,
        darkmetal,
    )
for z in [0.559, 0.621, 0.683, 0.745]:
    w = 0.32 + 0.1 * (z - 0.52)
    tube("Grille • horizontal chrome", [(nose(y, z), y, z) for y in steps(-w, w, 20)], 0.005, chrome)
boundary("Grille • body return", G, 0.025, chrome, 0.014)
boundary("Grille • polished frame", G, 0.016, chrome, -0.001)
boundary(
    "Grille • inner edge", [(y * 0.946, 0.653 + (z - 0.653) * 0.912) for y, z in G], 0.004, chrome, -0.01
)
tube("Grille • spine", [(nose(0, z) - 0.005, 0, z) for z in [0.504, 0.807]], 0.0075, chrome)
cyl("Mascot • plinth", (-2.257, 0, 0.835), 0.028, 0.017, chrome, Z, 0.003)
cyl("Mascot • enamel", (-2.257, 0, 0.844), 0.021, 0.003, blue)
tube("Mascot • stem", [(-2.257, 0, 0.843), (-2.253, 0, 0.869)], 0.0047, chrome)
star((-2.25, 0, 0.907), 0.043, 0.00325, chrome, (0, -1, 0), (0.112, 0, 0.994))
for s in [-1, 1]:

    def lamp(y, z, d=0):
        k = max(0, y - 0.70)
        f = min(1, k / 0.119)
        return (
            -2.335 + 0.119 * (z - 0.55) + 0.067 * y * y + 0.12 * k + 5.96 * k * k + d * (1 - f),
            s * (y + 0.017 * f - d * f),
            z - 0.012 * f,
        )

    def face(n, a, b, z0, z1, d, m):
        return grid(n, [[lamp(y, z, d) for y in steps(a, b, 28)] for z in steps(z0, z1, 7)], m, s > 0)

    face("Headlamp • gasket", 0.352, 0.768, 0.525, 0.766, 0.004, seal)
    face("Headlamp • reflector box", 0.365, 0.694, 0.548, 0.749, 0.015, reflect)
    for y, r in [(0.446, 0.071), (0.608, 0.081)]:
        grid(
            "Optic • reflector",
            [
                [
                    lamp(y + rr * cos(t), 0.647 + rr * sin(t), 0.014 - 0.013 * (rr / r) ** 2)
                    for t in steps(0, tau, 48)[:-1]
                ]
                for rr in steps(0.001, r, 11)
            ],
            reflect,
            False,
            True,
        )
        tube(
            "Optic • collar",
            [lamp(y + r * cos(t), 0.647 + r * sin(t), 0.001) for t in steps(0, tau, 48)[:-1]],
            0.0032,
            chrome,
            True,
        )
        ball("H4 • shield", lamp(y, 0.647, 0.001), (0.018, 0.016), alloy)
    face("Bosch • lens", 0.365, 0.693, 0.549, 0.747, -0.007, lens)
    for j, y in enumerate(steps(0.37, 0.69, 44)):
        tube(
            "Lens • prism",
            [lamp(y, z, -0.0075) for z in [0.553, 0.744]],
            0.0019 if j % 4 else 0.0029,
            lens,
            res=1,
        )
    for z in [0.575, 0.588, 0.702, 0.718]:
        tube("Lens • refractor", [lamp(y, z, -0.008) for y in steps(0.368, 0.69, 20)], 0.0016, lens)
    for z in [0.544, 0.75]:
        tube("Headlamp • seal", [lamp(y, z, -0.008) for y in steps(0.36, 0.704, 24)], 0.006, seal)
    face("Corner indicator", 0.696, 0.819, 0.539, 0.742, -0.009, amber)
    for y in steps(0.698, 0.817, 20):
        tube("Corner • prism", [lamp(y, z, -0.011) for z in [0.542, 0.74]], 0.0028, amber, res=1)
    for z in [0.56, 0.606, 0.698, 0.727]:
        tube("Corner • Fresnel", [lamp(y, z, -0.01) for y in steps(0.697, 0.817, 18)], 0.0024, amber)
    for a, b in [(0.365, 0.693), (0.696, 0.819)]:
        for y in [a, b]:
            tube("Lens • edge", [lamp(y, z, -0.009) for z in [0.535, 0.748]], 0.0043, seal)
    face("Headlamp • valance", 0.348, 0.812, 0.477, 0.535, -0.006, paint)
    tube("Headlamp • brow", [lamp(y, 0.754, -0.002) for y in steps(0.373, 0.814, 25)], 0.012, paint)

    # ribbed corner rear lamps
    def rear(y, z, d):
        k = max(0, y - 0.71)
        f = min(1, k / 0.115)
        return (2.349 - 0.062 * y * y - 7.85 * k * k + d * (1 - f), s * (y + 0.013 * f + d * f), z)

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
            for z in steps(z0 + 0.011, z1 - 0.015, 5):
                tube(
                    "Tail • prismatic rib",
                    [rear(y, z, 0.003) for y in steps(lo, hi, 35)],
                    0.002,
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
text("Model lettering", "300 E", (2.307, -0.502, 0.842), 0.068, chrome, Y, Z, 0.003)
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
                tan,
                0.022,
                (0, angle, 0),
            )
            box(
                "Seat • squab",
                (x - 0.2, y + k * 0.05, z + 0.067),
                (0.383, 0.0493, 0.038),
                tan,
                0.016,
                (0, 0.081, 0),
            )
        box(
            "Head restraint",
            (x + u, y, z + (0.659 if not rear else 0.60)),
            (0.153, 0.324, 0.161),
            tan,
            0.062,
            (0, 0.14, 0),
        )
        tube(
            "Head restraint • welt",
            [
                (x + u + 0.062 * sin(a), y + 0.159 * cos(a), z + (0.659 if not rear else 0.60))
                for a in steps(0, tau, 48)[:-1]
            ],
            0.0028,
            stitch,
            True,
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
for z in [0.678, 0.78, 0.85]:
    box(
        "Centre stack • switchgear",
        (-0.422 - (z - 0.736) * 0.31, 0, z),
        (0.022, 0.245, 0.053),
        black,
        0.008,
        (0, -0.29, 0),
    )
    for y in steps(-0.096, 0.096, 6):
        box("Switch", (-0.409 - (z - 0.736) * 0.31, y, z), (0.012, 0.029, 0.031), rub, 0.005)
box("Rear-view mirror", (-0.449, 0, 1.264), (0.054, 0.259, 0.083), seal, 0.02)
tube("Mirror • mount", [(-0.459, 0, 1.277), (-0.438, 0, 1.343), (-0.332, 0, 1.39)], 0.013, seal)

group("07   Studio   |   softboxes")
floor = shader(
    "Porcelain grey • studio", (0.305, 0.329, 0.354), 0.04, 0.41, 0, (72, 0.00012, 0.047, (1, 1, 1))
)
box("Studio • floor", (0, 0, -0.054), (60, 60, 0.106), floor, 0.018)
arc = [(11.8 + 3 * sin(a), -0.001 + 3 * (1 - cos(a))) for a in steps(0, pi / 2, 26)] + [(14.8, 9)]
cyc = lathe("Studio • seamless cove", (0, 0, 0), arc, floor, Z, 160)
cyc.visible_shadow = False
cyc.visible_glossy = False
cyc.visible_diffuse = False
world = bpy.data.worlds.new("Studio • pearl")
sc.world = world
world.use_nodes = True
n = world.node_tree.nodes
l = world.node_tree.links.new
bg = n["Background"]
bg.inputs[0].default_value = (0.62, 0.71, 0.83, 1)
bg.inputs[1].default_value = 0.39


def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def light(name, c, t, energy, w, h, color):
    d = bpy.data.lights.new(name, "AREA")
    d.shape = "RECTANGLE"
    d.size = w
    d.size_y = h
    d.energy = energy
    d.color = color
    o = obj(name, d)
    o.location = c
    aim(o, t)


light("Key • silk", (-3.7, -3.8, 5.5), (0, 0, 0.6), 510, 5, 3, (1, 0.93, 0.84))
light("Ceiling • strip", (0, 1.35, 5.1), (0, 0, 0.7), 405, 5.7, 1.19, (0.86, 0.934, 1))
light("Rim • strip", (-0.45, 3.6, 3.42), (0.4, 0, 1), 385, 4.5, 0.61, (0.76, 0.893, 1))
light("Nose • reflector", (-5.1, 1, 2), (-2, 0, 0.7), 210, 2.5, 2.7, (0.97, 0.96, 1))
light("Side • ribbon", (1, -4, 2.66), (0.3, 0, 1), 230, 5, 0.64, (0.845, 0.947, 1))
light("Rear • softbox", (5, -1, 2.2), (2, 0, 0.6), 210, 2, 3, (1, 0.94, 0.86))
cams = []


def camera(name, c, target, lens):
    d = bpy.data.cameras.new(name)
    d.lens = lens
    d.clip_start = 0.03
    d.clip_end = 300
    o = obj(name, d)
    o.location = c
    aim(o, target)
    cams.append(o)


camera("01   Front three-quarter", (-6.82, -6.95, 2.61), (-0.17, 0, 0.724), 61)
camera("02   Rear three-quarter", (6.87, -7.12, 2.44), (0.16, 0, 0.706), 61)
camera("03   Profile", (-0.04, -10.72, 1.35), (0, 0, 0.71), 66)
camera("04   Grille", (-5.64, -0.01, 1.13), (-1.54, 0, 0.737), 54)
camera("05   Detail", (-3.68, -2.99, 1.26), (-1.81, -0.47, 0.63), 70)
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
        v.region_3d.view_distance = 6.55
        v.region_3d.view_location = (0, 0, 0.69)
        v.region_3d.view_rotation = sc.camera.rotation_euler.to_quaternion()
for c in cams:
    c.data.passepartout_alpha = 1
sc.render.filepath = "//W124_Studio.png"
bpy.context.preferences.filepaths.save_version = 0
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == "FILE_BROWSER" and space.params:
                # Clear file browser path padding before saving the portable scene.
                space.params.directory = b"/" * 512
                space.params.directory = b"//"
target = out / "W124_300E.blend"
if target.exists():
    for i in range(1, 10000):
        target = out / f"W124_300E_{i:03d}.blend"
        if not target.exists():
            break
if target.exists():
    raise FileExistsError(target)
bpy.ops.wm.save_as_mainfile(filepath=str(target))
