"""Preview renders of the electronics parts.

    /Applications/Blender.app/Contents/MacOS/Blender -b -P render/render.py -- [--preview] [--samples N]

Writes render/electronics.webp (every part built so far, laid out on a table, loaded with stand-ins of what it holds)
and closer views: render/resistors.webp, breadboards.webp, wires.webp and pinboard.webp. Needs out/ built first. A part whose STL isn't there
yet is left out.
"""

import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else (32 if "--preview" in argv else 96)
S = 0.001  # mm -> m
FLOOR_Z = 5.75  # the bins' pocket floor (lib/gridfinity.py)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception as e:  # CPU is fine for previews
    print("GPU setup skipped:", e)
scene.render.resolution_x, scene.render.resolution_y = (900, 600) if "--preview" in argv else (1800, 1200)
scene.render.image_settings.file_format = "WEBP"  # small enough to keep in git
scene.render.image_settings.quality = 82
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"


def mat(name, color, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    return m


# Grey parts, blue contents: a pair that stays apart for red-green colour blindness.
M_PART = mat("part", (0.62, 0.62, 0.60), 0.6)
M_THING = mat("thing", (0.16, 0.38, 0.62), 0.5)
M_TABLE = mat("table", (0.30, 0.29, 0.27), 0.85)


def load(name, at):
    path = os.path.join(OUT, name + ".stl")
    if not os.path.exists(path):
        return None
    bpy.ops.wm.stl_import(filepath=path, global_scale=S)
    ob = bpy.context.selected_objects[0]
    ob.location = Vector(at) * S
    ob.data.materials.append(M_PART)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    return ob


def block(size, at, material=M_THING):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(Vector(at) + Vector(size) / 2) * S)
    ob = bpy.context.object
    ob.scale = Vector(size) * S
    ob.data.materials.append(material)
    return ob


def rod(d, length, at):
    bpy.ops.mesh.primitive_cylinder_add(radius=d / 2 * S, depth=length * S, location=Vector(at) * S,
                                        rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(M_THING)


# The layout on the table, in mm: x across, y back.
RES4 = (0.0, 0.0, 0.0)
RES3 = (0.0, 100.0, 0.0)
BREAD = (190.0, 0.0, 0.0)
WIRES = (60.0, 210.0, 0.0)
PINS = (250.0, 30.0, 0.0)
loaded = []
if load("gridfinity-resistors-4x2x3u", RES4):
    # A few resistors lying in the first slots: body 2.5 x 6.5, leads straight (the build's stand-in).
    for k in range(0, 15, 2):
        cx = RES4[0] + 1.2 + 4.95 + k * (9.89 + 1.2)
        rod(0.6, 62.5, (cx, 1.5 + 31.25, FLOOR_Z + 1.25))
        rod(2.5, 6.5, (cx, 1.5 + 31.25, FLOOR_Z + 1.25))
    loaded.append("resistors")
load("gridfinity-resistors-3x2x3u", RES3)
report = os.path.join(OUT, "breadboards.json")
if load("gridfinity-breadboards-1x5x3u", BREAD) and os.path.exists(report):
    # A board standing in the middle of each of the build's slots: long ones from the front, short ones at the back.
    bb = json.load(open(report))["parts"]["gridfinity-breadboards-1x5x3u"]
    for x0, y0, x1, y1 in bb["long_slots"]:
        block((12.5, 165.1, 54.6), (BREAD[0] + (x0 + x1) / 2 - 6.25, BREAD[1] + (y0 + y1) / 2 - 82.55, FLOOR_Z))
    for x0, y0, x1, y1 in bb["short_slots"]:
        block((34.5, 12.5, 46.5), (BREAD[0] + (x0 + x1) / 2 - 17.25, BREAD[1] + (y0 + y1) / 2 - 6.25, FLOOR_Z))
    loaded.append("breadboards")

report = os.path.join(OUT, "wires.json")
if os.path.exists(report) and load("gridfinity-wires-10cm-3x2", WIRES):
    # Jumpers in every third gap, housing tip to housing tip, centred: the build's own gap positions and seat.
    parts = json.load(open(report))["parts"]
    w = parts["gridfinity-wires-10cm-3x2"]
    bare, seat, plug = w["bare_wire_mm"], w["seat_z_mm"], parts["design"]["housing_mm"][2]
    cx = WIRES[0] + w["outside_mm"][0] / 2
    for k, gy in enumerate(w["gap_y_mm"]):
        if k % 3:
            continue
        y, z = WIRES[1] + gy, seat + 0.6
        bpy.ops.mesh.primitive_cylinder_add(radius=0.6 * S, depth=bare * S, location=Vector((cx, y, z)) * S,
                                            rotation=(0, math.radians(90), 0))
        bpy.context.object.data.materials.append(M_THING)
        for sx in (-1, 1):
            hx = cx + sx * (bare / 2 + plug / 2)
            block((plug, 2.6, 2.6), (hx - plug / 2, y - 1.3, z - 1.3))
    loaded.append("wires")

report = os.path.join(OUT, "pinboard.json")
board = load("gridfinity-pinboard-2x2", PINS)
if board and os.path.exists(report):
    # Exported upside down (a half turn about x): turn it back, the way up it is used.
    p = json.load(open(report))["parts"]["gridfinity-pinboard-2x2"]
    bx, by, top = p["outside_mm"][1], p["outside_mm"][1], p["outside_mm"][2]
    board.rotation_euler = (math.radians(180), 0, 0)
    board.location = (Vector(PINS) + Vector((0, by, top))) * S
    slots = sorted(p["slot_list"])  # [x, y0, y1], strips along y
    xs = sorted({round(sl[0], 2) for sl in slots})
    # A DIP-14 across the IC channel of one strip pair: legs in the strips' inner holes, its body along x.
    pair = [sl for sl in slots if abs(sl[0] - xs[-1]) < 0.01]
    lo, hi = sorted(pair, key=lambda sl: sl[1])[:2]
    chan = (lo[2] + hi[1]) / 2
    x1 = xs[-1]
    block((7 * 2.54 + 0.6, 6.4, 3.4), (PINS[0] + x1 - 6 * 2.54 - 1.57, PINS[1] + chan - 3.2, top + 0.5))
    # Resistors lying on the plate, leads in strips four apart, every other row of holes.
    for k in range(3):
        y = PINS[1] + hi[1] + 1.27 + k * 2 * 2.54
        cx = PINS[0] + xs[0] + 5.08
        rod(2.5, 6.5, (cx, y, top + 1.25))
        bpy.context.object.rotation_euler = (0, math.radians(90), 0)
        rod(0.6, 10.16, (cx, y, top + 1.25))
        bpy.context.object.rotation_euler = (0, math.radians(90), 0)
    loaded.append("pinboard")

bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0.15, 0.10, 0))
table = bpy.context.object
table.data.materials.append(M_TABLE)

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.78, 0.82, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.2


def area(loc, rot, energy, size):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot)
    lt = bpy.context.object.data
    lt.energy, lt.size = energy, size


area((0.35, -0.25, 0.45), (math.radians(35), 0, math.radians(30)), 9, 0.5)
area((-0.20, 0.30, 0.35), (math.radians(-35), math.radians(-35), 0), 3, 0.6)
area((0.12, 0.10, 0.60), (0, 0, 0), 4, 0.8)


def camera(loc, look, lens=45):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.camera = cam


def shoot(name):
    scene.render.filepath = os.path.join(HERE, name)
    bpy.ops.render.render(write_still=True)
    print("wrote", scene.render.filepath)


camera(Vector((0.38, -0.34, 0.42)), Vector((165.0, 140.0, 10.0)) * S, lens=40)
shoot("electronics.webp")
if "resistors" in loaded:
    camera(Vector((0.17, -0.16, 0.17)), Vector((84.0, 42.0, 10.0)) * S, lens=45)
    shoot("resistors.webp")
if "wires" in loaded:
    camera(Vector((0.14, 0.10, 0.17)), Vector((122.0, 252.0, 10.0)) * S, lens=50)
    shoot("wires.webp")
if "pinboard" in loaded:
    camera(Vector((0.36, -0.05, 0.13)), Vector((292.0, 72.0, 10.0)) * S, lens=55)
    shoot("pinboard.webp")
if "breadboards" in loaded:
    camera(Vector((0.36, -0.12, 0.20)), Vector((211.0, 105.0, 30.0)) * S, lens=45)
    shoot("breadboards.webp")
