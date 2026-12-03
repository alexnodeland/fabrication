"""The website's pictures and 3D models, from the parts' STLs, in Blender.

    /Applications/Blender.app/Contents/MacOS/Blender -b -P site/render.py -- [--preview] [--only bin,pinboard]
        [--what views,drawer,glb] [--samples N]

One scene builder lays out each part with its stand-ins (what it holds, in blue) and its magnets, and both
photographs it and exports it, so the pictures and the 3D view can't disagree. It writes, all committed:

    site/img/<model>/<view>.webp    the views the catalog lists (34, top, under, lineup) at 1600 x 1200
    site/img/<model>/card.webp      the library card, the catalog's `card` view at 800 x 600
    site/img/drawer/<part>.webp     each part the landing page's drawer places, from straight above at true scale
                                    (DRAWER_PX pixels a millimetre, cropped to its footprint)
    site/glb/<part>.glb             one Draco-compressed glTF a size: the part as a mesh named after its STL, and
                                    nodes "contents" (stand-ins, meshes "contents-*") and "magnets" ("magnet-*")

The rules, the same for every model: grey parts and blue stand-ins (the catalog's [look]), on a transparent ground
with only their shadow on it; one light rig fixed against the 3/4 camera, the key high at its upper left, a little
behind, so every shadow falls down and to the right; the 3/4 view from AZ degrees round to the right of the front and
EL up, fitted to the part with MARGIN to spare; the top view orthographic, straight down; the underside the part
turned over on the ground, under the same camera and light. Parts exported upside down for printing (the pin board)
are shown the way up they are used.

Needs site/reports.json (the stand-ins' places come from the builds' reports) and the tracked STLs; no build first.
"""

import glob
import json
import math
import os
import sys

import bpy
import tomllib
from mathutils import Matrix, Vector

SITE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SITE)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = {a.lstrip("-"): (argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else True)
       for i, a in enumerate(argv) if a.startswith("--")}
PREVIEW = "preview" in opt
SAMPLES = int(opt.get("samples", 16 if PREVIEW else 128))
ONLY = set(opt["only"].split(",")) if "only" in opt else None
WHAT = set(opt.get("what", "views,drawer,glb").split(","))
VIEW_PX = (800, 600) if PREVIEW else (1600, 1200)
CARD_PX = (800, 600)
DRAWER_PX = 5.0  # pixels a millimetre: a 1x1 bin is 208 px across, the 6x5 tray 1258
AZ, EL, LENS, MARGIN = 26.0, 38.0, 60.0, 1.08
S = 0.001  # mm -> m
FLOOR_Z = 5.75  # the bins' pocket floor (lib/gridfinity.py FLOOR_Z)
MAG = (6.0, 2.0, 0.4)  # magnet diameter, thickness, and its seat over the foot's bottom (bins/build.py)
MAG_OFF, PITCH, CELL = 13.0, 42.0, 41.5

CAT = tomllib.loads(open(os.path.join(SITE, "catalog.toml"), encoding="utf-8").read())
REPORTS = json.load(open(os.path.join(SITE, "reports.json"), encoding="utf-8"))


def linear(hexcol):
    h = hexcol.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def material(name, hexcol, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*linear(hexcol), 1)
    b.inputs["Roughness"].default_value = rough
    return m


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global M_PART, M_THING
    M_PART = material("part", CAT["look"]["part"], 0.62)
    M_THING = material("contents", CAT["look"]["contents"], 0.45)


def empty(name):
    bpy.ops.object.empty_add()
    e = bpy.context.object
    e.name = name
    return e


def stl(rel, name, mat, parent=None):
    bpy.ops.wm.stl_import(filepath=os.path.join(ROOT, rel), global_scale=S)
    ob = bpy.context.selected_objects[0]
    ob.name = ob.data.name = name
    ob.data.materials.append(mat)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    if parent:
        ob.parent = parent
    return ob


def block(name, size, at, parent):
    """A box `size` mm with its low corner at `at`."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(Vector(at) + Vector(size) / 2) * S)
    ob = bpy.context.object
    ob.name = name
    ob.scale = Vector(size) * S
    bpy.ops.object.transform_apply(scale=True)
    ob.data.materials.append(M_THING)
    ob.parent = parent
    return ob


def rod(name, d, length, at, axis, parent, mat=None):
    """A cylinder `d` across and `length` long, centred at `at`, along x, y or z."""
    rot = {"x": (0, math.radians(90), 0), "y": (math.radians(90), 0, 0), "z": (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=d / 2 * S, depth=length * S, location=Vector(at) * S, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    bpy.ops.object.transform_apply(rotation=True)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    ob.data.materials.append(mat or M_THING)
    ob.parent = parent
    return ob


# --- what each part holds: stand-ins placed from its build's report --------------------------------------------------

def contents_bin(model, v, dims, holder):
    """The tray's sockets: a 3U bin in the back socket and a 1U bin in the front one (the middle shows its profile)."""
    if model["id"] != "tray-6x5":
        return
    sockets = sorted(dims["sockets"], key=lambda r: -r[1])  # back first
    seat = dims["bin_seat_mm"]
    for (x0, y0, x1, y1), rel in ((sockets[0], "models/gridfinity/bins/out/gridfinity-bin-1x1x3u-mag-fit0.05.stl"),
                                  (sockets[2], "models/gridfinity/bins/out/gridfinity-bin-1x1x1u-mag-fit0.05.stl")):
        ob = stl(rel, "contents-" + os.path.basename(rel)[:-4], M_THING, holder)
        ob.location = Vector((x0 + (x1 - x0 - CELL) / 2, y0 + (y1 - y0 - CELL) / 2, seat)) * S


def contents_resistors(v, dims, holder):
    """A few 1/4 W resistors side by side in every slot: body 2.5 x 6.5, leads 0.6 thick and straight, 62.5
    long (resistors.py's stand-in), the bodies staggered as they fall."""
    n, (w, length, _) = dims["slots"], dims["slot_mm"]
    X = dims["outside_mm"][0]
    x0 = (X - n * w - (n - 1) * 1.2) / 2
    y = 1.2 + length / 2
    across = max(2, int((w - 1.0) // 3.0))
    for k in range(n):
        cx = x0 + w / 2 + k * (w + 1.2)
        for j in range(across):
            x = cx + (j - (across - 1) / 2) * 3.0
            dy = (j % 3 - 1) * 9.0
            rod("contents-lead-%d-%d" % (k, j), 0.6, 62.5, (x, y, FLOOR_Z + 1.25), "y", holder)
            rod("contents-resistor-%d-%d" % (k, j), 2.5, 6.5, (x, y + dy, FLOOR_Z + 1.25), "y", holder)


def contents_breadboards(v, dims, holder):
    """A board standing in the middle of each slot: full-size ones down the long slots, minis across the short."""
    for k, (x0, y0, x1, y1) in enumerate(dims["long_slots"]):
        block("contents-board-%d" % k, (12.5, 165.1, 54.6), ((x0 + x1) / 2 - 6.25, (y0 + y1) / 2 - 82.55, FLOOR_Z), holder)
    for k, (x0, y0, x1, y1) in enumerate(dims["short_slots"]):
        block("contents-mini-%d" % k, (34.5, 12.5, 46.5), ((x0 + x1) / 2 - 17.25, (y0 + y1) / 2 - 6.25, FLOOR_Z), holder)


def contents_wires(v, dims, holder):
    """Jumpers in every third gap, plug tip to plug tip, centred: the build's own gap positions and seat."""
    bare, seat, plug = dims["bare_wire_mm"], dims["seat_z_mm"], dims["design"]["housing_mm"][2]
    cx = dims["outside_mm"][0] / 2
    for k, gy in enumerate(dims["gap_y_mm"]):
        if k % 3:
            continue
        z = seat + 0.6
        rod("contents-wire-%d" % k, 1.2, bare, (cx, gy, z), "x", holder)
        for sx in (-1, 1):
            hx = cx + sx * (bare / 2 + plug / 2)
            block("contents-plug-%d-%d" % (k, sx + 1), (plug, 2.6, 2.6), (hx - plug / 2, gy - 1.3, z - 1.3), holder)


def contents_pinboard(v, dims, holder):
    """A DIP-14 across one IC channel and three resistors standing on the plate (in use: the plate on top)."""
    top = dims["outside_mm"][2]
    slots = sorted(dims["slot_list"])  # [x, y0, y1]: strips along y, in the board's in-use frame
    xs = sorted({round(s[0], 2) for s in slots})
    pair = sorted([s for s in slots if abs(s[0] - xs[-1]) < 0.01], key=lambda s: s[1])[:2]
    lo, hi = pair
    chan = (lo[2] + hi[1]) / 2
    block("contents-dip14", (7 * 2.54 + 0.6, 6.4, 3.4), (xs[-1] - 6 * 2.54 - 1.57, chan - 3.2, top + 0.5), holder)
    for k in range(3):
        y = hi[1] + 1.27 + k * 2 * 2.54
        cx = xs[0] + 5.08
        rod("contents-resistor-%d" % k, 2.5, 6.5, (cx, y, top + 1.25), "x", holder)
        rod("contents-lead-%d" % k, 0.6, 10.16, (cx, y, top + 1.25), "x", holder)


def contents_refs(v, holder):
    for pattern in v.get("contents", []):
        for rel in sorted(glob.glob(os.path.join(ROOT, pattern))):
            stl(os.path.relpath(rel, ROOT), "contents-" + os.path.basename(rel)[:-4], M_THING, holder)


CONTENTS = {"resistors": contents_resistors, "breadboards": contents_breadboards, "wires": contents_wires,
            "pinboard": contents_pinboard}


def magnets(v, holder):
    """Four 6 x 2 mm magnets in the outer corner feet, seated at the holes' roofs (bins/build.py)."""
    nx, ny = v["params"]["NX"], v["params"]["NY"]
    xs = (CELL / 2 - MAG_OFF, (nx - 1) * PITCH + CELL / 2 + MAG_OFF)
    ys = (CELL / 2 - MAG_OFF, (ny - 1) * PITCH + CELL / 2 + MAG_OFF)
    d, t, seat = MAG
    for i, (x, y) in enumerate((x, y) for x in xs for y in ys):
        rod("magnet-%d" % (i + 1), d, t, (x, y, seat + t / 2), "z", holder)


def part(model, v, with_magnets=True):
    """The part, the way up it is used, with its stand-ins and magnets: {part, contents, magnets}."""
    stem = os.path.basename(v["stl"])[:-4]
    dims = REPORTS.get(stem, {}).get("dims", {})
    ob = stl(v["stl"], stem, M_PART)
    if v.get("upside_down"):  # exported as it prints: turn it back over about x, onto the ground
        X, Y, Z = ob.dimensions / S
        ob.rotation_euler = (math.pi, 0, 0)
        ob.location = Vector((0, Y, Z)) * S
        bpy.context.view_layer.update()
        bpy.ops.object.transform_apply(location=True, rotation=True)
    held = empty("contents")
    if model["id"] in CONTENTS:
        CONTENTS[model["id"]](v, dims, held)
    contents_bin(model, v, dims, held)
    contents_refs(v, held)
    mags = None
    feats = {f["id"] for f in model.get("features", [])}
    if with_magnets and "magnets" in feats:
        mags = empty("magnets")
        magnets(v, mags)
    if not held.children:
        bpy.data.objects.remove(held)
        held = None
    return {"part": ob, "contents": held, "magnets": mags}


# --- the light, the ground and the cameras ------------------------------------------------------------------------------

def horizontal(bearing):
    """A unit vector on the ground, `bearing` degrees round to the right of looking from the front (-y)."""
    a = math.radians(bearing)
    return Vector((math.sin(a), -math.cos(a), 0))


def view_dir(az=AZ, el=EL):
    """From the target toward the camera."""
    h = horizontal(az)
    return Vector((h.x * math.cos(math.radians(el)), h.y * math.cos(math.radians(el)), math.sin(math.radians(el))))


def stage():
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
    except Exception as e:  # CPU renders the same, slower
        print("GPU setup skipped:", e)
    scene.render.film_transparent = True
    # Standard, not AgX: a face in full light shows close to its hex, as three.js's neutral tone mapping shows it
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    img = scene.render.image_settings
    img.file_format, img.color_mode, img.quality = "WEBP", "RGBA", 86
    world = bpy.data.worlds.new("room")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.78, 0.80, 0.82, 1)
    bg.inputs["Strength"].default_value = 0.35
    # the rig, fixed against the 3/4 camera: the key high at its upper left, a little behind; a low fill from its
    # right; a rim from behind on the right (xiangqi's RIG, as suns so every scale is lit the same)
    cam_bearing = AZ
    for name, (bearing, el, strength, angle, shadow) in {
            "key": (cam_bearing - 140, 62, 2.3, 14, True), "fill": (cam_bearing + 52, 14, 0.5, 30, False),
            "rim": (cam_bearing + 150, 26, 0.9, 20, False)}.items():
        bpy.ops.object.light_add(type="SUN")
        sun = bpy.context.object
        sun.name = name
        d = horizontal(bearing) * math.cos(math.radians(el)) + Vector((0, 0, math.sin(math.radians(el))))
        sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sun.data.energy, sun.data.angle, sun.data.use_shadow = strength, math.radians(angle), shadow
    bpy.ops.mesh.primitive_plane_add(size=20.0)
    ground = bpy.context.object
    ground.name = "ground"
    ground.is_shadow_catcher = True
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    return scene


def corners(objs):
    pts = []
    for ob in objs:
        if ob.type != "MESH" or ob.hide_render:
            continue
        pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return pts


def aim(scene, objs, mode, px=VIEW_PX, footprint=None):
    """Set the camera: `34` perspective from AZ/EL, fitted with MARGIN; `top` orthographic straight down, fitted;
    `drawer` orthographic straight down over exactly `footprint` (x0, y0, x1, y1 mm)."""
    cam = scene.camera
    scene.render.resolution_x, scene.render.resolution_y = px
    pts = corners(objs)
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre = (lo + hi) / 2
    if mode == "34":
        cam.data.type, cam.data.lens = "PERSP", LENS
        cam.rotation_euler = (-view_dir()).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        coords = [c for p in pts for c in p]
        loc, _ = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), coords)
        back = view_dir()  # step back along the camera's own axis, so the fitted framing stays centred
        cam.location = Vector(loc) + back * ((Vector(loc) - centre).dot(back) * (MARGIN - 1))
    else:
        cam.data.type = "ORTHO"
        cam.rotation_euler = (0, 0, 0)
        if mode == "drawer":
            x0, y0, x1, y1 = footprint
            cam.data.ortho_scale = max(x1 - x0, y1 - y0) * S
            cam.location = Vector(((x0 + x1) / 2 * S, (y0 + y1) / 2 * S, hi.z + 0.2))
        else:
            w, h = hi.x - lo.x, hi.y - lo.y
            aspect = px[0] / px[1]
            cam.data.ortho_scale = max(w, h * aspect) * 1.08
            cam.location = Vector((centre.x, centre.y, hi.z + 0.2))
    cam.data.clip_start, cam.data.clip_end = 0.001, 5.0


def shoot(scene, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("wrote", os.path.relpath(path, ROOT), os.path.getsize(path) // 1024, "KB")


def shrink(src, dst, px):
    img = bpy.data.images.load(src)
    img.scale(*px)
    img.save(filepath=dst, quality=84)
    bpy.data.images.remove(img)
    print("wrote", os.path.relpath(dst, ROOT), os.path.getsize(dst) // 1024, "KB")


def hide(objs, on):
    for ob in objs:
        if ob:
            for o in [ob] + list(ob.children_recursive):
                o.hide_render = on


def turn_over(parts):
    """The part (and its magnets) turned over about x, resting on the ground; stand-ins left out."""
    hide([parts["contents"]], True)
    objs = [parts["part"]] + ([parts["magnets"]] if parts["magnets"] else [])
    pts = corners(objs + (list(parts["magnets"].children) if parts["magnets"] else []))
    cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    top = max(p.z for p in pts)
    flip = Matrix.Translation((0, cy, top)) @ Matrix.Rotation(math.pi, 4, "X") @ Matrix.Translation((0, -cy, 0))
    for ob in objs:
        ob.matrix_world = flip @ ob.matrix_world


def everything(parts):
    out = [parts["part"]]
    for k in ("contents", "magnets"):
        if parts[k]:
            out += list(parts[k].children)
    return out


# --- the jobs ------------------------------------------------------------------------------------------------------------

def variant(model, vid):
    return next(v for v in model["variants"] if v["id"] == vid)


def export_glb(model, v):
    reset()
    part(model, v)
    path = os.path.join(SITE, "glb", os.path.basename(v["stl"])[:-4] + ".glb")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=False, export_apply=True,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
                              export_yup=True, export_cameras=False, export_lights=False)
    print("wrote", os.path.relpath(path, ROOT), os.path.getsize(path) // 1024, "KB")


def views(model):
    out = os.path.join(SITE, "img", model["id"])
    wanted = {x["id"] for x in model["views"]}
    dv = variant(model, model["default"])
    if wanted & {"34", "top", "under"}:
        reset()
        parts = part(model, dv)
        scene = stage()
        hide([parts["magnets"]], True)
        if "34" in wanted:
            aim(scene, everything(parts), "34")
            shoot(scene, os.path.join(out, "34.webp"))
        if "top" in wanted:
            aim(scene, everything(parts), "top")
            shoot(scene, os.path.join(out, "top.webp"))
        if "under" in wanted:
            hide([parts["magnets"]], False)
            turn_over(parts)
            aim(scene, [o for o in everything(parts) if not o.hide_render], "34")
            shoot(scene, os.path.join(out, "under.webp"))
    if "lineup" in wanted:
        reset()
        # side by side, or one behind another (the catalog's `lineup = "y"`, for long parts), the first in front
        axis = 1 if model.get("lineup") == "y" else 0
        at, objs = 0.0, []
        for v in model["variants"]:
            parts = part(model, v, with_magnets=False)
            for ob in [parts["part"], parts["contents"]]:
                if ob:
                    ob.location[axis] += at * S
            objs += everything(parts)
            at += parts["part"].dimensions[axis] / S + 14.0
        scene = stage()
        aim(scene, objs, "34")
        shoot(scene, os.path.join(out, "lineup.webp"))
    card = model.get("card", "34")
    shrink(os.path.join(out, card + ".webp"), os.path.join(out, "card.webp"), CARD_PX)


def drawer(model, v):
    reset()
    parts = part(model, v, with_magnets=False)
    scene = stage()
    nx, ny = v["params"]["NX"], v["params"]["NY"]
    w, h = nx * PITCH - (PITCH - CELL), ny * PITCH - (PITCH - CELL)
    aim(scene, everything(parts), "drawer", (round(w * DRAWER_PX), round(h * DRAWER_PX)), (0, 0, w, h))
    shoot(scene, os.path.join(SITE, "img", "drawer", os.path.basename(v["stl"])[:-4] + ".webp"))


def main():
    models = [m for m in CAT["models"] if not ONLY or m["id"] in ONLY]
    for m in models:
        if "glb" in WHAT:
            for v in m["variants"]:
                export_glb(m, v)
        if "views" in WHAT:
            views(m)
    if "drawer" in WHAT:
        for place in [pl for c in CAT["collections"] if c.get("drawer") for pl in c["drawer"]["places"]]:
            mid, vid = place["variant"].split("/")
            if not ONLY or mid in ONLY:
                m = next(x for x in CAT["models"] if x["id"] == mid)
                drawer(m, variant(m, vid))


main()
