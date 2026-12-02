"""Resistor bins: Gridfinity bins of narrow slots for through-hole resistors, a blank label shelf at the back,
and a funnel to fill a slot without spilling into the next.

    cd electronics && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd resistors.py

Writes out/gridfinity-resistors-4x2x3u, -3x2x3u and gridfinity-resistor-funnel (.stl, .step), and
out/resistors.json with every check; exits 1 if any fails. Sized from the contents (a 1/4 W resistor, label tape)
and our standards; see README.md.
"""

import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import gridfinity as gf  # noqa: E402

V = App.Vector
OUT = os.path.join(HERE, "out")

# The bins: (cells across, cells deep, slots). Both 3U with our stacking lip and corner magnets.
BINS = {"gridfinity-resistors-4x2x3u": (4, 2, 15), "gridfinity-resistors-3x2x3u": (3, 2, 7)}
NU = 3
DIVIDER = 1.2  # between slots: three lines of a 0.4 nozzle
MIN_SLOT = 8.0  # wide enough for tweezers to reach the bottom

# A 1/4 W carbon-film resistor (estimated from common datasheets): body 2.5 x 6.5, leads 0.6 thick, 28 mm each
# side when straight. Lying in a slot, it needs 62.5 mm.
RES_BODY_D, RES_BODY_L = 2.5, 6.5
RES_LEAD_D, RES_LEAD_L = 0.6, 28.0
RES_L = RES_BODY_L + 2 * RES_LEAD_L

# The label shelf, at the back: 12 mm label tape (a label maker's common width) plus 0.5, its top 1 mm under the rim
# so a label stays under the feet of a bin stacked on top. Blank: we add our own labels.
SHELF_D = 12.5
SHELF_UNDER_RIM = 1.0

# The funnel: a thin open shell, its spout narrower than the 4x2's slots, the flare at most 45 degrees from upright
# so it prints without supports, standing on its spout.
FUNNEL_WALL = 0.8  # two lines
SPOUT = (7.0, 40.0)  # outside, across and along a slot
SPOUT_H = 8.0
MOUTH = (30.0, 60.0)
FUNNEL_H = 30.0


def resistor_standin(cx, y0, z):
    """A resistor lying along y from y0, leads straight, resting on z."""
    r = RES_BODY_D / 2
    body = Part.makeCylinder(r, RES_BODY_L, V(cx, y0 + RES_LEAD_L, z + r), V(0, 1, 0))
    lead = Part.makeCylinder(RES_LEAD_D / 2, RES_L, V(cx, y0, z + r), V(0, 1, 0))
    return body.fuse(lead)


def slots(gbin, n):
    """The slot boxes (x0, y0, x1, y1), front to the shelf, and the dividers between them."""
    x0, _, x1, _ = gbin.inner_box(gf.FLOOR_Z)
    w = (x1 - x0 - (n - 1) * DIVIDER) / n
    y0, y1 = gf.WALL, gbin.y - gf.WALL - SHELF_D
    boxes = [(x0 + k * (w + DIVIDER), y0, x0 + k * (w + DIVIDER) + w, y1) for k in range(n)]
    walls = [(b[2], -1.0, b[2] + DIVIDER, y1) for b in boxes[:-1]]
    return boxes, walls, w


def resistor_bin(rep, name, nx, ny, n):
    gbin = gf.Bin(nx, ny, NU)
    env = gbin.envelope()
    boxes, walls, w = slots(gbin, n)
    shelf_z = gbin.rim - SHELF_UNDER_RIM
    shelf = gf.box_solid((-1.0, boxes[0][3], gbin.x + 1.0, gbin.y + 1.0), gf.FLOOR_Z - 0.1, shelf_z)
    inner = [gf.box_solid(wb, gf.FLOOR_Z - 0.1, gbin.rim) for wb in walls] + [shelf]
    b = env.cut(gbin.pocket()).fuse(gf.fuse_all(inner).common(env)).removeSplitter()
    b = b.cut(gf.fuse_all([gf.magnet_hole(c) for c in gbin.corner_magnets()])).removeSplitter()

    gf.check_solid(rep, name, b, gbin.x, gbin.y, gbin.top)
    gf.check_lip(rep, name, b, gbin)
    rep.check(f"{name}: {n} slots, {w:.2f} wide (>= {MIN_SLOT} for tweezers), dividers {DIVIDER}",
              w >= MIN_SLOT, f"{boxes[0][3] - boxes[0][1]:.1f} long")
    # Every slot takes a resistor lying flat with straight leads, touching nothing; dividers reach the rim, so a
    # bin stacked on top closes every slot.
    hits = max(resistor_standin((bx0 + bx1) / 2, by0 + 0.3, gf.FLOOR_Z).common(b).Volume
               for bx0, by0, bx1, by1 in boxes)
    rep.check(f"{name}: a 1/4 W resistor, {RES_L:.1f} long with straight leads, lies in every slot",
              hits < 1e-6 and boxes[0][3] - boxes[0][1] >= RES_L + 0.6, f"overlap {hits:.4f} mm3")
    mid = (boxes[0][2] + boxes[1][0]) / 2  # the first divider's middle
    probe = Part.makeBox(0.2, 0.2, 0.2, V(mid - 0.1, gbin.y / 3, gbin.rim - 0.25))
    rep.check(f"{name}: dividers reach the rim, under the feet of a stacked bin (rim + {gf.STACK_OVER_RIM:.2f})",
              probe.common(b).Volume > 0.007, f"rim {gbin.rim:.1f}")
    # The shelf: flat and blank, 1 mm under the rim, as deep as the tape.
    # The back wall steps in at 45 degrees from chamfer_z, so at the shelf's top the shelf ends at that step.
    usable = gbin.inner_box(shelf_z)[3] - boxes[0][3]
    top = Part.makeBox(gbin.x / 2, usable - 0.2, 0.2, V(gbin.x / 4, boxes[0][3] + 0.1, shelf_z - 0.3))
    air_d = gbin.inner_box(shelf_z + 0.55)[3] - boxes[0][3] - 0.2  # the step moves in as it rises
    air = Part.makeBox(gbin.x / 2, air_d, 0.5, V(gbin.x / 4, boxes[0][3] + 0.1, shelf_z + 0.05))
    rep.check(f"{name}: a blank label shelf, its top {SHELF_UNDER_RIM} under the rim, flat for 12 mm tape",
              abs(top.common(b).Volume - top.Volume) < 1e-3 and air.common(b).Volume < 1e-6 and usable >= 12.0,
              f"at z {shelf_z:.1f}, {usable:.2f} deep there")
    gf.check_magnets(rep, name, b, gbin.corner_magnets(), gf.FLOOR_Z)
    gf.export(rep, name, b, OUT, name)
    rep.part(name, outside_mm=[round(gbin.x, 2), round(gbin.y, 2), round(gbin.top, 2)], slots=n,
             slot_mm=[round(w, 2), round(boxes[0][3] - boxes[0][1], 2), round(gbin.rim - gf.FLOOR_Z, 2)],
             solid_cm3=round(b.Volume / 1000, 2))


def funnel(rep):
    name = "gridfinity-resistor-funnel"

    def frustum(levels, inset):
        secs = [gf.rrect(-(sx / 2 - inset), -(sy / 2 - inset), sx / 2 - inset, sy / 2 - inset, max(1.0, 2.0 - inset), z)
                for (sx, sy), z in levels]
        return Part.makeLoft(secs, True, True)

    outer = frustum(((SPOUT, 0.0), (SPOUT, SPOUT_H), (MOUTH, FUNNEL_H)), 0.0)
    # The inside runs 1 mm past both ends, so the cut opens them cleanly.
    hole = frustum(((SPOUT, -1.0), (SPOUT, SPOUT_H), (MOUTH, FUNNEL_H), (MOUTH, FUNNEL_H + 1.0)), FUNNEL_WALL)
    b = outer.cut(hole).removeSplitter()
    b.translate(V(MOUTH[0] / 2, MOUTH[1] / 2, 0))
    bb = b.BoundBox
    rep.check(f"{name}: valid, one solid, {MOUTH[0]:.0f} x {MOUTH[1]:.0f} x {FUNNEL_H:.0f}",
              b.isValid() and len(b.Solids) == 1 and abs(bb.ZLength - FUNNEL_H) < 0.01,
              f"{bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f}")
    flare = max((MOUTH[0] - SPOUT[0]) / 2, (MOUTH[1] - SPOUT[1]) / 2) / (FUNNEL_H - SPOUT_H)
    narrow = min(slots(gf.Bin(nx, ny, NU), n)[2] for nx, ny, n in BINS.values())
    rep.check(f"{name}: flare <= 45 degrees from upright, the spout fits the narrowest slot",
              flare <= 1.0 and SPOUT[0] <= narrow - 1.0, f"{flare:.2f} out per mm up; spout {SPOUT[0]} in {narrow:.2f}")
    gf.export(rep, name, b, OUT, name)
    rep.part(name, outside_mm=[MOUTH[0], MOUTH[1], FUNNEL_H], spout_mm=list(SPOUT))


def main():
    rep = gf.Report(OUT, "resistors")
    for name, (nx, ny, n) in BINS.items():
        resistor_bin(rep, name, nx, ny, n)
    funnel(rep)
    rep.finish()


gf.run(main)
