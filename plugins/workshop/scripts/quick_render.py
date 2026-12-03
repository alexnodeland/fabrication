"""Quick looks at STLs, rendered headless by Blender's Workbench engine in a few seconds: plain grey with cavity
shading and shadows, orthographic, so pockets, slots, ribs and lips read at a glance. For looking at someone else's
parts before measuring them (`measure_model.py extract`), or a quick check of your own. Finished renders of a design
are the render-and-review skill's.

    B="${CLAUDE_PLUGIN_ROOT}/scripts/quick_render.py"
    blender -b --python-exit-code 1 -P "$B" -- 00-part.stl 01-lid.stl          # iso and top of each
    blender -b --python-exit-code 1 -P "$B" -- 00-part.stl --views iso,under   # and from below
    blender -b --python-exit-code 1 -P "$B" -- 00-part.stl --close 20,10,40    # a 3/4 close-up, 40 mm across,
                                                                              # at x 20, y 10 from the min corner

Writes <part>-<view>.png beside each STL, or into --out; never into a git repository.
"""

import argparse
import sys
from pathlib import Path

# Where each view's camera looks from, relative to the part's centre.
VIEWS = {
    "iso": (0.9, -1.2, 1.1),
    "top": (0.0, -0.001, 1.0),
    "under": (0.7, -0.9, -1.0),
    "front": (0.0, -1.0, 0.001),
    "side": (1.0, 0.0, 0.001),
}
CLOSE_FROM = (0.8, -1.0, 1.2)
GREY = (0.8, 0.8, 0.78)


def git_root(path):
    p = Path(path).resolve()
    for d in (p, *p.parents):
        if (d / ".git").exists():
            return d
    return None


def size(text):
    try:
        w, h = (int(v) for v in text.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError("WIDTHxHEIGHT in pixels, such as 1000x700") from None
    return w, h


def views(text):
    names = [v for v in text.split(",") if v]
    bad = [v for v in names if v not in VIEWS]
    if bad or not names:
        raise argparse.ArgumentTypeError(f"views from {', '.join(VIEWS)}, separated by commas")
    return names


def close(text):
    try:
        x, y, w = (float(v) for v in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("X,Y,WIDTH in mm: the spot from the part's minimum corner, and how much "
                                         "of the part the picture spans") from None
    return x, y, w


def parse(argv):
    p = argparse.ArgumentParser(prog="quick_render.py", description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stl", nargs="+", metavar="FILE.stl")
    p.add_argument("--views", type=views, default=["iso", "top"], help=f"any of {', '.join(VIEWS)} (iso,top)")
    p.add_argument("--close", type=close, action="append", default=[], metavar="X,Y,WIDTH",
                   help="add a 3/4 close-up centred at X,Y (mm from the minimum corner), WIDTH mm across; repeatable")
    p.add_argument("--size", type=size, default=(1000, 700), metavar="WxH", help="pixels (1000x700)")
    p.add_argument("--out", help="the folder for the PNGs (default: beside each STL)")
    return p.parse_args(argv)


def outputs(args):
    """Each STL with the folder its PNGs go to; SystemExit if that is inside a git repository."""
    pairs = []
    for stl in args.stl:
        folder = Path(args.out) if args.out else Path(stl).resolve().parent
        root = git_root(folder)
        if root is not None:
            raise SystemExit(f"quick_render.py: {folder} is inside the git repository {root}; render into a scratch "
                             "folder instead (--out)")
        pairs.append((Path(stl), folder))
    return pairs


def render(args):
    import bpy
    from mathutils import Vector

    for stl, folder in outputs(args):
        folder.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_WORKBENCH"
        shading = sc.display.shading
        shading.light = "STUDIO"
        shading.show_cavity = True
        shading.cavity_type = "BOTH"
        shading.show_shadows = True
        shading.color_type = "SINGLE"
        shading.single_color = GREY
        sc.render.resolution_x, sc.render.resolution_y = args.size
        bpy.ops.wm.stl_import(filepath=str(stl), global_scale=0.001)  # mm to Blender's metres
        ob = bpy.context.selected_objects[0]
        box = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        lo = Vector((min(v.x for v in box), min(v.y for v in box), min(v.z for v in box)))
        hi = Vector((max(v.x for v in box), max(v.y for v in box), max(v.z for v in box)))
        centre, span = (lo + hi) / 2, (hi - lo).length
        shots = [(name, centre, Vector(VIEWS[name]), span * 1.05) for name in args.views]
        for x, y, width in args.close:
            spot = Vector((lo.x + x / 1000, lo.y + y / 1000, centre.z))
            shots.append((f"close-{x:g}-{y:g}", spot, Vector(CLOSE_FROM), width / 1000))
        for name, look, direction, scale in shots:
            bpy.ops.object.camera_add(location=look + direction.normalized() * span * 1.6)
            cam = bpy.context.object
            cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = scale
            cam.data.clip_end = span * 10 + 1
            sc.camera = cam
            path = folder / f"{stl.stem}-{name}.png"
            sc.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            print(f"quick_render.py: wrote {path}")
    return 0


if __name__ == "__main__":
    render(parse(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []))
