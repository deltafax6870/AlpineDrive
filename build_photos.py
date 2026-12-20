"""Create the Aemeath lakeside photo set with Blender 4.5.
Run in background, passing the source FBX folder after --.
The input road project is left in place. No external scripts are used by the saved scene.
"""

import bpy, sys
from pathlib import Path
from mathutils import Matrix, Vector, Quaternion
from math import radians

if not bpy.app.background:
    raise RuntimeError("Build in a fresh background Blender process.")
out = Path(__file__).resolve().parent
src = Path(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.open_mainfile(filepath=str(out / "W124_Alpine_Road.blend"), load_ui=False, use_scripts=False)
bpy.context.preferences.filepaths.save_version = 0
sc = bpy.context.scene
sc.name = "01   /   Lakeside"
new = bpy.data.collections.new("08   Aemeath   /   posed FBX")
sc.collection.children.link(new)
bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[
    new.name
]
bpy.ops.import_scene.fbx(
    filepath=str(src / "Aemeath.fbx"),
    use_image_search=False,
    use_anim=False,
    automatic_bone_orientation=False,
)


def bs(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def add(m, t, x, y):
    q = m.node_tree.nodes.new("ShaderNode" + t)
    q.location = x, y
    return q


def pic(f):
    im = bpy.data.images.load(str(f))
    im.alpha_mode = "CHANNEL_PACKED"
    im.pack()
    im.filepath_raw = "//textures/" + f.name
    for p in im.packed_files:
        p.filepath = im.filepath_raw
    return im


model = next(o for o in sc.objects if o.type == "MESH" and "Aimisi" in o.name)
arm = model.find_armature()
arm.show_in_front = False
model.data.uv_layers.active = model.data.uv_layers[0]
model.data.uv_layers.active.active_render = True
for m in model.data.materials:
    suffix = m.name.split("10011")[-1]
    m.use_nodes = True
    c = m.node_tree.links.new
    p = bs(m)
    p.location = (30, 110)
    im = pic(src / "Textures" / ("T_R2T1AimisiMd10011" + suffix + "_D.png"))
    tex = add(m, "TexImage", -690, 240)
    tex.image = im

    skin = suffix == "Face"
    hair = suffix in ["Hair", "Bangs"]
    cloth = suffix in ["Up01", "Down01", "Item"]
    p.inputs["Metallic"].default_value = 0.115 if cloth else 0
    p.inputs["Roughness"].default_value = 0.57 if skin else 0.433 if hair else 0.385
    p.inputs["Specular IOR Level"].default_value = 0.1 if skin else 0.19 if hair else 0.28
    p.inputs["Emission Strength"].default_value = (
        0.455
        if skin
        else 0.26
        if hair
        else 0.799
        if suffix == "Eye"
        else 1.19
        if suffix == "Fx01"
        else 0.148
    )
    grade = add(m, "HueSaturation", -369, 211)
    grade.inputs["Saturation"].default_value = 1.232 if hair else 1.113 if skin else 1.065
    grade.inputs["Value"].default_value = (
        0.783 if hair else 0.866 if skin else 1 if suffix == "Eye" else 0.902
    )
    c(tex.outputs[0], grade.inputs["Color"])
    c(grade.outputs[0], p.inputs[0])
    c(grade.outputs[0], p.inputs["Emission Color"])
    m.cycles.emission_sampling = "NONE"
    m.diffuse_color = (
        *(
            {
                "Face": (0.973, 0.618, 0.497),
                "Up01": (0.838, 0.89, 0.927),
                "Down01": (0.066, 0.14, 0.276),
                "Eye": (0.261, 0.097, 0.032),
                "Hair": (0.871, 0.247, 0.398),
                "Bangs": (0.87, 0.247, 0.392),
                "Item": (0.59, 0.817, 0.947),
                "Fx01": (0.19, 0.88, 1),
            }[suffix]
        ),
        1,
    )
    if suffix == "Fx01":
        c(tex.outputs[1], p.inputs["Alpha"])

arm.name = "Aemeath • pose"
model.name = "Aemeath • costume and hair"
arm.hide_set(True)
arm.hide_render = True
light_col = next(c for c in sc.collection.children if c.name.startswith("09"))


def aim(o, pos, target):
    light_col.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    o.hide_set(True)


def light(name, pos, target, rgb, intensity, size):
    d = bpy.data.lights.new(name, "AREA")
    d.shape = "DISK"
    d.size = size
    d.color = rgb
    d.energy = intensity
    o = bpy.data.objects.new(name, d)
    aim(o, pos, target)
    o.visible_glossy = False


light(
    "Portrait • soft return", (-2.52, -2.45, 2.193), (-1.54, -1.069, 1.23), (1, 0.891, 0.855), 16.5, 1.18
)
light(
    "Portrait • hair light", (-0.66, -0.629, 2.214), (-1.53, -1.052, 1.25), (1, 0.63, 0.403), 14, 0.837
)


def camera(name, pos, target, lens, stop, focus):
    d = bpy.data.cameras.new(name)
    d.lens = lens
    d.clip_end = 5500
    d.clip_start = 0.035
    d.passepartout_alpha = 1
    d.dof.use_dof = True
    d.dof.aperture_fstop = stop
    d.dof.aperture_blades = 9
    d.dof.focus_distance = (Vector(pos) - Vector(focus)).length
    o = bpy.data.objects.new(name, d)
    aim(o, pos, target)
    return o


eyes = (-1.623, -1.063, 1.405)
views = [
    (
        "01_Lakeside",
        (-5.78, -6.05, 1.657),
        (-0.178, -0.136, 0.899),
        44,
        5.9,
        (-1.27, -0.857, 1.253),
        2880,
        1620,
    ),
    ("02_Portrait", (-4.001, -3.646, 1.604), (-1.529, -1.018, 1.073), 103, 3.72, eyes, 1800, 2250),
    (
        "03_Last_Light",
        (-6.84, -2.661, 1.242),
        (-1.133, -0.273, 0.866),
        55,
        4.37,
        (-1.738, -0.962, 1.269),
        2400,
        1600,
    ),
]
cams = [camera(*v[:6]) for v in views]

# Give the shoes a clear stand on the tarmac inside the recessed bay.
strip = bpy.data.objects.get("Paint • centre dashes, edge lines and pull-off")
for v in strip.data.vertices:
    x, y, z = v.co
    if -1.41 < y < -1.251 and -9 < x < 7:
        v.co.y -= 0.282 * max(0, min(1, (x + 8) / 3, (6 - x) / 3))
strip.data.update()


def pose_still(shot):
    def rx(a):
        return Quaternion((1, 0, 0), radians(a))

    def ry(a):
        return Quaternion((0, 1, 0), radians(a))

    def rz(a):
        return Quaternion((0, 0, 1), radians(a))

    def tr(x, y, z):
        return rz(z) @ ry(y) @ rx(x)

    bones = arm.pose.bones

    def full(n):
        return n if n in bones else "Bip001" + n

    def pose(n):
        return bones[full(n)]

    def update():
        bpy.context.view_layer.update()

    def original(n):
        return pose(n).bone.head_local * 0.01

    def pt(n):
        return arm.matrix_world @ pose(n).head

    def delta(n):
        b = pose(n)
        return (b.matrix.to_quaternion() @ b.bone.matrix_local.to_quaternion().inverted()).normalized()

    def setq(n, q, refresh=True):
        b = pose(n)
        parent = delta(b.parent.name) if b.parent else Quaternion()
        basis = b.bone.matrix_local.to_quaternion()
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (basis.inverted() @ parent.inverted() @ q @ basis).normalized()
        if refresh:
            update()

    def two(n, j, k, target, pole):
        a = pt(n)
        orig1 = original(j) - original(n)
        orig2 = original(k) - original(j)
        L = orig1.length
        K = orig2.length
        u = Vector(target) - a
        d = min(L + K - 0.0004, u.length)
        axis = u.normalized()
        t = (L * L - K * K + d * d) / (2 * d)
        elbow = (Vector(pole) - axis * axis.dot(Vector(pole))).normalized()
        mid = a + t * axis + elbow * max(0, L * L - t * t) ** 0.5
        end = a + d * axis
        rot = delta(n)
        q1 = (rot @ orig1).rotation_difference((mid - a).normalized()) @ rot
        q2 = (q1 @ orig2).rotation_difference((end - mid).normalized()) @ q1
        setq(n, q1)
        setq(j, q2)
        return q1, q2

    def frame(direction, index):
        x = direction.normalized()
        z = x.cross(index).normalized()
        return Matrix((x, z.cross(x), z)).transposed().to_quaternion()

    def palm(side, direction, normal):
        n = side + "Hand"
        f = side + "Finger"
        # Keep the thumb and index on the anatomical radial side of the palm.
        src = original(f + "2") - original(n)
        width = original(f + "1") - original(f + "4")
        u = Vector(direction).normalized()
        normal = Vector(normal).normalized()
        v = normal.cross(u).normalized() * (1 if side == "L" else -1)
        q = frame(u, v) @ frame(src, width).inverted()
        setq(n, q)
        return q, u, v, u.cross(v).normalized() * (1 if side == "L" else -1)

    def fingers(side, rot, u, v, n, kind):
        def curl(i, j, bend, spread=0):
            name = side + "Finger" + str(i) + ("" if j == 0 else str(j))
            base = delta(pose(name).parent.name)
            q = Quaternion(u.cross(n), radians(bend)) @ Quaternion(u.cross(v), radians(spread))
            setq(name, q @ base)

        for i in [1, 2, 3, 4]:
            if kind == "v":
                bends = {1: (-9, 0, 0), 2: (-6, -9, -9), 3: (57, 70, 42), 4: (64, 74, 47)}[i]
                spread = [0, 8, -11, -4, -5][i]
            elif kind == "rest":
                bends = [1, 0, -3] if i == 1 else ([-1, -11, -9] if i == 2 else [-3, -13, -10])
                spread = [0, 1, -3, -4, -7][i]
            else:
                bends = [11, 13, 7]
                spread = 0
            for j, amount in enumerate(bends):
                curl(i, j, amount, spread if j == 0 else 0)
        if kind == "v":
            curl(0, 0, 21, -21)
            curl(0, 1, 24, -24)
            curl(0, 2, 14, -13)
        elif kind == "rest":
            curl(0, 0, -11, 16)

    # Pose in metres about the character's hip.
    hip = Vector((-1.55, -1.077, 0.844))
    arm.location = hip - original("Pelvis")
    yaw = -52
    yawq = rz(yaw)
    update()
    setq("Pelvis", tr(1, 3, yaw))
    setq("Spine", tr(1, -5, yaw))
    setq("Spine1", tr(-1, -10, yaw + 3))
    setq("Spine2", tr(-2, -12, yaw + 7))
    setq("Neck", tr(-1, -7, -43))
    setq("Head", [tr(-5, -6, -39), tr(-2, 8, -43), tr(-3, -5, -63)][shot - 1])
    # Wind in long hair, shifting it along the wing.
    setq("Bone_Hair101_M", tr(-7, -18, -63))
    setq("Bone_Hair102_M", tr(-14, -27, -71))
    setq("Bone_Hair104_M", tr(-17, -30, -75))
    for b in [
        "Bone_Piao151_L",
        "Bone_Piao151_R",
        "Bone_Skirt041_M",
        "Bone_Skirt031_R",
        "Bone_Skirt031_L",
    ]:
        setq(b, rz(-18) @ tr(-5, -12, yaw))
    for side, ox, oy, ang in [("L", 0.147, -0.145, 13), ("R", 0.009, -0.127, -8)]:
        q1, q2 = two(
            side + "Thigh",
            side + "Calf",
            side + "Foot",
            Vector((hip.x, hip.y, 0.1084)) + yawq @ Vector((ox, oy, 0)),
            yawq @ Vector((0.14 if side == "L" else -0.02, -1, 0.05)),
        )
        setq(side + "Foot", rz(yaw + ang))
    q1, q2 = two("RUpperArm", "RForearm", "RHand", (-1.72, -0.782, 0.84742), (0.297, 0.84, 0.12))
    r, du, dv, dn = palm("R", (-0.92, 0.369, -0.015), (0.094, 0.172, -1))
    fingers("R", r, du, dv, dn, "rest")
    if shot == 1:
        q1, q2 = two(
            "LUpperArm",
            "LForearm",
            "LHand",
            pt("Head") + rz(-40) @ Vector((0.178, -0.116, -0.083)),
            rz(-40) @ Vector((0.39, -0.18, -1)),
        )
        l, du, dv, dn = palm(
            "L", rz(-40) @ Vector((0.292, -0.06, 0.96)), rz(-40) @ Vector((0.01, -1, -0.1))
        )
        fingers("L", l, du, dv, dn, "v")
    elif shot == 2:
        # A small wave alongside the cheek.
        q1, q2 = two(
            "LUpperArm",
            "LForearm",
            "LHand",
            pt("Head") + rz(-44) @ Vector((0.184, -0.119, -0.079)),
            rz(-44) @ Vector((0.516, -0.39, -0.974)),
        )
        l, du, dv, dn = palm(
            "L", rz(-44) @ Vector((0.429, 0.025, 0.88)), rz(-47) @ Vector((0.012, -1, -0.06))
        )
        # Fan the thumb out across the image plane.
        old = original("LFinger01") - original("LFinger0")
        target = (0.87 * dv + 0.36 * du + 0.31 * dn).normalized()
        thumb = (l @ old).rotation_difference(target) @ l
        setq("LFinger0", thumb)
        old = original("LFinger02") - original("LFinger01")
        target = (0.814 * dv + 0.485 * du + 0.259 * dn).normalized()
        setq("LFinger01", (thumb @ old).rotation_difference(target) @ thumb)
        for j, angle in enumerate([0, 11, 2, -8, -17]):
            if j > 0:
                n = "LFinger" + str(j)
                setq(
                    n,
                    Quaternion(du.cross(dv), radians(angle))
                    @ Quaternion(du.cross(dn), radians(-8))
                    @ delta(n),
                )
        for j in [2, 3, 4]:
            n = "LFinger" + str(j) + "1"
            setq(n, Quaternion(du.cross(dn), radians(-11)) @ delta(n))
    else:
        # The far hand rests by the hip.
        q1, q2 = two(
            "LUpperArm",
            "LForearm",
            "LHand",
            hip + rz(-52) @ Vector((0.147, -0.062, 0.159)),
            rz(-52) @ Vector((1, 0.07, -0.33)),
        )
        l, du, dv, dn = palm(
            "L", rz(-52) @ Vector((-0.457, -0.4, -0.862)), rz(-52) @ Vector((-1, 0.76, 0.09))
        )
        fingers("L", l, du, dv, dn, "soft")
    # A small change in gaze and expression for each photograph.
    expr = [
        {
            "B_Happy": 0.21,
            "M_Smile_R": 0.32,
            "M_Smile_L": 0.29,
            "M_OpenSmall": 0.18,
            "B_Up_Add": 0.09,
            "E_Stare": 0.125,
        },
        {
            "B_Cheerful": 0.24,
            "E_Smile_L": 1.0,
            "M_Smile_R": 0.64,
            "M_Smile_L": 0.54,
            "M_OpenSmall": 0.56,
            "E_Stare": 0.097,
        },
        {
            "B_Happy": 0.13,
            "M_Smile_R": 0.18,
            "M_Smile_L": 0.08,
            "B_Up_Add": 0.16,
            "E_Stare": 0.14,
            "Pupil_R": 0.22,
        },
    ][shot - 1]
    for k in model.data.shape_keys.key_blocks:
        if k.name in [
            "B_Happy",
            "M_Smile_R",
            "M_Smile_L",
            "B_Up_Add",
            "E_Stare",
            "B_Cheerful",
            "E_Smile_L",
            "M_OpenSmall",
            "Pupil_R",
        ]:
            k.value = expr.get(k.name, 0.0)
            k.keyframe_insert(data_path="value", frame=shot)
    arm.hide_render = True
    update()
    setq("Bone_Piao221_R", tr(2, -6, -22))


for shot in range(1, 4):
    sc.frame_set(shot)
    for b in arm.pose.bones:
        if b.rotation_mode != "QUATERNION":
            b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
    bpy.context.view_layer.update()
    pose_still(shot)
    for bone in arm.pose.bones:
        if bone.name.startswith(("Bip001", "Bone_Hair", "Bone_Piao", "Bone_Skirt", "Bone_Hand")):
            bone.keyframe_insert(data_path="rotation_quaternion", frame=shot)
    bpy.context.view_layer.update()
sc.frame_start = 1
sc.frame_end = 3
sc.frame_set(1)
sc.camera = cams[0]
sc.cycles.use_denoising = True
sc.cycles.denoising_quality = "HIGH"
sc.cycles.denoising_prefilter = "FAST"
sc.cycles.samples = 24
sc.cycles.adaptive_min_samples = 4
sc.cycles.adaptive_threshold = 0.063
sc.render.resolution_percentage = 100


def settings(scene, i):
    scene.frame_set(i)
    scene.camera = cams[i - 1]
    scene.render.resolution_x, scene.render.resolution_y = views[i - 1][-2:]
    scene.render.filepath = "//Aemeath_" + views[i - 1][0] + ".png"
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.camera = scene.camera
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 8


settings(sc, 1)


# Each named scene chooses its own still, camera and image dimensions.
# The rig and the road are shared between scenes to avoid copying their geometry.
for i, title in [(2, "02   /   Portrait"), (3, "03   /   Last light")]:
    alt = sc.copy()
    alt.name = title
    settings(alt, i)
    alt.frame_start = i
    alt.frame_end = i
    alt["Still"] = views[i - 1][0]
    for n in alt.node_tree.nodes:
        if n.type == "R_LAYERS":
            n.scene = alt
sc.frame_start = 1
sc.frame_end = 1
sc["Still"] = views[0][0]
settings(sc, 1)
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == "FILE_BROWSER" and space.params:
                space.params.directory = b"/" * 512
                space.params.directory = b"//"
            if space.type == "VIEW_3D" and screen == bpy.context.screen:
                space.use_local_camera = False
                space.camera = sc.camera
                space.region_3d.view_perspective = "CAMERA"
                space.region_3d.view_camera_zoom = 23
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
                space.clip_start = 0.043
                space.clip_end = 5500
for im in bpy.data.images:
    if im.source == "FILE":
        assert im.packed_file, im.name
        im.filepath_raw = "//textures/" + im.name
        for pack in im.packed_files:
            pack.filepath = im.filepath_raw
for obj in bpy.context.selected_objects:
    obj.select_set(False)
guide = bpy.data.texts.new("Photo set")
guide.write("""AEMEATH   /   300 E

Pick a scene from the scene menu to switch between the three stills. Each scene has a preset camera, focus distance, pose frame and render size.
01   Lakeside     •   Peace sign by the front wing
02   Portrait     •   A wave and a wink
03   Last light   •   Looking down the bonnet

The rig keeps the FBX bones and facial shape keys. Reveal Aemeath • pose in the Outliner to edit it in Pose Mode. The pose frames are shared across scenes.
The original character asset and textures were supplied for this project. The lake and pass use the same packed materials as the road project. See Scene guide for the landscape credits.
""")
target = out / "Aemeath_W124.blend"
for i in range(1, 10000):
    if not target.exists():
        break
    target = out / f"Aemeath_W124_{i:03d}.blend"
if target.exists():
    raise FileExistsError(target)
bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=False)
