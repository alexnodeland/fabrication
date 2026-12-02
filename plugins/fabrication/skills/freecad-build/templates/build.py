"""A holder for one item: a pocket with a free fit, a finger notch, a chamfered foot. Replace the example.

Run headless (about 2 s):
    /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build.py

It builds the part and a fit coupon, checks them, writes STL + STEP and out/report.json, and exits
non-zero on any failed check or exception. Read out/report.json for the result: freecadcmd's stdout can
lose lines. Every dimension is a named parameter below. Say where each measured number came from in its
comment (datasheet, calipers, photo-scaled, estimate).
"""

import json
import math
import os
import re
import sys
import traceback

import FreeCAD as App
import MeshPart
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
OUT = os.path.join(HERE, "out")
REPORT_PATH = os.path.join(OUT, "report.json")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------------------
# The item it holds. Say where each number came from.
# ---------------------------------------------------------------------------
ITEM_X, ITEM_Y, ITEM_Z = 40.0, 25.0, 15.0  # ESTIMATE: replace with measured numbers
ITEM_R = 2.0  # the item's corner radius

# ---------------------------------------------------------------------------
# Fit and print. Starting values: the coupon decides.
# ---------------------------------------------------------------------------
C = 0.4  # pocket clearance per side: a free fit in PLA
WALL = 1.6  # side walls: 4 lines of 0.4
FLOOR = 1.2  # 6 layers at 0.2
PROUD = 4.0  # how far the item stands above the rim, so fingers can grip it
NOTCH_W, NOTCH_D = 16.0, 8.0  # finger notch across one long side; 0 width = none
EDGE_CH = 0.5  # chamfer on the bottom edge (elephant's foot)
COUPON_H = 4.0  # the coupon: the pocket's walls cut down to this height
BED = 256.0  # Bambu Lab X2D bed

# derived
OUT_X = ITEM_X + 2 * (C + WALL)
OUT_Y = ITEM_Y + 2 * (C + WALL)
TOP_Z = FLOOR + ITEM_Z - PROUD
R_OUT = ITEM_R + C + WALL


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def fuse_all(shapes):
    """Fuse, then removeSplitter: without it, every fuse leaves seam faces that slow later booleans."""
    out = shapes[0]
    if len(shapes) > 1:
        out = out.fuse(shapes[1:])
    return out.removeSplitter()


def rrect(x0, y0, x1, y1, r, z):
    """A closed rounded-rectangle wire at height z."""
    r = max(r, 0.05)
    h = math.pi / 2

    def arc(cx, cy, a0):
        return Part.ArcOfCircle(Part.Circle(V(cx, cy, z), V(0, 0, 1), r), a0, a0 + h).toShape()

    def line(ax, ay, bx, by):
        return Part.LineSegment(V(ax, ay, z), V(bx, by, z)).toShape()

    return Part.Wire([
        line(x0 + r, y0, x1 - r, y0), arc(x1 - r, y0 + r, -h),
        line(x1, y0 + r, x1, y1 - r), arc(x1 - r, y1 - r, 0),
        line(x1 - r, y1, x0 + r, y1), arc(x0 + r, y1 - r, h),
        line(x0, y1 - r, x0, y0 + r), arc(x0 + r, y0 + r, 2 * h),
    ])


def slab(inset, z0, z1, r=R_OUT):
    """The outline inset by `inset`, extruded from z0 to z1 (its corner radius shrinks with the inset)."""
    w = rrect(inset, inset, OUT_X - inset, OUT_Y - inset, r - inset, z0)
    return Part.Face(w).extrude(V(0, 0, z1 - z0))


def band(d0, z0, d1, z1):
    """A ruled loft from inset d0 at z0 to inset d1 at z1: a chamfer."""
    return Part.makeLoft([rrect(d0, d0, OUT_X - d0, OUT_Y - d0, R_OUT - d0, z0),
                          rrect(d1, d1, OUT_X - d1, OUT_Y - d1, R_OUT - d1, z1)], True, True)


def print_pose(shape, flip=False, on_side=False):
    """A copy turned to its print orientation and moved onto the bed at the origin."""
    s = shape.copy()
    if flip:
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    if on_side:
        s.rotate(V(0, 0, 0), V(0, 1, 0), 90)
    bb = s.BoundBox
    s.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
    return s


def mesh_of(shape, path):
    """Write an STL with a fixed 0.02 mm chord error and return the mesh, so it can be checked."""
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.15, Relative=False)
    m.write(path)
    return m


STEP_STAMP = "2000-01-01T00:00:00"


def pin_step(path):
    """Replace the export time in a STEP file's FILE_NAME header with STEP_STAMP, so rebuilding the same shape
    writes the same bytes and git shows only real changes."""
    with open(path, "rb") as fh:
        data = fh.read()
    head, sep, rest = data.partition(b"ENDSEC;")
    pinned = re.sub(rb"(FILE_NAME\s*\(\s*'(?:[^']|'')*'\s*,\s*')[^']*(')",
                    lambda m: m.group(1) + STEP_STAMP.encode() + m.group(2), head, count=1)
    if pinned != head:
        with open(path, "wb") as fh:
            fh.write(pinned + sep + rest)


# ---------------------------------------------------------------------------
# parts
# ---------------------------------------------------------------------------
def pocket_tool(z0=FLOOR, z1=None):
    z1 = TOP_Z + 1 if z1 is None else z1
    return slab(WALL, z0, z1)


def build_part():
    body = fuse_all([band(EDGE_CH, 0, 0, EDGE_CH), slab(0, EDGE_CH, TOP_Z)])
    cuts = [pocket_tool()]
    if NOTCH_W > 0:
        cuts.append(box(OUT_X / 2 - NOTCH_W / 2, -1, TOP_Z - NOTCH_D, OUT_X / 2 + NOTCH_W / 2, WALL + C + 1, TOP_Z + 1))
    return body.cut(fuse_all(cuts)).removeSplitter()


def build_item():
    """The item as a solid, seated on the pocket floor: used only for checks and renders."""
    w = rrect(WALL + C, WALL + C, OUT_X - WALL - C, OUT_Y - WALL - C, ITEM_R, FLOOR)
    return Part.Face(w).extrude(V(0, 0, ITEM_Z))


def build_coupon():
    """The same walls and pocket, cut down to COUPON_H: tests the fit with the real print settings."""
    body = fuse_all([band(EDGE_CH, 0, 0, EDGE_CH), slab(0, EDGE_CH, FLOOR + COUPON_H)])
    return body.cut(pocket_tool(FLOOR, FLOOR + COUPON_H + 1)).removeSplitter()


# ---------------------------------------------------------------------------
# checks
# ---------------------------------------------------------------------------
REPORT = {"checks": []}


def check(name, ok, detail=""):
    REPORT["checks"].append({"check": name, "ok": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + (" - " + detail if detail else ""))


def interference(a, b):
    c = a.common(b)
    return c.Volume if not c.isNull() else 0.0


def main():
    if os.path.exists(REPORT_PATH):  # a run that dies early must not leave the last run's report to be read
        os.remove(REPORT_PATH)
    part, item, coupon = build_part(), build_item(), build_coupon()
    check("part valid, one solid", part.isValid() and len(part.Solids) == 1, f"{part.Volume / 1000:.1f} cm3")
    check("coupon valid, one solid", coupon.isValid() and len(coupon.Solids) == 1)

    hit = interference(item, part)
    check("item seats with zero interference", hit < 1e-3, f"{hit:.4f} mm3")
    walls = part.common(box(-1, -1, FLOOR + 0.01, OUT_X + 1, OUT_Y + 1, TOP_Z + 1))  # the item rests on the floor
    gap = item.distToShape(walls)[0]
    check(f"item clears the pocket walls by C ({C})", gap >= C - 1e-3, f"{gap:.3f} mm")
    lift = max(interference(item.translated(V(0, 0, dz)), part) for dz in range(0, int(ITEM_Z) + 2))
    check("item lifts straight out", lift < 1e-3, f"{lift:.4f} mm3")
    skin = Part.Compound([f for f in slab(0, EDGE_CH, TOP_Z).Faces if abs(f.normalAt(0, 0).z) < 1e-6])
    wall = skin.distToShape(pocket_tool(FLOOR, TOP_Z))[0]
    check(f"side walls >= {WALL - 0.01:.2f}", wall >= WALL - 0.01, f"{wall:.2f} mm")

    poses = {"holder": print_pose(part), "coupon-fit": print_pose(coupon)}
    for name, s in poses.items():
        bb = s.BoundBox
        check(f"{name} fits a {BED:.0f} mm bed", max(bb.XLength, bb.YLength) <= BED and bb.ZLength <= BED,
              f"{bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f} mm")
        on_bed = [f for f in s.Faces if f.BoundBox.ZMax < 1e-6]
        check(f"{name} has one flat face on the bed", len(on_bed) == 1, f"{sum(f.Area for f in on_bed):.0f} mm2")

    for name, s in poses.items():
        s.exportStep(os.path.join(OUT, name + ".step"))
        pin_step(os.path.join(OUT, name + ".step"))
        m = mesh_of(s, os.path.join(OUT, name + ".stl"))
        ok = m.isSolid() and not m.hasNonManifolds() and m.countComponents() == 1
        check(f"{name}.stl watertight, one body", ok, f"{m.CountFacets} facets")
    mesh_of(item, os.path.join(OUT, "ref-item.stl"))  # for renders

    REPORT["dims"] = {
        "outside_mm": [round(OUT_X, 2), round(OUT_Y, 2), round(TOP_Z, 2)],
        "solid_volume_cm3": round(part.Volume / 1000, 2),
        "params": {k: v for k, v in globals().items() if k.isupper() and isinstance(v, (int, float))},
    }
    with open(REPORT_PATH, "w") as fh:
        json.dump(REPORT, fh, indent=2)
    fails = [c for c in REPORT["checks"] if not c["ok"]]
    print(f"\n{len(REPORT['checks']) - len(fails)}/{len(REPORT['checks'])} checks passed")
    return 1 if fails else 0


# freecadcmd runs this file as a module named after it (so no `if __name__ == "__main__"`), and an uncaught
# exception prints one line, runs the file a second time and still exits 0, so `make` carries on. sys.exit(rc)
# does return rc, but loses the lines still buffered on stdout. Catch everything, flush, os._exit.
try:
    rc = main()
except Exception:
    traceback.print_exc()
    rc = 2
sys.stdout.flush()
sys.stderr.flush()
os._exit(rc)
