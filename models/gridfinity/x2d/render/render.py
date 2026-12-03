"""Preview renders of the X2D Gridfinity bins.

    /opt/homebrew/bin/blender -b -P render/render.py -- [--samples N]

Writes render/hotend-and-sock-bins.webp (loaded, 3/4), render/empty.webp (3/4, no parts),
render/top.webp (orthographic, loaded).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")
REF = os.path.join(OUT, "ref")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 96
S = 0.001  # mm -> m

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
    scene.cycles.kernel_optimization_level = "OFF"  # lynx lesson: re-specialisation segfaulted
except Exception as e:  # CPU fallback is fine for previews
    print("GPU setup skipped:", e)
scene.render.resolution_x, scene.render.resolution_y = (900, 550) if "--preview" in argv else (1800, 1100)
scene.render.image_settings.file_format = "WEBP"  # small enough to keep in git
scene.render.image_settings.quality = 82
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"


def mat(name, color, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    return m


M_PLA = mat("pla", (0.80, 0.80, 0.78), 0.55)  # off-white PLA
M_PLA2 = mat("pla_sock", (0.20, 0.42, 0.62), 0.55)  # blue so the two bins read apart
M_HS = mat("anodised", (0.025, 0.025, 0.028), 0.38, 0.6)
M_STEEL = mat("steel", (0.78, 0.78, 0.80), 0.22, 1.0)
M_SOCK = mat("silicone", (0.03, 0.03, 0.03), 0.7, 0.0, 0.1)
M_TABLE = mat("table", (0.42, 0.40, 0.37), 0.8)


def load(path, material, offset=(0, 0, 0), name=None):
    bpy.ops.wm.stl_import(filepath=path, global_scale=S)
    ob = bpy.context.selected_objects[0]
    ob.location = Vector(offset) * S
    ob.data.materials.append(material)
    if name:
        ob.name = name
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    return ob


SOCK_DY = -52.0  # sock bin sits in front of the hotend bin
bins = [load(os.path.join(OUT, "x2d-hotend-bin-2x1x3u.stl"), M_PLA, name="hotend_bin"),
        load(os.path.join(OUT, "x2d-sock-bin-2x1x3u.stl"), M_PLA2, (0, SOCK_DY, 0), name="sock_bin")]
parts = []
for side in "AB":
    for part, m in (("heatsink", M_HS), ("stub", M_HS), ("neck", M_STEEL), ("sleeve", M_STEEL), ("tip", M_STEEL)):
        parts.append(load(os.path.join(REF, f"hotend{side}_{part}.stl"), m))
for i in range(3):
    parts.append(load(os.path.join(REF, f"sock{i}.stl"), M_SOCK, (0, SOCK_DY, 0)))

# table
bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0.04, 0.0, 0))
bpy.context.object.data.materials.append(M_TABLE)

# world + lights
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.78, 0.82, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25


def area(loc, rot, energy, size):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot)
    lt = bpy.context.object.data
    lt.energy, lt.size = energy, size


area((0.10, -0.20, 0.30), (math.radians(40), 0, math.radians(20)), 7, 0.25)
area((-0.15, 0.10, 0.20), (math.radians(-30), math.radians(-40), 0), 2.5, 0.3)
area((0.04, 0.0, 0.40), (0, 0, 0), 3, 0.4)

centre = Vector((41.75, (SOCK_DY + 41.5) / 2, 10)) * S


def camera(loc, ortho=None, lens=70):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    d = centre - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.lens = lens
    scene.camera = cam
    return cam


def shoot(path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("wrote", path)


camera(Vector((0.20, -0.29, 0.27)), lens=68)
shoot(os.path.join(HERE, "hotend-and-sock-bins.webp"))
for p in parts:
    p.hide_render = True
shoot(os.path.join(HERE, "empty.webp"))
for p in parts:
    p.hide_render = False
cam = camera(centre + Vector((0, 0, 0.3)), ortho=0.175)
cam.rotation_euler = (0, 0, 0)
shoot(os.path.join(HERE, "top.webp"))
