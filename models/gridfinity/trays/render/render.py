"""Preview renders of the 6x5 tray.

    /Applications/Blender.app/Contents/MacOS/Blender -b -P render/render.py -- [--preview] [--samples N]

Writes render/tray.webp (3/4, a 3U bin in the back socket and a 1U in the front one), render/front.webp (low at the
front: the scoops and the cut-down front), render/side.webp (the left wall from outside, low: the lattice up to the
lip and along the front chamfer), render/magnets.webp (the horseshoes in the magnet trays' floors),
render/underside.webp (the solid feet), render/stack.webp (a second tray lifted above the first, to show the 3U bin
standing under it) and render/top.webp (orthographic, the layout). Needs out/ built first
(build.py) and the bins' STLs in ../bins/out.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")
BINS = os.path.join(HERE, "..", "..", "bins", "out")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else (32 if "--preview" in argv else 96)
S = 0.001  # mm -> m
import json  # noqa: E402

DIMS = json.load(open(os.path.join(OUT, "report.json")))["dims"]  # where build.py put the sockets
BIN_SEAT, STACK_Z = DIMS["bin_seat_mm"], DIMS["stack_z_mm"]
SOCKETS = DIMS["sockets"]  # back to front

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
    scene.cycles.kernel_optimization_level = "OFF"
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


# A grey tray and blue bins: a pair that stays apart for red-green colour blindness.
M_TRAY = mat("tray", (0.62, 0.62, 0.60), 0.6)
M_BIN = mat("bin", (0.16, 0.38, 0.62), 0.55)
M_TABLE = mat("table", (0.30, 0.29, 0.27), 0.85)


def load(path, material, offset=(0, 0, 0)):
    bpy.ops.wm.stl_import(filepath=path, global_scale=S)
    ob = bpy.context.selected_objects[0]
    ob.location = Vector(offset) * S
    ob.data.materials.append(material)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    return ob


tray = load(os.path.join(OUT, "gridfinity-tray-6x5.stl"), M_TRAY)
bin3 = load(os.path.join(BINS, "gridfinity-bin-1x1x3u-mag-fit0.05.stl"), M_BIN,
            (SOCKETS[0][0] + 0.25, SOCKETS[0][1] + 0.25, BIN_SEAT))
bin1 = load(os.path.join(BINS, "gridfinity-bin-1x1x1u-mag-fit0.05.stl"), M_BIN,
            (SOCKETS[2][0] + 0.25, SOCKETS[2][1] + 0.25, BIN_SEAT))
upper = load(os.path.join(OUT, "gridfinity-tray-6x5.stl"), M_TRAY, (0, 0, STACK_Z + 45.0))
upper.hide_render = True

bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0.125, 0.105, 0))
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
    return bpy.context.object


area((0.35, -0.25, 0.45), (math.radians(35), 0, math.radians(30)), 9, 0.5)
area((-0.20, 0.30, 0.35), (math.radians(-35), math.radians(-35), 0), 3, 0.6)
area((0.125, 0.105, 0.60), (0, 0, 0), 4, 0.8)

centre = Vector((125.75, 104.75, 14)) * S


def camera(loc, look=centre, ortho=None, lens=50):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.lens = lens
    scene.camera = cam
    return cam


def shoot(name):
    scene.render.filepath = os.path.join(HERE, name)
    bpy.ops.render.render(write_still=True)
    print("wrote", scene.render.filepath)


camera(Vector((0.42, -0.30, 0.36)), lens=45)
shoot("tray.webp")
upper.hide_render = False
camera(Vector((0.48, -0.36, 0.30)), look=Vector((125.75, 104.75, 40)) * S, lens=40)
shoot("stack.webp")
upper.hide_render = True
# Low at the front: the cut-down front wall, its chamfers, and the scoops into the bay and the front magnet tray.
camera(Vector((0.33, -0.17, 0.09)), look=Vector((150.0, 40.0, 8.0)) * S, lens=40)
shoot("front.webp")
# The left wall from outside, low, the front to the right: the lattice from the dividers to just under the top, and
# along the front chamfer.
camera(Vector((-0.17, -0.05, 0.05)), look=Vector((0.0, 70.0, 20.0)) * S, lens=40)
shoot("side.webp")
# Close over the magnet trays: the horseshoes sunk in their floors.
camera(Vector((0.29, -0.06, 0.15)), look=Vector((227.5, 45.0, 6.0)) * S, lens=60)
shoot("magnets.webp")
bin1.hide_render = bin3.hide_render = True
cam = camera(centre + Vector((0, 0, 0.6)), ortho=0.34)
cam.rotation_euler = (0, 0, 0)
shoot("top.webp")
# From below, the table away and a light underneath: solid feet under every cell, and the magnet holes.
table.hide_render = True
area((0.125, 0.105, -0.45), (math.radians(180), 0, 0), 9, 0.8)
camera(Vector((0.40, -0.22, -0.30)), look=Vector((125.75, 104.75, 0.0)) * S, lens=45)
shoot("underside.webp")
