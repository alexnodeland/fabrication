# A render script, piece by piece

Adapted from pcie-box's `render/render.py`, which ran on Blender 5.2.2 (Homebrew, `/opt/homebrew/bin/blender`). Two
things differ from it: the Metal kernel setting goes on the Cycles add-on's preferences (lynx's form, guarded), and
the script refuses to run without its meshes. This recipe as a whole has not been run; the pieces have.

Run:

```sh
/opt/homebrew/bin/blender -b --python-exit-code 1 -P render/render.py -- --samples 96
/opt/homebrew/bin/blender -b --python-exit-code 1 -P render/render.py -- --preview
```

## Setup

```python
import math, os, sys
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "..", "out", "ref")                # the build's render meshes
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 96
PREVIEW = "--preview" in argv
S = 0.001                                                   # mm -> m

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 24 if PREVIEW else SAMPLES
scene.cycles.use_denoising = True
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception as e:                                      # CPU is fine for previews
    print("GPU setup skipped:", e)
if hasattr(prefs, "kernel_optimization_level"):             # NOT scene.cycles: no such attribute there on 5.2.2
    prefs.kernel_optimization_level = "OFF"                 # background Metal kernel compiles crashed Blender mid-render
print("metal kernel optimisation:", getattr(prefs, "kernel_optimization_level", "not available"))
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.0                          # lower (-0.9 to -1.3) when light parts wash out


def res(w, h):
    k = 0.5 if PREVIEW else 1.0
    scene.render.resolution_x, scene.render.resolution_y = int(w * k), int(h * k)
```

## Materials and meshes

```python
def mat(name, color, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True                                      # Blender 5 warns this goes away in 6.0; still needed
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m

M_BASE = mat("pla_base", (0.05, 0.05, 0.055), 0.55)        # black PLA
M_COVER = mat("pla_cover", (0.30, 0.42, 0.55), 0.55)       # slate blue
M_CLASP = mat("pla_clasp", (0.85, 0.55, 0.12), 0.5)        # amber: reads apart from blue for every viewer
M_STEEL = mat("steel", (0.78, 0.78, 0.80), 0.25, 1.0)
M_PCB = mat("pcb", (0.04, 0.22, 0.12), 0.45)               # dummy contents
M_TABLE = mat("table", (0.42, 0.40, 0.37), 0.8)


def load(name, material, offset=(0, 0, 0)):
    path = os.path.join(REF, name + ".stl")
    if not os.path.exists(path):
        raise SystemExit(f"missing {path}: run the build first")
    bpy.ops.wm.stl_import(filepath=path, global_scale=S)
    ob = bpy.context.selected_objects[0]
    ob.location = Vector(offset) * S
    ob.data.materials.append(material)
    ob.name = name
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    return ob


# the meshes the build wrote into out/ref/, assembled
base = load("base", M_BASE)
cover = load("cover", M_COVER)
clasps = [load(f"clasp{i}", M_CLASP) for i in range(2)]
hinge_pins = [load(f"hingepin{i}", M_STEEL) for i in range(2)]
catch_pins = [load(f"catchpin{i}", M_STEEL) for i in range(2)]
cards = [load(f"card{k}_{part}", M_PCB if part == "pcb" else M_STEEL) for k in range(6) for part in ("pcb", "bracket")]
```

## Table, world, lights

```python
bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0.07, 0.09, 0))
bpy.context.object.data.materials.append(M_TABLE)

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.78, 0.82, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.15


def area(loc, rot, energy, size):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot)
    lt = bpy.context.object.data
    lt.energy, lt.size = energy, size

area((0.45, -0.35, 0.60), (math.radians(40), 0, math.radians(40)), 18, 0.6)    # key
area((-0.40, 0.10, 0.45), (math.radians(-30), math.radians(-45), 0), 6, 0.7)  # fill
area((0.07, 0.09, 0.90), (0, 0, 0), 9, 0.9)                                    # top
```

That's for a 150 × 200 × 150 mm box. gridfinity-x2d, about 85 × 95 mm, used 7, 2.5 and 3 W at 0.2 to 0.4 m and a
world strength of 0.25. Scale the energy with the scene's size.

## Camera and shots

```python
def camera(loc, target, lens=55, ortho=None):
    for ob in [o for o in scene.objects if o.type == "CAMERA"]:
        bpy.data.objects.remove(ob)
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type, cam.data.ortho_scale = "ORTHO", ortho
    else:
        cam.data.lens = lens
    scene.camera = cam


def shoot(name):
    scene.render.filepath = os.path.join(HERE, name)
    bpy.ops.render.render(write_still=True)
    print("wrote", scene.render.filepath)


C = Vector((0.074, 0.091, 0.0))                             # the object's centre on the table, in metres

# 1. hero, 3/4 from above, closed
for c in cards:
    c.hide_render = True
res(1600, 1200)
camera(C + Vector((0.42, -0.50, 0.38)), C + Vector((0, 0, 0.06)), lens=50)
shoot("closed.png")

# 2. open: lift what comes off together, show the contents
for c in cards:
    c.hide_render = False
on_cover = [cover] + clasps + hinge_pins                    # these lift off together
for ob in on_cover:
    ob.location = Vector((0, 0, 0.150))
res(1400, 1600)
camera(C + Vector((0.50, -0.62, 0.42)), C + Vector((0, 0, 0.13)), lens=45)
shoot("open.png")

# 3. section: meshes cut in the build (sec_*.stl), seen square-on, orthographic
for ob in list(scene.objects):
    if ob.type == "MESH" and ob.name != "Plane":
        ob.hide_render = True
for n, m in (("sec_base", M_BASE), ("sec_cover", M_COVER), ("sec_clasp", M_CLASP),
             ("sec_hingepin", M_STEEL), ("sec_catchpin", M_STEEL)):
    load(n, m)
res(1100, 1500)
camera(Vector((0.40, 0.006, 0.042)), Vector((0.0, 0.006, 0.042)), ortho=0.090)
shoot("clasp.png")
```

The section's camera looks along −X at the cut plane; `ortho_scale` is the width of the view in metres (90 mm here,
for a clasp about 60 mm tall).

## Cutting the section in the build, not in Blender

```python
half = box(-1, -50, -1, XC, OUT_Y / 2, TOP_Z + 1)          # everything on one side of a plane through the clasp
for name, shp in (("base", base), ("cover", cover), ("clasp", clasp), ("hingepin", hinge_pin), ("catchpin", catch_pin)):
    mesh_of(shp.common(half), os.path.join(REFOUT, f"sec_{name}.stl"))
```

The cut is exact, with the same kernel as the checks, and Blender only has to show it.
