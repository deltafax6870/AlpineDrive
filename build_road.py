"""Lakeside pass • a photographic road set for the 300 E.
Run in background with Blender 4.5 LTS. Place beside W124_300E_II.blend.
Textures come from the existing packed road project or a folder supplied after --.
Rebuilds are numbered to keep saved edits intact.
"""

import bpy, random, sys
from math import cos, sin, pi, tau, exp
from mathutils import Vector, Matrix, Euler
from pathlib import Path
import numpy as np

if not bpy.app.background:
    raise RuntimeError("Build in a fresh background Blender process.")
out = Path(__file__).resolve().parent
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
src = Path(args[0]) if args else out / "textures"
base = out / "W124_Alpine_Road.blend"
# Load an independent copy in the background. Keep the original file untouched.
bpy.ops.wm.open_mainfile(filepath=str(out / "W124_300E_II.blend"), load_ui=False, use_scripts=False)
sc = bpy.context.scene
sc.camera = None
sc.world = None
car = next(c for c in sc.collection.children if c.name.startswith("W124 •"))
studio = next(c for c in sc.collection.children if c.name.startswith("07"))
bpy.data.batch_remove(ids=list(studio.all_objects) + [studio])
bpy.data.orphans_purge(do_recursive=True)
sc.name = "300 E   •   Evening on the pass"
sc.unit_settings.system = "METRIC"
sc.render.engine = "CYCLES"
sc.render.resolution_x = 3840
sc.render.resolution_y = 2160
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.color_depth = "16"
sc.render.image_settings.compression = 23
sc.render.film_transparent = False
for p in dir(sc.render):
    if p.startswith("use_stamp"):
        setattr(sc.render, p, False)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.096
cy = sc.cycles
cy.samples = 28
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.064
cy.adaptive_min_samples = 4
cy.use_denoising = True
cy.denoising_quality = "HIGH"
cy.denoising_prefilter = "FAST"
cy.max_bounces = 4
cy.diffuse_bounces = 1
cy.glossy_bounces = 3
cy.transmission_bounces = 2
cy.transparent_max_bounces = 10
cy.sample_clamp_indirect = 4.5
cy.blur_glossy = 1
cy.caustics_reflective = False
cy.caustics_refractive = False
cy.use_auto_tile = True
cy.tile_size = 1088
cy.use_light_tree = True
bpy.context.preferences.filepaths.save_version = 0
R = random.Random(300124)
rand = R.uniform


def seq(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def smooth(x):
    t = max(0, min(1, x))
    return t * t * (3 - 2 * t)


def grp(title):
    global col
    col = bpy.data.collections.new(title)
    sc.collection.children.link(col)
    return col


def put(name, data):
    o = bpy.data.objects.new(name, data)
    col.objects.link(o)
    return o


def aim(o, d):
    o.rotation_euler = (Vector(d) - o.location).to_track_quat("-Z", "Y").to_euler()


def mat(name, color, rough=0.58, metal=0, glow=0, coat=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    b = bs(m)
    for k, v in [
        ("Base Color", (*color, 1)),
        ("Roughness", rough),
        ("Metallic", metal),
        ("Coat Weight", coat),
    ]:
        b.inputs[k].default_value = v
    if glow:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = glow
        m.cycles.emission_sampling = "NONE"
    return m


def bs(m):
    return next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED")


def node(m, typ, x, y):
    n = m.node_tree.nodes.new("ShaderNode" + typ)
    n.location = (x, y)
    return n


def connect(m, v, i):
    if isinstance(v, bpy.types.NodeSocket):
        m.node_tree.links.new(v, i)
    else:
        i.default_value = v


def ramp(m, a, stops, x=-420, y=180):
    q = node(m, "ValToRGB", x, y)
    for i, (pos, c) in enumerate(stops):
        e = q.color_ramp.elements[i] if i < 2 else q.color_ramp.elements.new(pos)
        e.position = pos
        if isinstance(c, (float, int)):
            c = (c, c, c)
        e.color = (*c, 1)
    connect(m, a, q.inputs[0])
    return q.outputs[0]


def mix(m, a, b, f, kind="MIX", x=-220, y=200):
    q = node(m, "MixRGB", x, y)
    q.blend_type = kind
    connect(m, f, q.inputs[0])
    connect(m, a, q.inputs[1])
    connect(m, b, q.inputs[2])
    return q.outputs[0]


def mul(m, a, b, x=-300, y=0, op="MULTIPLY"):
    q = node(m, "Math", x, y)
    q.operation = op
    connect(m, a, q.inputs[0])
    connect(m, b, q.inputs[1])
    return q.outputs[0]


def noise(m, v, scale, detail=3, x=-800, y=-80):
    q = node(m, "TexNoise", x, y)
    connect(m, v, q.inputs[0])
    q.inputs["Scale"].default_value = scale
    q.inputs["Detail"].default_value = detail
    return q.outputs[0]


def scaled(m, v, f, x=-1110, y=0):
    q = node(m, "VectorMath", x, y)
    q.operation = "MULTIPLY"
    connect(m, v, q.inputs[0])
    q.inputs[1].default_value = f
    return q.outputs[0]


def bump(m, val, h, strength=0.35, x=-195, y=-265):
    q = node(m, "Bump", x, y)
    q.inputs["Distance"].default_value = h
    q.inputs["Strength"].default_value = strength
    connect(m, val, q.inputs["Height"])
    connect(m, q.outputs[0], bs(m).inputs["Normal"])
    return q


def point(m):
    return node(m, "NewGeometry", -1500, 0).outputs["Position"]


def tex(m, name, v=None, linear=False, x=-900, y=300, box=False):
    q = node(m, "TexImage", x, y)
    q.image = img(name, linear)
    if v is not None:
        connect(m, v, q.inputs["Vector"])
    if box:
        q.projection = "BOX"
        q.projection_blend = 0.27
    return q.outputs[0]


def img(name, linear=False):
    if name in bpy.data.images:
        return bpy.data.images[name]
    path = src / name
    if path.is_file():
        im = bpy.data.images.load(str(path))
        if linear:
            im.colorspace_settings.name = "Non-Color"
        im.pack()
        im.filepath_raw = "//textures/" + name
        for packed in im.packed_files:
            packed.filepath = im.filepath
        return im
    raise FileNotFoundError(name)


if not (src / "asphalt_02_diff_2k.jpg").exists() and base.exists():
    with bpy.data.libraries.load(str(base), link=False, relative=True) as (library, loaded):
        loaded.images = [v for v in library.images if v.endswith((".hdr", ".jpg"))]


# Batch static meshes by use rather than creating an object for every blade and fastener.
class Geo:
    def __init__(self):
        self.v = []
        self.f = []
        self.mi = []
        self.ms = []
        self.sm = []
        self.uv = []

    def add(self, points, faces, m, smooth=False, uv=None):
        ofs = len(self.v)
        self.v.extend(points)
        if m not in self.ms:
            self.ms.append(m)
        mi = self.ms.index(m)
        self.f.extend(tuple(ofs + i for i in f) for f in faces)
        self.mi.extend([mi] * len(faces))
        self.sm.extend([smooth] * len(faces))
        if uv is not None:
            for f in faces:
                self.uv.extend(c for i in f for c in uv[i])

    def quad(self, pts, m, uv=None):
        self.add(pts, [(0, 1, 2, 3)], m, False, uv)

    def box(self, c, d, m, rot=None):
        v = [
            (x, y, z)
            for z in (-d[2] / 2, d[2] / 2)
            for y in (-d[1] / 2, d[1] / 2)
            for x in (-d[0] / 2, d[0] / 2)
        ]
        if rot is not None:
            mat = rot if isinstance(rot, Matrix) else Euler(rot).to_matrix()
            v = [mat @ Vector(a) for a in v]
        self.add(
            [(c[0] + a, c[1] + b, c[2] + h) for a, b, h in v],
            [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)],
            m,
        )

    def pipe(self, A, B, r, m, n=8, r2=None, end=True):
        a = Vector(A)
        b = Vector(B)
        axis = (b - a).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        circ = [u * cos(t) + v * sin(t) for t in seq(0, tau, n)[:-1]]
        self.add(
            [a + q * r for q in circ] + [b + q * (r2 if r2 is not None else r) for q in circ],
            [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
            + ([tuple(reversed(range(n))), tuple(range(n, 2 * n))] if end else []),
            m,
            True,
        )

    def rows(self, rows, m, flip=False, loop=False, soft=True, uv=None):
        k = len(rows[0])
        f = []
        for j in range(len(rows) - 1):
            for i in range(k if loop else k - 1):
                a = j * k + i
                b = j * k + (i + 1) % k
                face = (a, b, b + k, a + k)
                f.append(face[::-1] if flip else face)
        self.add([v for row in rows for v in row], f, m, soft, uv)

    def build(self, name, bevel=0, prototype=False):
        d = bpy.data.meshes.new(name)
        d.from_pydata(self.v, [], self.f)
        d.update()
        for m in self.ms:
            d.materials.append(m)
        d.polygons.foreach_set("material_index", self.mi)
        d.polygons.foreach_set("use_smooth", self.sm)
        if self.uv:
            assert len(d.loops) * 2 == len(self.uv)
            d.uv_layers.new().data.foreach_set("uv", self.uv)
        if prototype:
            return d
        o = put(name, d)
        if bevel:
            b = o.modifiers.new("Edge radius", "BEVEL")
            b.width = bevel
            b.segments = 2
            b.limit_method = "ANGLE"
            b.harden_normals = True
        return o


def instance(data, loc, size=1, angle=0, name=None):
    o = put(name or data.name, data)
    o.location = loc
    o.rotation_euler.z = angle
    o.scale = size if isinstance(size, tuple) else (size,) * 3
    return o


col = car
root = put("MOVE   /   W124", None)
root.empty_display_size = 0.29
for o in list(car.all_objects):
    if o != root and o.parent is None:
        o.parent = root
root.location.z = 0.001
# The dipped beams are on at sundown. The original optics remain behind the ribbed lenses.
for m in list(bpy.data.materials):
    if m.name.startswith("Parabolic silver"):
        bs(m).inputs["Emission Color"].default_value = (1, 0.655, 0.318, 1)
        bs(m).inputs["Emission Strength"].default_value = 2.8
        m.cycles.emission_sampling = "NONE"
    if m.name.startswith("Headlight •"):
        bs(m).inputs["Emission Color"].default_value = (1, 0.698, 0.37, 1)
        bs(m).inputs["Emission Strength"].default_value = 1.7
        m.cycles.emission_sampling = "NONE"
for o in list(car.all_objects):
    if o.name.startswith("Halogen • glare"):
        o.data.materials[0] = mat("Tungsten • dipped beam", (1, 0.68, 0.32), 0.3, 0, 14)
print("Car loaded", len(car.all_objects), flush=True)
# Dusk lighting. Keep sky and the sun disk separate for low-noise contact shadows.
grp("09   Photography")
sky = bpy.data.worlds.new("Evening • Qwantani")
sc.world = sky
sky.use_nodes = True
sun_az = 1.048
sun_el = 0.106
n = sky.node_tree.nodes
bg = next(q for q in n if q.type == "BACKGROUND")
e = node(sky, "TexEnvironment", -780, 0)
e.image = img("qwantani_sunset_puresky_4k.hdr")
coord = node(sky, "TexCoord", -1190, 0)
rot = node(sky, "Mapping", -995, 0)
rot.inputs["Rotation"].default_value[2] = -(0.6283 + sun_az)
connect(sky, coord.outputs["Generated"], rot.inputs[0])
connect(sky, rot.outputs[0], e.inputs[0])
clamp = node(sky, "VectorMath", -500, 0)
clamp.operation = "MINIMUM"
clamp.inputs[1].default_value = (13, 10, 8)
connect(sky, e.outputs[0], clamp.inputs[0])
lpath = node(sky, "LightPath", -490, 365)
y = mix(sky, clamp.outputs[0], e.outputs[0], lpath.outputs["Is Camera Ray"], x=-220, y=240)
connect(sky, y, bg.inputs["Color"])
bg.inputs[1].default_value = 0.55
bg.location = (30, 80)
next(q for q in n if q.type == "OUTPUT_WORLD").location = (290, 70)


def light(name, kind, loc, target, energy, color, size=0.1, depth=1, spec=True):
    d = bpy.data.lights.new(name, kind)
    d.energy = energy
    d.color = color
    if kind == "SUN":
        d.angle = size
    if kind == "AREA":
        d.shape = "RECTANGLE"
        d.size = size
        d.size_y = depth
    if kind == "SPOT":
        d.spot_size = size
        d.spot_blend = 0.62
        d.shadow_soft_size = 0.087
    o = put(name, d)
    o.location = loc
    o.visible_glossy = spec
    aim(o, target)
    o.hide_set(True)
    return o


sun_dir = (cos(sun_az) * cos(sun_el), sin(sun_az) * cos(sun_el), sin(sun_el))
light("Sun • last light", "SUN", Vector(sun_dir) * 50, (0, 0, 0), 4.1, (1, 0.541, 0.226), 0.024)
light(
    "Sky • negative side fill",
    "AREA",
    (-1.91, -4.2, 5.79),
    (0, 0, 0.65),
    545,
    (0.774, 0.875, 1),
    6.2,
    3,
    False,
)
light(
    "Sky • road reflection",
    "AREA",
    (-4.66, 1.82, 1.97),
    (-2, 0, 0.61),
    106,
    (1, 0.835, 0.652),
    1.64,
    2.38,
)
light(
    "Return • side silk",
    "AREA",
    (2.55, -4.24, 2.14),
    (0.15, 0, 0.71),
    136,
    (0.829, 0.91, 1),
    5.77,
    1.184,
)
light(
    "Return • windscreen",
    "AREA",
    (-3.55, -2.57, 3.87),
    (-0.72, 0, 0.49),
    151,
    (1, 0.89, 0.725),
    3.78,
    2.09,
    False,
)
for side in [-1, 1]:
    light(
        "Dipped beam • road",
        "SPOT",
        (-2.39, 0.589 * side, 0.653),
        (-6, side * 0.826, -0.01),
        28,
        (1, 0.655, 0.343),
        0.66,
    )


def camera(name, pos, at, lens, fstop=0):
    d = bpy.data.cameras.new(name)
    d.lens = lens
    d.clip_start = 0.05
    d.clip_end = 5500
    d.passepartout_alpha = 1
    o = put(name, d)
    o.location = pos
    aim(o, at)
    o.hide_set(True)
    if fstop:
        d.dof.use_dof = True
        d.dof.focus_distance = (Vector(pos) - Vector((-0.84, -0.33, 0.76))).length
        d.dof.aperture_fstop = fstop
        d.dof.aperture_blades = 9
    return o


cam_pos = (-5.91, -6.13, 1.69)
sc.camera = camera("01   Lakeside   /   300 E", cam_pos, (0.138, 0.129, 1.011), 44, 2.2)
camera("02   Around the bend", (-7.81, -3.56, 1.26), (0, 0, 0.95), 46, 5.0)
camera("03   Coast road   /   overview", (-12.4, -12.0, 8.85), (5.8, 5.1, 1.42), 35)
# Shared materials
coal = mat("Seal • charcoal", (0.012, 0.013, 0.017), 0.46)
rubber = mat("Rubber • road", (0.014, 0.016, 0.018), 0.56)
steel = mat("Steel • zinc", (0.305, 0.335, 0.338), 0.372, 0.76)
iron = mat("Iron • grey", (0.103, 0.116, 0.124), 0.44, 0.67)
white = mat("Enamel • alpine", (0.76, 0.755, 0.668), 0.34, 0.07)
red = mat("Reflective • vermilion", (0.72, 0.026, 0.012), 0.32, 0.14, 0.026)
reflector = mat("Reflective • glass", (0.84, 0.833, 0.693), 0.28, 0.21, 0.1)
sand = mat("Road dust", (0.203, 0.158, 0.096), 0.85)
stone = mat("Concrete • retaining wall", (0.282, 0.276, 0.254), 0.82)
bump(stone, noise(stone, point(stone), 38), 0.008)
wood = mat("Timber • weathered", (0.145, 0.076, 0.043), 0.85)
amber = mat("Amber light", (1, 0.242, 0.01), 0.26, 0.11, 0.39)
glass = mat("Glass • distant vehicles", (0.018, 0.039, 0.047), 0.133, 0.51, 0, 0.28)
silver = mat("Alloy • warm", (0.55, 0.572, 0.58), 0.24, 0.75)
tail = mat("Brake lights", (0.85, 0.015, 0.005), 0.2, 0.26, 0.48, 0.24)
beam = mat("Beam • halogen", (1, 0.73, 0.35), 0.23, 0.04, 4.8)

# The road is parameterised by distance along the centreline, with positive offsets toward the water.
grp("01   Coast road   /   pavement")


def align(s):
    if s <= 0:
        return s + 2.75, -4.60, 0.0
    r = 19.0
    a = min(s / r, 1.24)
    x = 2.75 + r * sin(a)
    y = -4.60 + r * (1 - cos(a))
    u = max(0, s - 1.24 * r)
    if u > 0:
        b = a - min(1.35, u / 25.0)
        x += 25 * (sin(a) - sin(b)) + max(0, u - 33.75) * cos(b)
        y += 25 * (cos(b) - cos(a)) + max(0, u - 33.75) * sin(b)
        a = b
    return x, y, a


def rise(s):
    u = max(0, s - 7)
    return 0.059 * (u - 2.9 * (1 - exp(-u / 2.9))) - 0.042 * max(0, s - 45)


def road(s, d=0, z=0):
    x, y, a = align(s)
    return (x - sin(a) * d, y + cos(a) * d, rise(s) + z)


def outer(s):
    return 3.49 + 2.99 * smooth((s + 15) / 5.5) * smooth((8.3 - s) / 7.2)


def rail(s):
    return outer(s) + 0.61


def grid_road(g, st, fn, m):
    g.rows([fn(s) for s in st], m, True)


asphalt = mat("Macadam • rain drying", (0.066, 0.071, 0.075), 0.45)
v = point(asphalt)
w = scaled(asphalt, v, (1 / 3.57, 1 / 3.57, 1), -1350, 220)
albedo = tex(asphalt, "asphalt_02_diff_2k.jpg", w, x=-990, y=600)
normal = tex(asphalt, "asphalt_02_nor_gl_2k.jpg", w, True, -1000, -610)
rgh = tex(asphalt, "asphalt_02_rough_1k.jpg", w, True, -1000, -200)
pools = noise(asphalt, scaled(asphalt, v, (0.46, 1.32, 0.29), -1250, 9), 0.78, 5, -925, 116)
dry = ramp(asphalt, pools, [(0.321, 0.032), (0.511, 0.87), (0.664, 1)], -640, 135)
tone = mix(asphalt, (0.26, 0.278, 0.297, 1), (0.738, 0.73, 0.71, 1), dry, x=-400, y=470)
connect(asphalt, mix(asphalt, albedo, tone, 1, "MULTIPLY", -211, 395), bs(asphalt).inputs[0])
connect(
    asphalt,
    mix(asphalt, (0.144, 0.144, 0.144, 1), rgh, dry, x=-297, y=82),
    bs(asphalt).inputs["Roughness"],
)
bs(asphalt).inputs["Coat Weight"].default_value = 0.095
bs(asphalt).inputs["Coat Roughness"].default_value = 0.196
nm = node(asphalt, "NormalMap", -380, -502)
nm.space = "WORLD"
connect(asphalt, normal, nm.inputs[1])
connect(
    asphalt,
    mix(asphalt, (0.052, 0.052, 0.052, 1), (0.524, 0.524, 0.524, 1), dry, x=-600, y=-205),
    nm.inputs[0],
)
q = bump(asphalt, pools, 0.003, 0.4, -153, -265)
connect(asphalt, nm.outputs[0], q.inputs["Normal"])
mark = mat("Marking • worn limestone", (0.58, 0.568, 0.505), 0.54)
v = point(mark)
p = noise(mark, v, 164, 2, -960, 121)
d = noise(mark, v, 13, 4, -950, 405)
wear = ramp(
    mark, mix(mark, d, p, 0.71, x=-713, y=314), [(0.373, 0.005), (0.485, 0.865), (0.701, 1)], -523, 417
)
connect(mark, mix(mark, (0.07, 0.073, 0.071, 1), (0.692, 0.641, 0.515, 1), wear), bs(mark).inputs[0])
bump(mark, p, 0.00145, 0.57)
gravel = mat("Shoulder • gravel and silt", (0.192, 0.171, 0.134), 0.784)
clr = tex(gravel, "gravel_road_diff_1k.jpg", scaled(gravel, point(gravel), (0.48, 0.48, 0.48)), box=True)
connect(gravel, mix(gravel, clr, (0.63, 0.572, 0.52, 1), 1, "MULTIPLY"), bs(gravel).inputs[0])
bump(gravel, clr, 0.028, 0.42)
bed = Geo()
edge = Geo()
paint = Geo()
stations = seq(-48, 93, 591)
grid_road(bed, stations, lambda s: [road(s, d) for d in [-3.49, -1.6, 0, 1.6, 3.24, outer(s)]], asphalt)
for sign in [-1, 1]:
    grid_road(
        edge,
        stations,
        lambda s: [
            road(s, (3.49 if sign < 0 else outer(s)) * sign + sign * d, z)
            for d, z in [
                (-0.042, -0.008),
                (0.022, 0.001),
                (0.15, -0.015),
                (0.337, -0.027),
                (0.749, -0.075),
                (1.38, -0.43),
            ]
        ],
        gravel,
    )
    grid_road(
        paint,
        stations,
        lambda s: [
            road(s, sign * ((3.255 if sign < 0 else outer(s) - 0.202) + v), 0.0028)
            for v in [-0.06, 0.06]
        ],
        mark,
    )
bed.build("Asphalt • twin lanes and turnout")
edge.build("Shoulders • graded aggregate")
for s in seq(-46, 86, 22):
    grid_road(paint, seq(s, s + 2.92, 18), lambda u: [road(u, d, 0.0026) for d in [-0.063, 0.063]], mark)
for i in range(8):
    s = -10.78 + 1.865 * i
    grid_road(
        paint, seq(s, s + 0.93, 7), lambda t: [road(t, 3.28 + d, 0.0034) for d in [-0.046, 0.046]], mark
    )
paint.build("Paint • centre dashes, edge lines and pull-off")
# Longitudinal hairlines with small, tapered branching fissures.
tar = mat("Bitumen • fissure", (0.016, 0.014, 0.013), 0.659)
g = Geo()
for i in range(18):
    x = rand(-6, 6)
    y = rand(-3.16, 1.56)
    a = rand(-0.7, 0.5)
    stroke = []
    for j in range(R.randint(15, 49)):
        x += 0.05 * cos(a)
        y += 0.05 * sin(a) + rand(-0.017, 0.017)
        a += rand(-0.23, 0.23)
        w = rand(0.0006, 0.0038)
        stroke.append([(x, y - w, 0.001), (x, y + w, 0.001)])
    g.rows(stroke, tar, True)
g.build("Asphalt • checking")
# Guard rails with the two folds of a W-beam and fishplate fasteners.
grp("02   Safety barriers   /   signage")
g = Geo()
hardware = Geo()
posts = Geo()
for i in range(-8, 19):
    a = -4.8 + 3.84 * i
    b = a + 3.855
    span = seq(a, b, 21)
    section = [
        (0, 0.439),
        (0.035, 0.463),
        (0.036, 0.485),
        (-0.033, 0.531),
        (-0.042, 0.574),
        (0.014, 0.627),
        (0.014, 0.661),
        (-0.044, 0.713),
        (-0.044, 0.744),
        (0.027, 0.808),
        (0.03, 0.824),
        (-0.013, 0.849),
    ]
    g.rows([[road(t, rail(t) + d, z) for d, z in section] for t in span], steel, True, soft=False)
    yaw = align(a)[2]
    posts.box(road(a, rail(a) + 0.139, 0.299), (0.106, 0.096, 1.102), iron, (0, 0, yaw))
    posts.box(road(a, rail(a) + 0.115, 0.64), (0.16, 0.189, 0.189), steel, (0, 0, yaw))
    for z in [0.505, 0.599, 0.681, 0.759]:
        hardware.pipe(road(a, rail(a) - 0.083, z), road(a, rail(a) + 0.012, z), 0.012, steel, 8)
    if i % 2 == 0:
        posts.box(
            road(a + 0.21, rail(a + 0.21) - 0.047, 0.647), (0.118, 0.028, 0.075), coal, (0, 0, yaw)
        )
        posts.box(
            road(a + 0.21, rail(a + 0.21) - 0.063, 0.647), (0.095, 0.009, 0.053), reflector, (0, 0, yaw)
        )
g.build("Zinc • fluted guard rail")
hardware.build("Guard rail • fasteners")
posts.build("Anchor posts and reflectors", 0.005)


def item_point(c, rot, u, v, z):
    return (c[0] + u * cos(rot) - v * sin(rot), c[1] + u * sin(rot) + v * cos(rot), c[2] + z)


# Reflector bollards
g = Geo()
for k in [1, -1]:
    for t in [-21, -11, 7.7, 14.6, 21.5, 28.4, 35.3, 42.2, 49.1, 56, 62.9, 69.8]:
        a = align(t)[2]
        d = rail(t) + 0.235 if k == 1 else -3.937
        loc = road(t, d, 0)

        def at(u, v, z):
            return item_point(loc, a, u, v, z)

        g.box(at(0, 0, 0.295), (0.094, 0.127, 0.76), white, (0, 0, a))
        g.box(at(0, 0, 0.796), (0.096, 0.129, 0.242), coal, (0, 0, a))
        g.box(at(0, 0, 0.967), (0.094, 0.127, 0.10), white, (0, 0, a))
        g.box(at(0, 0, 0.032), (0.125, 0.155, 0.137), coal, (0, 0, a))
        for sign in [-1, 1]:
            if sign == k:
                g.box(at(sign * 0.05, 0, 0.791), (0.012, 0.041, 0.124), reflector, (0, 0, a))
            else:
                for z in [0.756, 0.846]:
                    g.pipe(at(sign * 0.049, 0, z), at(sign * 0.055, 0, z), 0.021, reflector, 12)
g.build("Delineators • paired reflectors", 0.0035)


def chevron(t):
    a = align(t)[2] - 0.26
    c = road(t, -4.201, 0)

    def at(u, v, z):
        return item_point(c, a, u, v, z)

    g = Geo()
    g.pipe(at(0, 0, -0.24), at(0, 0, 1.65), 0.035, steel, 12)
    g.box(at(-0.036, 0, 1.446), (0.055, 0.66, 0.774), iron, (0, 0, a))
    g.box(at(-0.069, 0, 1.446), (0.014, 0.643, 0.757), white, (0, 0, a))
    for j in [-1, 1]:
        g.quad(
            [
                at(-0.08, y, 1.446 + j * h)
                for y, h in [(-0.253, 0.378), (0.023, 0.378), (0.292, 0), (0.008, 0)]
            ],
            red,
        )
    g.build("Bend • reflective chevron", 0.003)


for t in [14, 20.7, 27.4, 34.1, 40.8]:
    chevron(t)

grp("03   Lake   /   mountain ranges")


# Procedural erosion. Distance-scaled relief and haze are baked as vertex colour
# for the mountain meshes so distant surfaces do not require volume or light sampling.
def vn(u, v, seed=19):
    a = np.floor(u)
    b = np.floor(v)
    fu = u - a
    fv = v - b
    fu = fu * fu * (3 - 2 * fu)
    fv = fv * fv * (3 - 2 * fv)

    def h(i, j):
        t = np.sin(i * 154.424 + j * 145.391 + seed * 136.123) * 41576.69
        return t - np.floor(t)

    return (h(a, b) * (1 - fu) + h(a + 1, b) * fu) * (1 - fv) + (
        h(a, b + 1) * (1 - fu) + h(a + 1, b + 1) * fu
    ) * fv


def fractal(u, v, n, seed, ridged=False):
    f = 0
    w = 1
    for i in range(n):
        a = vn(u, v, seed + 7 * i) - 0.5
        f += w * ((0.38 - abs(a) * 2.2) if ridged else a)
        u, v = 1.73 * u - 1.17 * v + 10, 1.17 * u + 1.73 * v - 5
        w *= 0.53
    return f


def relief(name, verts, colors, m):
    # Upload regular grids directly, retaining just one indexed colour per vertex.
    nr, nc = verts.shape[:2]
    d = bpy.data.meshes.new(name)
    d.vertices.add(nr * nc)
    d.vertices.foreach_set("co", np.asarray(verts, dtype="f").reshape(-1))
    cells = np.arange(nr * nc, dtype="i").reshape(nr, nc)[:-1, :-1].ravel()
    loops = np.stack((cells, cells + nc, cells + nc + 1, cells + 1), axis=1)
    d.loops.add(loops.size)
    d.loops.foreach_set("vertex_index", loops.ravel())
    d.polygons.add(len(cells))
    d.polygons.foreach_set("loop_start", np.arange(0, loops.size, 4, dtype="i"))
    d.update(calc_edges=True)
    a = d.color_attributes.new(name="Aerial perspective", type="FLOAT_COLOR", domain="POINT")
    rgba = np.ones((nr, nc, 4), dtype="f")
    rgba[:, :, :3] = colors
    a.data.foreach_set("color", rgba.ravel())
    d.materials.append(m)
    o = put(name, d)
    o.visible_shadow = False
    o.visible_diffuse = False
    return o


alpine = mat("Granite • last light", (0.264, 0.276, 0.311))
attribute = node(alpine, "VertexColor", -570, 245)
attribute.layer_name = "Aerial perspective"
em = node(alpine, "Emission", 26, 413)
connect(alpine, attribute.outputs[0], em.inputs[0])
connect(
    alpine,
    em.outputs[0],
    next(n for n in alpine.node_tree.nodes if n.type == "OUTPUT_MATERIAL").inputs[0],
)
alpine.cycles.emission_sampling = "NONE"


def mountains(layer, dist, stations, cols, rows, seed):
    # Ridges run in polar coordinates. Use greater detail across the horizon than in depth.
    az, dy = np.meshgrid(np.linspace(0.048, 1.694, cols), np.linspace(-0.27, 0.19, rows))
    u = az * 11
    v = dy * 8
    flow = fractal(u * 0.85, v * 0.51, 4, seed) * 0.125
    ridge = fractal(az * 9, 0 * az, 5, seed + 3) * 0.065
    profile = np.interp(az, *zip(*stations))
    relief1 = fractal((u + flow) * 2.4, v * 1.46, 7, seed + 11, True)
    ribs = fractal((u + flow) * 8, v * 1.46 + flow, 5, seed + 7, True)
    peak = profile + 0.011 * fractal(u * 1.4, 0 * az, 6, seed + 45)
    height = peak * (1 - ((np.abs(dy - ridge)) / 0.168) ** 1.24)
    if layer < 2:
        height += 0.015 * relief1 + 0.006 * ribs + 0.008 * fractal((u + flow) * 5, v * 6, 4, seed + 25)
    else:
        height += 0.007 * relief1 + 0.004 * ribs + 0.004 * fractal(u * 6, v * 9, 4, seed + 23)
    height -= 0.0018 + np.clip((0.029 - profile), 0, 0.09)
    az = az + 0.031 * (dy - ridge) + flow * 0.024 + 0.009 * fractal(u * 0.873, v * 0.49, 3, seed + 81)
    radius = (1 + dy) * dist
    z = height * dist - 1.82
    verts = np.stack((cam_pos[0] + np.cos(az) * radius, cam_pos[1] + np.sin(az) * radius, z), axis=-1)
    normal = np.cross(np.gradient(verts, axis=0), np.gradient(verts, axis=1))
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-7)
    lit = np.clip(0.04 + normal[:, :, 0] * -0.69 + normal[:, :, 1] * 0.65 + normal[:, :, 2] * 0.28, 0, 1)
    tilt = np.abs(normal[:, :, 2])
    grain = fractal(u * 7, v * 9, 4, seed + 109)
    haze = np.clip(1 - height * 6.85, 0, 1)
    fog = np.exp(-((az - 1.047) ** 2 / 0.026))
    if layer < 2:
        snow = np.clip((height + 0.029 * tilt + 0.014 * grain - 0.111 - 0.018 * layer) * 106, 0, 1)
        col0 = np.array([0.096, 0.116, 0.169]) * (1 - 0.31 * layer)
        col1 = np.array([0.573, 0.606, 0.712])
        foundation = col0 + np.clip(1.54 * grain + 0.26, 0, 1)[:, :, None] * np.array(
            [0.063, 0.075, 0.093]
        )
        c = foundation * (1 - snow[:, :, None]) + col1 * snow[:, :, None]
        c += np.array([1, 0.554, 0.282]) * (lit**1.4 * (0.389 + snow * 0.971))[:, :, None]
        c += np.array([0.237, 0.221, 0.221]) * (haze**1.4)[:, :, None]
    else:
        c = (
            np.array([0.035, 0.072, 0.091])
            + np.array([0.038, 0.051, 0.042]) * (grain + 0.375)[:, :, None]
        )
        c += np.array([0.167, 0.088, 0.034]) * (lit * 0.42)[:, :, None]
        c += np.array([0.114, 0.093, 0.086]) * (haze**2.45)[:, :, None]
    c = (
        c * (1 - 0.28 * fog[:, :, None])
        + np.array([1.04, 0.529, 0.24])
        * ((0.50 - layer * 0.145) * fog * (0.91 + 0.35 * haze))[:, :, None]
    )
    return relief("Ridge %02d • folded terrain" % (layer + 1), verts, np.maximum(0, c), alpine)


mountains(
    0,
    2085,
    [
        (-0.25, 0.166),
        (0.268, 0.099),
        (0.523, 0.147),
        (0.622, 0.118),
        (0.695, 0.086),
        (0.736, 0.087),
        (0.759, 0.055),
        (0.801, 0.082),
        (0.825, 0.089),
        (0.852, 0.132),
        (0.875, 0.112),
        (0.891, 0.111),
        (0.922, 0.063),
        (0.951, 0.076),
        (0.982, 0.061),
        (1.023, 0.043),
        (1.072, 0.051),
        (1.099, 0.066),
        (1.139, 0.083),
        (1.167, 0.112),
        (1.22, 0.088),
        (1.38, 0.176),
        (1.85, 0.111),
    ],
    1150,
    124,
    27,
)
mountains(
    1,
    1280,
    [
        (-0.25, 0.09),
        (0.42, 0.085),
        (0.56, 0.047),
        (0.72, 0.078),
        (0.82, 0.047),
        (0.89, 0.064),
        (0.99, 0.009),
        (1.03, 0.015),
        (1.09, 0.034),
        (1.153, 0.069),
        (1.207, 0.051),
        (1.25, 0.093),
        (1.85, 0.16),
    ],
    858,
    94,
    34,
)
mountains(
    2,
    669,
    [
        (-0.25, 0.19),
        (0.43, 0.078),
        (0.565, 0.123),
        (0.71, 0.058),
        (0.833, 0.02),
        (0.91, 0.004),
        (1.014, 0.005),
        (1.1, 0.023),
        (1.159, 0.038),
        (1.222, 0.039),
        (1.406, 0.081),
        (1.85, 0.114),
    ],
    684,
    65,
    125,
)
lake = mat("Lake • jade ripples", (0.018, 0.088, 0.136), 0.114, 0.357, 0, 0.18)
bs(lake).inputs["IOR"].default_value = 1.334
v = point(lake)
ripples = noise(lake, scaled(lake, v, (0.35, 2.32, 1)), 1.9, 3)
bump(lake, ripples, 0.029, 0.38)
g = Geo()
g.quad([(-1030, -280, -1.822), (2374, -280, -1.822), (2374, 2602, -1.822), (-1030, 2602, -1.822)], lake)
g.build("Lake • waterline")
rock = mat("Scree • mica schist", (0.28, 0.236, 0.181), 0.824)
v = point(rock)
p = tex(rock, "rock_face_03_diff_1k.jpg", scaled(rock, v, (0.246, 0.246, 0.246)), box=True)
connect(rock, mix(rock, p, (0.507, 0.605, 0.691, 1), 1, "MULTIPLY"), bs(rock).inputs[0])
bump(rock, p, 0.063, 0.56)
moss = mat("Bank • forest floor", (0.067, 0.081, 0.021), 0.876)
v = point(moss)
t = noise(moss, v, 0.679, 6)
connect(
    moss,
    ramp(
        moss,
        t,
        [(0.21, (0.014, 0.021, 0.011)), (0.552, (0.091, 0.088, 0.036)), (0.755, (0.221, 0.174, 0.06))],
    ),
    bs(moss).inputs[0],
)
bump(moss, t, 0.068, 0.8)


def rough(x, y):
    return (
        0.45 * sin(2.67 * x + 0.89 * y) + 0.22 * cos(3.1 * x + 1.25 * y) + 0.43 * sin(x * 0.55 - 1.3 * y)
    )


def shore(s, u):
    x, y, z = road(s, outer(s) + u)
    return (
        x,
        y,
        z - 0.04 - max(u - 0.39, 0) * (0.572 + 0.113 * sin(s * 0.853)) + 0.077 * rough(x, y) * smooth(u),
    )


def hillside(s, u):
    x, y, z = road(s, -3.49 - u)
    z += (
        -0.08
        + (0.887 * rough(0.118 * x, 0.113 * y) + 0.54 * rough(x * 0.42, y * 0.4) + 0.19 * rough(x, y))
        * smooth(u * 0.43)
        + u * (0.34 + 0.162 * sin(s * 0.21))
        + 0.27 * max(0, u - 6)
    )
    return x, y, z


g = Geo()
b = Geo()
g.rows([[shore(s, u) for u in seq(0.18, 10, 32)] for s in seq(-42, 85, 341)], moss, True)
b.rows([[hillside(s, u) for u in seq(0.06, 16.5, 47)] for s in seq(-40, 95, 410)], rock)
g.build("Foreshore • hummocks")
b.build("Cliff • road cut")
# Bulk fill below the climbing road and behind the far bend.
g = Geo()
for k in [-1, 1]:
    g.rows(
        [[road(s, v, -h) for v, h in [(k * 0.4, 16), (k * 3.98, 0.355)]] for s in stations], rock, k < 0
    )
g.build("Fill • road foundation")

# A rock revetment between the lakeshore and the graded outer edge.
g = Geo()
g.rows(
    [
        [
            road(s, rail(s) + delta, h)
            for delta, h in [
                (3.56, -5.4),
                (2.7, -3),
                (1.95, -1.63),
                (0.868, -0.54),
                (0.24, -0.107),
                (0.02, -0.039),
                (-0.24, -0.028),
            ]
        ]
        for s in seq(-24, 68, 360)
    ],
    rock,
)
g.build("Revetment • battered rock wall")


def boulder(seed):
    rng = random.Random(seed)
    g = Geo()
    ring = []
    ph = seq(0, tau, 9)[:-1]
    for rad, z in [(0.73, -0.56), (1, -0.24), (0.93, 0.24), (0.64, 0.56), (0.027, 0.643)]:
        ring.append(
            [
                (
                    cos(t) * rad * rng.uniform(0.76, 1.17) + z * 0.21,
                    sin(t) * rad * rng.uniform(0.78, 1.12),
                    z + rng.uniform(-0.112, 0.112),
                )
                for t in ph
            ]
        )
    g.rows(ring, rock, False, True, False)
    g.add(ring[-1], [tuple(range(9))], rock)
    return g.build("Schist • fractured block", prototype=True)


rocks = [boulder(i) for i in range(7)]
for i in range(302):
    s = rand(-8, 42)
    u = rand(1.43, 5.86)
    x, y, z = shore(s, u)
    length = rand(0.19, 1.15)
    o = instance(
        R.choice(rocks),
        (x, y, z - 0.081),
        (length * 1.26, length * 0.84, length * rand(0.63, 1.2)),
        rand(-0.5, 0.5) + align(s)[2],
    )
    o.rotation_euler.x = rand(-0.42, 0.42)
    o.rotation_euler.y = rand(-0.25, 0.25)
for i in range(180):
    s = rand(17, 55)
    u = rand(1.7, 10)
    x, y, z = hillside(s, u)
    r = rand(0.27, 1.83)
    instance(R.choice(rocks), (x, y, z - 0.07), (r, r * 0.7, r * 1.26), rand(-0.7, 0.7) + align(s)[2])
# Lake and islands. Far trees are solid crown clusters sharing just a few mesh datablocks.
grp("04   Forest   /   instanced conifers")
bark = mat("Fir • trunk", (0.096, 0.057, 0.031), 0.85)
v = node(bark, "TexCoord", -1370, 20).outputs["Object"]
p = tex(bark, "fir_tree_01_bark_diff_1k.jpg", scaled(bark, v, (1.28, 1.28, 0.422)), box=True)
connect(bark, mix(bark, p, (0.56, 0.49, 0.434, 1), 1, "MULTIPLY"), bs(bark).inputs[0])
bump(bark, p, 0.013)
needles = [
    mat("Fir • %02d" % j, c, 0.843, 0, 0.065)
    for j, c in enumerate(
        [
            (0.033, 0.066, 0.033),
            (0.05, 0.088, 0.048),
            (0.061, 0.127, 0.041),
            (0.102, 0.149, 0.048),
            (0.128, 0.179, 0.059),
        ]
    )
]
twig = mat("Fir • needle sprays", (0.051, 0.119, 0.037), 0.82)
branch = tex(twig, "fir_tree_01_twig_diff_1k.jpg", x=-889, y=354)
mask = tex(twig, "fir_tree_01_twig_alpha_1k.jpg", linear=True, x=-889, y=-84)
connect(twig, mix(twig, branch, (0.484, 0.71, 0.53, 1), 1, "MULTIPLY"), bs(twig).inputs[0])
connect(twig, mul(twig, mask, 0.38, -320, -110, "GREATER_THAN"), bs(twig).inputs["Alpha"])


def fir(seed, level):
    rng = random.Random(seed)
    U = rng.uniform
    tree = Geo()
    sprays = Geo()
    base = U(0.09, 0.243)
    stem = U(0.061, 0.091)
    tree.pipe((0, 0, -0.27), (0, 0, 10.04), stem, bark, 9 if level > 0 else 5, 0.012)
    wide = U(1.56, 2.17)
    if level == 0:
        # A low-cost stepped silhouette for stands tens of metres from the camera.
        for k in range(10):
            z = base * 10 + ((1 - base) * 10 - 1.3) * k / 9
            r = wide * ((10 - z) / 9) ** 0.801
            a = U(-1, 1)
            pts = []
            for i in range(13):
                t = i * tau / 13 + a
                f = r * U(0.54, 1.23)
                pts.append((cos(t) * f, sin(t) * f, z + U(-0.56, 0.26)))
            tree.add(
                pts + [(0, 0, min(10.2, z + 2.23))],
                [(i, (i + 1) % 13, 13) for i in range(13)],
                needles[rng.randint(0, 2)],
                True,
            )
    else:
        # A central crown and side shoots carry the broken silhouette. Only close trees use cutouts.
        for j in range(16):
            z = base * 10 + ((1 - base) * 10 - 0.82) * j / 15
            r = wide * ((10 - z) / 9) ** 0.764
            a = U(0, tau)
            count = rng.randrange(4, 7)
            for k in range(count):
                t = a + tau * k / count + U(-0.133, 0.133)
                v = Vector((cos(t), sin(t), 0))
                w = Vector((-sin(t), cos(t), 0))
                h = Vector((0, 0, 1))
                c = Vector((0.017 * sin(z), 0.023 * cos(z), z + U(-0.141, 0.141)))
                rad = r * U(0.6, 1.36)
                fall = U(0.06, 0.46) * rad
                start = c + v * rad * 0.22
                mid = c + v * rad * 0.67 - h * fall * 0.81
                tip = c + v * rad + h * (U(-0.1, 0.26) - fall)
                size = rad * U(0.103, 0.186)
                color = needles[rng.randrange(0, 3)]
                if level == 2:
                    tree.pipe(c, tip, 0.014, bark, 4, 0.002, False)
                tree.add(
                    [
                        c + h * 0.23,
                        start + w * size * 0.94 - h * 0.14,
                        mid + w * size * 0.63 - h * 0.15,
                        tip,
                        mid - w * size * 0.63 - h * 0.18,
                        start - w * size * 0.96 - h * 0.11,
                        mid + h * 0.121,
                        start + h * 0.18,
                    ],
                    [
                        (0, 1, 7),
                        (1, 2, 7),
                        (7, 2, 6),
                        (2, 3, 6),
                        (3, 4, 6),
                        (4, 7, 6),
                        (4, 5, 7),
                        (5, 0, 7),
                    ],
                    color,
                    True,
                )
                for flip in [-1, 1]:
                    for t0 in [0.38, 0.64, 0.83]:
                        o = c.lerp(mid, t0 / 0.68) if t0 <= 0.68 else mid.lerp(tip, (t0 - 0.68) / 0.32)
                        b = o + v * (size * 0.43) + flip * w * size * U(0.79, 1.55) - h * U(0.08, 0.29)
                        tree.add(
                            [o - v * 0.147, o + h * U(0.11, 0.27), b, o + v * 0.156],
                            [(0, 1, 2), (1, 3, 2)],
                            needles[rng.randint(0, 3)],
                            True,
                        )
                        if level == 2:
                            for a0 in [b, o + v * 0.212 + flip * w * size * 0.57 + h * U(0.057, 0.174)]:
                                center = o.lerp(a0, 0.48)
                                along = (a0 - o).normalized() * (0.201 + size * 0.417)
                                cross = along.cross(h + v * 0.49).normalized() * along.length * 0.806
                                uv = rng.choice(
                                    [
                                        (0.169, 0.676, 0.449, 0.978),
                                        (0.298, 0.216, 0.646, 0.6),
                                        (0.649, 0.618, 0.945, 0.985),
                                        (0.63, 0.169, 0.947, 0.565),
                                    ]
                                )
                                x, y, x2, y2 = uv
                                sprays.quad(
                                    [
                                        center - along - cross,
                                        center - along + cross,
                                        center + along + cross,
                                        center + along - cross,
                                    ],
                                    twig,
                                    [(x, y), (x2, y), (x2, y2), (x, y2)],
                                )
    # Branchlets break up distant crowns without transparent cards.
    detail = random.Random(seed + 781)
    D = detail.uniform
    if level == 0:
        for k in range(40):
            a = D(0, tau)
            z = D(base * 10, 9.81)
            r = wide * ((10 - z) / 9) ** 0.772
            h = Vector((0, 0, z))
            v = Vector((cos(a), sin(a), 0))
            w = Vector((-sin(a), cos(a), 0))
            p = h + v * (r * D(0.94, 1.42)) + Vector((0, 0, D(-0.28, 0.14)))
            tree.add(
                [
                    h + Vector((0, 0, 0.79)),
                    h + v * r * 0.647 + w * r * 0.28,
                    p,
                    h + v * r * 0.66 - w * r * 0.291,
                ],
                [(0, 1, 2), (0, 2, 3)],
                detail.choice(needles[:3]),
                True,
            )
    else:
        for k in range(48):
            t = k * 2.391
            z = D(7.3, 10.024)
            r = wide * ((10.21 - z) / 9) ** 0.733
            tip = Vector((r * cos(t), r * sin(t), z + D(-0.29, 0.28)))
            tree.add(
                [(0, 0, z), tip, (0.043 * cos(t + 0.7), 0.041 * sin(t + 0.7), z + 0.24)],
                [(0, 1, 2)],
                detail.choice(needles[:3]),
            )
    return (
        tree.build("Fir • LOD %s.%02d" % (level, seed), prototype=True),
        sprays.build("Twigs • %02d" % seed, prototype=True) if sprays.f else None,
    )


trees = [[fir(20 * j + i, j) for i in range(n)] for j, n in enumerate([5, 5, 3])]


def plant(pos, height, level, width=1):
    data, leaf = R.choice(trees[level])
    a = rand(-pi, pi)
    scale = (width * height * 0.1, width * height * 0.1, height * 0.1)
    instance(data, pos, scale, a)
    if leaf:
        instance(leaf, pos, scale, a)


# A wooded headland emerges above the lake behind the turn.
def pointland(x, y):
    r = ((x - 65) / 23) ** 2 + ((y - 46) / 14) ** 2
    q = ((x - 76) / 22) ** 2 + ((y - 54) / 18) ** 2
    return max(7.77 * (1 - r), 3.9 * (1 - q)) - 0.72 + 0.39 * rough(x * 0.46, y * 0.46)


g = Geo()
g.rows([[(x, y, pointland(x, y)) for x in seq(30, 103, 100)] for y in seq(18, 83, 88)], moss)
g.build("Wooded headland")
for i in range(625):
    x = rand(40, 95)
    y = rand(34, 72)
    z = pointland(x, y)
    if z < -1.66 or x < y * 1.19:
        continue
    plant((x, y, z - 0.18), rand(2.22, 7.21), 0 if y > 33 else 1, rand(0.58, 1))
for i in range(278):
    s = rand(13, 61)
    u = rand(1.97, 16.19)
    v = hillside(s, u)
    if s < 25 and u < 4:
        continue
    plant(v, rand(3.4, 10.6), 1 if u < 7.83 else 0, rand(0.68, 1.22))
for i in range(86):
    s = rand(34, 55)
    u = rand(1.21, 3.37)
    v = shore(s, u)
    if v[2] < -1.77:
        continue
    plant(v, rand(2.22, 5.36), 1, rand(0.69, 0.97))
for t, u, height in [
    (-7.73, 1.57, 10.8),
    (-6.78, 2.29, 6.7),
    (-5.323, 1.59, 4.38),
    (9.7, 2.82, 2.82),
    (11.8, 1.99, 2.39),
    (28.68, 1.63, 2.91),
    (32.32, 2.24, 5.69),
]:
    plant(shore(t, u), height, 2)
for t, u, height in [(25.64, 2.78, 6.18), (26.22, 2.01, 7.95), (29.94, 2.79, 6.2), (34, 2.16, 11.4)]:
    plant(hillside(t, u), height, 2)
for i in range(48):
    s = rand(-16, 9)
    plant(hillside(s, rand(2.4, 7)), rand(4.2, 8.75), 1)

# Period traffic. One mesh per vehicle, blocks for unseen parts and contours for the silhouettes.
grp("05   Traffic   /   mountain route")
scarlet = mat("Touring red", (0.607, 0.053, 0.021), 0.28, 0.244, 0, 0.544)
teal = mat("Camper • fjord", (0.033, 0.227, 0.245), 0.292, 0.337, 0, 0.428)
cream = mat("Camper • ivory", (0.731, 0.602, 0.426), 0.31, 0.159, 0, 0.423)
orange = mat("Luggage • saddle", (0.24, 0.074, 0.025), 0.61)
bright_trim = silver
black_letter = coal


def traffic(t, d, van=False):
    g = Geo()
    m = teal if van else scarlet
    w = 0.876 if van else 0.803
    length = 2.17 if van else 1.922
    belt = 1.061 if van else 0.832
    top = 1.929 if van else 1.397
    end = length - 0.052
    front = -end + 0.033 if van else -0.964
    back = end - 0.015 if van else end - 0.113
    roof1 = front + (0.319 if van else 0.603)
    roof2 = back - (0.127 if van else 0.276)

    def cross(x, r, z):
        return [
            (x, y, h)
            for y, h in [
                (-r + 0.077, 0.186),
                (-r, 0.252),
                (-r, 0.62),
                (-r + 0.021, z - 0.028),
                (-r + 0.085, z),
                (0, z + 0.034),
                (r - 0.085, z),
                (r - 0.021, z - 0.028),
                (r, 0.62),
                (r, 0.252),
                (r - 0.077, 0.186),
            ]
        ]

    sections = [
        cross(x, w - r, z)
        for x, r, z in [
            (-end, 0.066, belt - 0.122),
            (-end + 0.08, 0.026, belt - 0.085),
            (front + 0.015, 0, belt),
            (back - 0.009, 0.009, belt + 0.017),
            (end - 0.009, 0.056, belt),
        ]
    ]
    g.rows(sections, m, False, True)
    for pts in [sections[0], sections[-1]]:
        g.add(pts, [tuple(range(len(pts)))], m)
    cabin = cream if van else m
    # Reflected horizon and a dark header on each windscreen.
    sky_glass = mat("Glass • sky bounce", (0.062, 0.103, 0.144), 0.215, 0.48, 0.04, 0.312)

    def screen(u, v, dy):
        return (
            (1 - v) * front + v * roof1 - dy,
            u * ((w - 0.062) * (1 - v) + (w - 0.14) * v),
            belt + (top - belt) * v,
        )

    g.quad(
        [screen(a, b, 0.012) for a, b in [(-0.94, 0.05), (0.94, 0.05), (0.94, 0.914), (-0.94, 0.914)]],
        sky_glass,
    )
    g.pipe(screen(-0.94, 0.073, 0.027), screen(0.952, 0.073, 0.027), 0.017, coal)
    for k in [-0.55, 0.355]:
        g.pipe(screen(k - 0.267, 0.097, 0.032), screen(k + 0.196, 0.182, 0.032), 0.011, coal)
    g.box(screen(0, 0.834, 0.032), (0.032, 0.223, 0.072), coal)
    g.pipe(screen(-0.99, 0.972, 0.02), screen(0.99, 0.972, 0.02), 0.033, iron)
    for sign in [-1, 1]:
        x0 = -0.686 if not van else -1.681
        g.box((x0, sign * (w + 0.031), belt + 0.095), (0.091, 0.214, 0.1), rubber)
        g.box((-0.21, sign * (w - 0.15), top + 0.025), (0.73, 0.029, 0.017), silver)
    for k in [-1, 1]:
        y = k * (w - 0.062)
        y2 = k * (w - 0.14)
        g.quad([(front, y, belt), (back, y, belt), (roof2, y2, top), (roof1, y2, top)], glass)
        g.quad(
            [(front, y, belt), (front, -y, belt), (roof1, -y2, top), (roof1, y2, top)]
            if k < 0
            else [(back, y, belt), (back, -y, belt), (roof2, -y2, top), (roof2, y2, top)],
            glass,
        )
        for a, b in [(front, roof1), (back, roof2)]:
            g.pipe((a, y, belt), (b, y2, top), 0.045 if a == front else 0.067, cabin)
        for f in [0.28, 0.524, 0.768] if van else [0.428, 0.831]:
            x = roof1 + (roof2 - roof1) * f
            g.pipe((x, y, belt), (x, y2, top), 0.033 if van else 0.042, cabin if van else coal)
        g.pipe((front, y, belt), (back, y, belt), 0.037, cabin)
        g.box((0, w * k, 0.475), (length * 1.84, 0.019, 0.047), coal)
        g.box((front + 0.166, w * 1.067 * k, belt + 0.078), (0.114, 0.253, 0.103), coal)
        g.box((0.109, w * k, belt - 0.107), (0.163, 0.023, 0.035), coal)
        g.box((0.0, w * 0.92 * k, 0.212), (2.06, 0.09, 0.064), coal)
        for x in [-1.218, 1.17]:
            r = 0.322 if van else 0.292
            g.pipe((x, k * (w - 0.158), r), (x, k * (w + 0.033), r), r, rubber, 28)
            g.pipe((x, k * (w + 0.034), r), (x, k * (w + 0.042), r), r * 0.626, steel, 26)
            g.pipe((x, k * (w + 0.043), r), (x, k * (w + 0.052), r), r * 0.445, silver, 20)
            g.pipe((x, k * (w + 0.053), r), (x, k * (w + 0.059), r), r * 0.161, coal, 14)
            for a in seq(0, tau, 12)[:-1]:
                q = x + r * 0.514 * cos(a)
                v = r + 0.514 * r * sin(a)
                g.pipe((q, k * (w + 0.042), v), (q, k * (w + 0.044), v), 0.013, coal, 6)
            for a, b in zip(seq(0, pi, 19), seq(0, pi, 19)[1:]):
                g.pipe(
                    (x + (r + 0.026) * cos(a), k * (w + 0.016), r + (r + 0.026) * sin(a)),
                    (x + (r + 0.026) * cos(b), k * (w + 0.016), r + (r + 0.026) * sin(b)),
                    0.023,
                    coal,
                    6,
                )
    g.box(((roof2 + roof1) * 0.5, 0, top), (roof2 - roof1 + 0.084, 2 * w - 0.22, 0.082), cabin)
    for k in [-1, 1]:
        g.box((k * end, 0, 0.374), (0.174, 2 * w - 0.036, 0.129), rubber)
        g.box((k * (end + 0.09), 0, 0.381), (0.023, 0.488, 0.112), white)
        g.box((end + 0.002, k * (w - 0.225), 0.603), (0.066, 0.316, 0.162), tail)
        g.box((end + 0.005, k * (w - 0.225), 0.664), (0.068, 0.309, 0.039), amber)
        g.box((-end - 0.026, k * (w - 0.126), 0.559), (0.046, 0.11, 0.095), amber)
        g.box((end - 0.12, k * (w - 0.032), 0.632), (0.242, 0.018, 0.091), tail)
    g.box((-end - 0.019, 0, 0.576), (0.044, 2 * w - 0.258, 0.21), coal)
    for z in seq(0.496, 0.668, 6):
        g.box((-end - 0.043, 0, z), (0.008, 1.213, 0.007), iron)
    for q in [-0.548, -0.342, 0.342, 0.548]:
        r = 0.084 if abs(q) > 0.4 else 0.063
        g.pipe((-end - 0.04, q, 0.573), (-end - 0.057, q, 0.573), r + 0.013, silver, 20)
        g.pipe((-end - 0.057, q, 0.573), (-end - 0.063, q, 0.573), r, beam, 20)
    g.pipe((-end - 0.047, 0, 0.579), (-end - 0.063, 0, 0.579), 0.057, silver, 18)
    if van:
        g.box((0.16, 0, top + 0.125), (3.16, 1.326, 0.194), cream)
        for k in [-1, 1]:
            g.box((0.699, k * 0.477, top + 0.263), (1.748, 0.041, 0.065), iron)
            g.box((end + 0.003, k * 0.726, 1.387), (0.038, 0.18, 0.723), cream)
            g.box((end + 0.011, k * 0.755, 0.659), (0.063, 0.15, 0.329), tail)
        g.box((0.826, 0, top + 0.371), (1.123, 0.883, 0.267), orange)
        for y in [-0.296, 0.296]:
            g.box((0.826, y, top + 0.371), (1.132, 0.043, 0.277), coal)
        for z in seq(0.843, 1.16, 5):
            g.box((end + 0.005, 0, z), (0.025, 1.42, 0.063), cream)
        g.box((end + 0.027, 0, 1.858), (0.057, 1.505, 0.124), cream)
    if van:
        # Rear hatch, cooling slats, two rails, panel breaks and bumper trims.
        for k in [-1, 1]:
            for h in [0.53, 0.95, 1.009]:
                g.box((0, (w - 0.008) * k, h), (3.941, 0.029, 0.023), bright_trim)
            for x in [-1.17, 1.679]:
                g.box((x, w * k, 0.807), (0.012, 0.023, 0.484), coal)
            for j in range(6):
                g.box((1.71, k * (w - 0.056), 1.179 + j * 0.064), (0.44, 0.041, 0.029), iron)
            g.box((end + 0.036, k * 0.754, 0.735), (0.022, 0.15, 0.094), amber)
            g.box((end + 0.052, k * 0.744, 0.606), (0.024, 0.145, 0.111), tail)
            g.box((end + 0.036, k * 0.609, 1.428), (0.041, 0.052, 0.772), cream)
        for z in [0.836, 1, 1.699]:
            g.box((end + 0.019, 0, z), (0.026, 1.473, 0.029), white)
        g.box((end + 0.04, 0, 1.804), (0.021, 1.331, 0.041), coal)
        g.box((end + 0.038, 0, 0.921), (0.057, 0.257, 0.054), coal)
        g.box((end + 0.047, 0, 0.693), (0.051, 0.476, 0.117), reflector)
        for i in range(5):
            g.box((end + 0.075, 0.065 * (i - 2), 0.692), (0.009, 0.032, 0.078), black_letter)
        for k in [-1, 1]:
            g.box((0.047, k * 0.53, 1.953), (3.216, 0.087, 0.063), silver)
            g.pipe((end + 0.028, k * 0.605, 1.22), (end + 0.063, k * 0.57, 1.858), 0.018, coal)
    else:
        for k in [-1, 1]:
            g.box((0, w * k, 0.702), (0.017, 0.027, 0.316), rubber)
            g.box((-0.131, w * k, 0.73), (0.147, 0.033, 0.041), iron)
            g.box((end - 0.17, w * k, 0.794), (0.196, 0.014, 0.031), rubber)
            g.box((-0.02, w * k, 0.465), (length * 1.79, 0.026, 0.009), bright_trim)
            g.pipe((-0.811, 0.663 * k, 0.771), (-0.412, 0.692 * k, 1.382), 0.013, coal)
            g.box((-end - 0.088, k * 0.679, 0.388), (0.022, 0.154, 0.055), amber)
        g.box((-end - 0.075, 0, 0.241), (0.031, 0.883, 0.061), iron)
        for v in [-0.292, 0, 0.292]:
            g.box((-end - 0.093, v, 0.241), (0.012, 0.017, 0.067), coal)
        for v in [-0.186, -0.116, -0.043, 0.076, 0.142, 0.192]:
            g.box((-end - 0.11, v, 0.378), (0.012, 0.029, 0.066), coal)
        g.box((end - 0.14, 0, top + 0.022), (0.146, 1.438, 0.071), rubber)
    o = g.build("Camper • outgoing lane" if van else "Hatchback • approaching", 0.013)
    o.location = road(t, d, 0.005)
    o.scale = (0.928,) * 3 if not van else (0.984,) * 3
    o.rotation_euler = (0, -0.056 if d > 0 else 0.059, align(t)[2] + (pi if d < 0 else 0))
    o["Centreline station"] = t
    o["Lane offset"] = d


traffic(22.46, 1.617)
traffic(39.61, -1.612, True)
# A sailboat under way and a smaller boat across the bay.
grp("06   Water   /   village")
canvas = mat("Sail • flax", (0.697, 0.637, 0.496), 0.73, 0, 0.153)
navy = mat("Hull • deep blue", (0.021, 0.054, 0.093), 0.347, 0.093)
wake = mat("Water • broken wake", (0.57, 0.615, 0.642), 0.29, 0.031, 0.056)


def sailboat(theta, distance, scale):
    g = Geo()
    sections = []
    for x, w, z in [
        (-4.1, 0.019, 0.812),
        (-2.4, 1.09, 0.61),
        (-1, 1.326, 0.58),
        (1.8, 1.289, 0.58),
        (3.67, 0.87, 0.769),
    ]:
        sections.append(
            [(x, w * k, h) for k, h in [(-1, z), (-0.76, 0.03), (0, -0.49), (0.76, 0.03), (1, z)]]
        )
    g.rows(sections, navy, False, True)
    for k in [-1, 1]:
        for a, b in zip(sections, sections[1:]):
            g.pipe(a[0 if k < 0 else -1], b[0 if k < 0 else -1], 0.065, white)
    g.box((0.64, 0, 0.736), (3.534, 1.639, 0.531), canvas)
    g.pipe((-0.75, 0, 0.641), (-0.75, 0, 10.56), 0.066, iron)
    g.pipe((-0.75, 0, 1.638), (3.47, 0, 1.85), 0.063, iron)
    g.pipe((-3.87, 0, 0.821), (-0.75, 0, 10.29), 0.014, iron)
    g.pipe((3.53, 0, 0.791), (-0.75, 0, 10.22), 0.013, iron)
    for a, b, u, v in [(-0.636, 3.19, 1.79, 10.21), (-1.04, -3.68, 1.16, 8.82)]:
        g.rows(
            [
                [
                    (
                        a + (b - a) * x * (1 - h),
                        0.55 * (1 - h) * sin(pi * x),
                        u + (v - u) * h + 0.173 * x,
                    )
                    for x in seq(0, 1, 10)
                ]
                for h in seq(0, 0.986, 10)
            ],
            canvas,
        )
    for i in range(31):
        x = rand(-3, 13)
        y = R.choice([-1, 1]) * (x * 0.224 + 1.14)
        g.box((x, y, 0.015), (rand(0.2, 1.24), rand(0.03, 0.13), 0.04), wake)
    o = g.build("Sloop • lake crossing")
    o.location = (cam_pos[0] + distance * cos(theta), cam_pos[1] + distance * sin(theta), -1.819)
    o.rotation_euler.z = theta - pi / 2 - 0.204
    o.scale = (scale,) * 3


sailboat(1.018, 212, 0.892)
sailboat(1.136, 330, 0.591)
# Far lakeside hamlet nestled into the foot of a secondary ridge.
plaster = mat("Village • plaster", (0.628, 0.453, 0.288), 0.848, 0, 0.13)
roofing = mat("Roof tiles • oxide", (0.29, 0.115, 0.081), 0.78, 0, 0.114)
glimmer = mat("Village • light", (0.95, 0.53, 0.105), 0.53, 0, 2)
g = Geo()


def cottage(c, w, l, h, a, church=False):
    def local(v, u, z):
        return item_point(c, a, v, u, z)

    m = plaster if church or R.random() < 0.66 else wood
    g.box(local(0, 0, h / 2 - 0.5), (l, w, h + 1), m, (0, 0, a))
    for k in [-1, 1]:
        g.quad(
            [
                local(x * l, y * w, z)
                for x, y, z in [
                    (-0.58, k * 0.614, h),
                    (0.58, k * 0.614, h),
                    (0.58, 0, h + w * 0.35),
                    (-0.58, 0, h + w * 0.35),
                ]
            ],
            roofing,
        )
        g.add(
            [local(k * l * 0.5, y * w, z) for y, z in [(-0.5, h), (0.5, h), (0, h + w * 0.33)]],
            [(0, 1, 2)],
            m,
        )
        for j in [-0.34, 0, 0.34]:
            g.box(
                local(j * l, k * w * 0.51, h - 0.99),
                (0.91, 0.14, 1.19),
                glimmer if R.random() < 0.4 else coal,
                (0, 0, a),
            )
    if church:
        g.box(local(3, 0, 5.4), (3.2, 3.2, 12), plaster, (0, 0, a))
        g.pipe(local(3, 0, 11.4), local(3, 0, 17.6), 2.4, navy, 6, 0.03)
        g.pipe(local(3, 0, 17.6), local(3, 0, 18.5), 0.09, iron)


for i in range(3):
    center = [1.182, 0.872, 0.799][i]
    dist = [525, 569, 583][i]
    x = cam_pos[0] + dist * cos(center)
    y = cam_pos[1] + dist * sin(center)
    base_point = (x, y, -1.88)
    a = center - pi / 2
    g.rows(
        [
            [item_point(base_point, a, u, v, h + 0.451 * sin(u * 0.117)) for u in seq(-59, 62, 58)]
            for v, h in [(-12, -1.4), (-5, 0.57), (6, 1.83), (24, 3.36), (46, 4.12), (69, -1.82)]
        ],
        moss,
    )
    for j in range(17):
        c = item_point(
            base_point,
            a,
            (j % 7) * 11.14 - 33 + rand(-2.7, 2.7),
            rand(1.1, 4.3) + (j // 7) * 11.4,
            1.42 + (j // 7),
        )
        cottage(
            c, rand(4, 6.2), rand(4.86, 9.6), rand(2.74, 5.41), a + rand(-1.2, 0.69), i == 1 and j == 10
        )
    for j in range(103):
        c = item_point(base_point, a, rand(-56, 57), rand(4, 36), 1.61)
        plant(c, rand(5.72, 15.76), 0, 1.28)
g.build("Hamlets • distant rooflines")
# Foothills and trees along the waterline soften the steep road cut.
for i in range(33):
    rr = random.Random(649 + i)
    s = rr.uniform(26, 34.4)
    u = rr.uniform(3.3, 4.85)
    p = shore(s, u)
    if p[2] > -2.086:
        data = trees[1][i % 4][0]
        h = rr.uniform(1.53, 3.1)
        instance(
            data, (p[0], p[1], max(-1.82, p[2])), (h * 0.116, h * 0.116, h * 0.1), rr.uniform(0, tau)
        )

# Vegetation along the cut and through the guard rail.
grp("07   Verges   /   meadow")
reeds = [
    mat("Meadow • %02d" % i, c, 0.77, 0, 0.16)
    for i, c in enumerate(
        [
            (0.089, 0.117, 0.024),
            (0.211, 0.202, 0.034),
            (0.065, 0.118, 0.018),
            (0.253, 0.296, 0.073),
            (0.401, 0.311, 0.105),
            (0.393, 0.266, 0.046),
        ]
    )
]
petals = [
    mat("Petals • %d" % i, c, 0.691, 0, 0.29)
    for i, c in enumerate(
        [(0.826, 0.632, 0.268), (0.859, 0.833, 0.571), (0.378, 0.197, 0.478), (0.83, 0.274, 0.025)]
    )
]


def tuft(i):
    g = Geo()
    rng = random.Random(i + 12)
    un = rng.uniform
    for j in range(65):
        t = un(0, tau)
        r = un(0.0, 0.151)
        h = un(0.11, 0.498) * (0.76 if i % 2 == 0 else 1)
        v = Vector((cos(t), sin(t), 0))
        u = Vector((-sin(t), cos(t), 0))
        z = Vector((0, 0, 1))
        p0 = v * r - z * 0.025
        p1 = p0 + v * r * 0.37 + z * h * 0.53
        p2 = p1 + v * (un(0.32, 1.54) * r + 0.024) + z * h * un(0.04, 0.527)
        w = un(0.0021, 0.0076)
        g.add(
            [p0 - u * w, p0 + u * w, p1 + u * w * 0.76, p1 - u * w * 0.78, p2],
            [(0, 1, 2, 3), (3, 2, 4)],
            rng.choice(reeds[:4] if i % 3 == 1 else reeds),
        )
        if j % 12 == 0:
            g.pipe(p2, p2 + (p2 - p1) * 0.49, 0.009, reeds[4], 4, 0.001, False)
    return g.build("Meadow • seed heads", prototype=True)


tufts = [tuft(i) for i in range(8)]
for i in range(870):
    s = rand(-8, 39)
    u = rand(0.368, 2.38)
    if i % 4 == 0:
        p = hillside(rand(16, 45), u + 0.15)
    else:
        p = shore(s, u)
    instance(R.choice(tufts), p, rand(0.49, 1.24), rand(0, tau))
g = Geo()
for i in range(356):
    s = R.choice([-5.1, -4.1, -1.91, 1.13, 2.2, 4.8, 5.5, 6, 8, 12, 16]) + rand(-0.38, 0.38)
    u = rand(0.48, 1.26)
    v = Vector(shore(s, u))
    tip = v + Vector((rand(-0.134, 0.134), rand(-0.16, 0.16), rand(0.245, 0.619)))
    g.pipe(v, tip, 0.0027, reeds[0], 4, 0.001, False)
    color = R.choice(petals)
    for a in seq(0, tau, 6)[:-1]:
        r = rand(0.012, 0.029)
        g.add(
            [
                tip,
                tip + Vector((r * cos(a - 0.554), r * sin(a - 0.554), 0.016)),
                tip + Vector((r * cos(a + 0.554), r * sin(a + 0.554), 0.012)),
            ],
            [(0, 1, 2)],
            color,
        )
g.build("Alpine meadow • yarrow and bellflowers")


def shrub():
    g = Geo()
    for k in range(39):
        t = rand(0, tau)
        r = rand(0.058, 0.724)
        O = Vector((0, 0, 0))
        p = Vector((r * cos(t), r * sin(t), rand(0.34, 0.96) - r * 0.27))
        g.pipe(O, p, 0.0071, wood, 4, 0.002, False)
        for j in range(23):
            base = O.lerp(p, j * 0.022 + 0.498)
            b = rand(0, tau)
            size = rand(0.035, 0.119)
            edge = Vector((-sin(b), cos(b), 0)) * size * 0.34
            top = base + Vector((cos(b) * size, sin(b) * size, rand(0.003, 0.145)))
            h = base.lerp(top, 0.5) + Vector((0, 0, 0.016))
            g.quad([base, h + edge, top, h - edge], R.choice(needles[1:] + reeds[:2]))
    return g.build("Verge • salix", prototype=True)


bush = [shrub() for i in range(4)]
for i in range(155):
    s = rand(-7, 36)
    u = rand(0.981, 3.69)
    instance(R.choice(bush), shore(s, u), rand(0.66, 1.68), rand(0, tau))
for i in range(69):
    s = rand(15, 46)
    u = rand(1.31, 4.9)
    instance(R.choice(bush), hillside(s, u), rand(1.05, 2.45), rand(0, tau))
# Windblown debris collects along the shoulder. Keep the travel lanes relatively clean.
g = Geo()
for i in range(1697):
    s = rand(-10, 9)
    u = outer(s) - R.expovariate(3.1)
    if i % 15 == 1:
        u = rand(1.45, 5.47)
    if abs(s + 2.75) < 2.4 and 3.53 < u < 5.66:
        continue
    v = Vector(road(s, u, 0.004))
    phi = rand(0, tau)
    r = rand(0.007, 0.047)
    axis = Vector((cos(phi), sin(phi), 0)) * r
    cross = Vector((-sin(phi), cos(phi), 0)) * r * rand(0.11, 0.62)
    g.add(
        [v - axis, v + cross, v + axis, v - cross, v + Vector((0, 0, r * 0.29))],
        [(0, 1, 4), (1, 2, 4), (2, 3, 4), (0, 4, 3)],
        R.choice([sand, wood, reeds[5], iron, rock, gravel]),
    )
g.build("Shoulder • loose chippings and leaf litter")

# Distance haze for the secondary meshes. Calculated by surface distance in lieu of a volume.
for m in [
    plaster,
    roofing,
    glimmer,
    wood,
    canvas,
    navy,
    coal,
    moss,
    iron,
    rock,
    gravel,
    teal,
    cream,
    scarlet,
    glass,
    white,
    amber,
    tail,
    beam,
] + needles:
    n = m.node_tree.nodes
    sense = node(m, "CameraData", -560, -748)
    haze = node(m, "MapRange", 45, -430)
    haze.interpolation_type = "SMOOTHERSTEP"
    haze.inputs["From Min"].default_value = 9
    haze.inputs["From Max"].default_value = 227
    haze.inputs["To Min"].default_value = 0
    haze.inputs["To Max"].default_value = 0.57
    connect(m, sense.outputs["View Distance"], haze.inputs[0])
    bsdf = bs(m)
    skyglow = node(m, "Emission", 215, -350)
    skyglow.inputs[0].default_value = (0.445, 0.361, 0.32, 1)
    x = node(m, "MixShader", 497, 45)
    connect(m, haze.outputs[0], x.inputs[0])
    connect(m, bsdf.outputs[0], x.inputs[1])
    connect(m, skyglow.outputs[0], x.inputs[2])
    output = next(v for v in n if v.type == "OUTPUT_MATERIAL")
    output.location = (715, 50)
    connect(m, x.outputs[0], output.inputs[0])
    m.cycles.emission_sampling = "NONE"

# Gentle bloom for the actual hot highlights only, with no hidden scene layers.
sc.use_nodes = True
tree = sc.node_tree
tree.nodes.clear()
render_node = tree.nodes.new("CompositorNodeRLayers")
render_node.location = (-450, 0)
output = tree.nodes.new("CompositorNodeComposite")
output.location = (235, 0)
glare = tree.nodes.new("CompositorNodeGlare")
glare.location = (-148, 0)
glare.glare_type = "FOG_GLOW"
glare.quality = "HIGH"
glare.inputs["Threshold"].default_value = 1.65
glare.inputs["Size"].default_value = 0.34
glare.inputs["Strength"].default_value = 0.13
glare.inputs["Clamp"].default_value = True
glare.inputs["Maximum"].default_value = 9
tree.links.new(render_node.outputs["Image"], glare.inputs["Image"])
tree.links.new(glare.outputs["Image"], output.inputs["Image"])

# Keep frequently moved pieces separate, with one common transform for the hero car.
for ob in sc.objects:
    if ob.type == "LIGHT" and ob.name.startswith("Dipped beam"):
        ob.parent = root
for screen in bpy.data.screens:
    for a in screen.areas:
        for area in a.spaces:
            if area.type == "FILE_BROWSER" and area.params:
                area.params.directory = b"/" * 512
                area.params.directory = b"//"
            if area.type == "VIEW_3D" and screen == bpy.context.screen:
                area.overlay.show_overlays = False
                area.clip_end = 5500
                area.clip_start = 0.045
                area.shading.color_type = "MATERIAL"
                area.shading.type = "SOLID"
                area.shading.light = "STUDIO"
                area.shading.studio_light = "paint.sl"
                area.region_3d.view_perspective = "CAMERA"
                area.region_3d.view_camera_zoom = 12.8
                area.region_3d.view_distance = 7.68
                area.region_3d.view_location = (0.14, 0.13, 1)
                area.region_3d.view_rotation = sc.camera.rotation_euler.to_quaternion()
                area.camera = sc.camera
sc["Edition"] = "Alpine road"
sc["Scene"] = "Alpine lake road • sunset"
sc["Vehicle control"] = "MOVE   /   W124"
sc["Building blocks"] = (
    "Indexed terrain, 3 vegetation detail levels, linked plant and rock meshes, batched roadside geometry"
)
sc["Assets"] = (
    "CC0 • Poly Haven • asphalt_02, gravel_road, rock_face_03, fir_tree_01 maps, qwantani_sunset_puresky"
)
sc["Wheelbase (m)"] = 2.80
sc["Colour"] = "Nautical Blue • mushroom leather"
# Keep a small in-file list of sources for reuse.
notes = bpy.data.texts.new("Scene guide")
notes.write("""300 E   /   ALPINE ROAD

The active camera frames the lakeside pull-off. Use the other cameras for the bend and a wider view of the set.
Move the W124 with the empty named MOVE   /   W124. The wheels and headlights follow it. The two traffic vehicles have their own transforms.
The road is a finite photographic set. The mountains use baked vertex colours with distance haze, and the verge uses linked vegetation with three fir mesh detail levels.
All required textures are embedded in the scene.

Poly Haven   /   CC0
https://polyhaven.com/a/asphalt_02
https://polyhaven.com/a/gravel_road
https://polyhaven.com/a/rock_face_03
https://polyhaven.com/a/fir_tree_01
https://polyhaven.com/a/qwantani_sunset_puresky
""")
for im in bpy.data.images:
    if im.source == "FILE":
        assert im.packed_file, im.name
        im.filepath_raw = "//textures/" + im.name
        for pack in im.packed_files:
            pack.filepath = im.filepath
bpy.context.view_layer.update()
target = base
for i in range(1, 10000):
    if not target.exists():
        break
    target = base.with_name(base.stem + f"_{i:03d}.blend")
if target.exists():
    raise FileExistsError(target)
sc.render.filepath = "//" + target.stem + "_4K.png"
print(
    "Project",
    target.name,
    "Objects",
    len(sc.objects),
    "Images",
    len([a for a in bpy.data.images if a.packed_file]),
    flush=True,
)
bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=False)
