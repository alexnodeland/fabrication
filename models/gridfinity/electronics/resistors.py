"""Resistor bins: Gridfinity bins of narrow slots for through-hole resistors, with a blank label shelf at the back.

    cd electronics && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd resistors.py

Writes out/gridfinity-resistors-4x2x3u and -3x2x3u (.stl, .step), and
out/resistors.json with every check; exits 1 if any fails. Sized from the contents (a 1/4 W resistor, label tape)
and our standards; see README.md.
"""

import os
import sys

import FreeCAD as App
import numpy as np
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

# Keys (2026-12-02). A stacked bin's underside isn't flat: between its feet run channels along every grid line, 6.4 mm
# wide at the bottom and 4.75 deep, and on a bin two cells deep one crosses every divider. Where a channel crosses a
# divider or the shelf's front edge, that edge rises into it, KEY_CLEAR from the stacked bin's feet, so no resistor
# can cross from slot to slot, or onto the shelf, in a stack that is carried or tipped. A key narrows going up at 45
# degrees, as the feet do: it prints without support.
KEY_CLEAR = 0.3
KEY_TOP = 4.1  # over the stacked bin's bottom: the key's top is 1.2 wide there, and stays under the lip's top
KEYS = os.environ.get("KEYS", "1") == "1"  # KEYS=0 builds without them: the stacking check must then fail
ROD = 2.0  # no opening over a divider may pass a rod this thick: a resistor's body is 2.5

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


def key_prism(gbin, axis, at):
    """The channel between a stacked bin's feet along one grid line, less KEY_CLEAR each side, from the rim up to
    KEY_TOP over the stacked bin's bottom: a prism along axis "x" or "y", centred on the line at `at`."""
    zs = gbin.rim + gf.STACK_OVER_RIM
    half = [(gf.PITCH - gf.CELL) / 2 + ins - KEY_CLEAR for ins, _ in gf.FOOT]  # 2.9, 2.1, 2.1, ...
    top_half = (gf.PITCH - gf.CELL) / 2 + (gf.FOOT[2][0] - (KEY_TOP - gf.FOOT[2][1])) - KEY_CLEAR  # 0.6
    prof = [(half[0], gf.FLOOR_Z), (half[0], zs), (half[1], zs + gf.FOOT[1][1]), (half[2], zs + gf.FOOT[2][1]),
            (top_half, zs + KEY_TOP)]
    pts = [(d, z) for d, z in prof] + [(-d, z) for d, z in reversed(prof)]
    length = (gbin.x if axis == "x" else gbin.y) + 2.0
    if axis == "x":
        wire = Part.makePolygon([V(-1.0, at + d, z) for d, z in pts] + [V(-1.0, at + pts[0][0], pts[0][1])])
        return Part.Face(wire).extrude(V(length, 0, 0))
    wire = Part.makePolygon([V(at + d, -1.0, z) for d, z in pts] + [V(at + pts[0][0], -1.0, pts[0][1])])
    return Part.Face(wire).extrude(V(0, length, 0))


def keys(gbin, columns):
    """Every key: each internal grid line's channel where it crosses an edge. columns: (box, z0), each edge's footprint
    and the height its key starts from (a divider's top, or the shelf's)."""
    lines = [("y", i * gf.PITCH - (gf.PITCH - gf.CELL) / 2) for i in range(1, gbin.nx)]
    lines += [("x", j * gf.PITCH - (gf.PITCH - gf.CELL) / 2) for j in range(1, gbin.ny)]
    top = gbin.rim + gf.STACK_OVER_RIM + KEY_TOP + 0.01
    cols = gf.fuse_all([gf.box_solid(c, z0 - 0.1, top) for c, z0 in columns])
    inside = gf.box_solid(gbin.inner_box(gbin.rim), gf.FLOOR_Z, top)
    return [key_prism(gbin, a, at).common(cols).common(inside) for a, at in lines]


def openings(b, upper, edge, along, z0, z1):
    """The widest rod that passes right across an edge (a divider along y, or the shelf's front edge along x): the
    space over it, between this bin and the one stacked on it, cut at both faces of the edge and in its middle, the
    three sections overlapped. Returns the rod's diameter found, 0 if none."""
    x0, y0, x1, y1 = edge
    free = gf.box_solid(edge, z0, z1).cut(b).cut(upper)
    if free.Volume < 1e-6:
        return 0.0
    cuts = []
    for t in (0.02, 0.5, 0.98):
        if along == "y":
            x = x0 + t * (x1 - x0)
            slab = free.common(Part.makeBox(0.01, y1 - y0 + 2, z1 - z0 + 2, V(x, y0 - 1, z0 - 1)))
            slab.translate(V(x0 - x, 0, 0))
        else:
            y = y0 + t * (y1 - y0)
            slab = free.common(Part.makeBox(x1 - x0 + 2, 0.01, z1 - z0 + 2, V(x0 - 1, y, z0 - 1)))
            slab.translate(V(0, y0 - y, 0))
        cuts.append(slab)
    through = cuts[0].common(cuts[1]).common(cuts[2])
    faces = [f for f in through.Faces if abs(f.normalAt(0, 0).x if along == "y" else f.normalAt(0, 0).y) > 0.99]
    if not faces:
        return 0.0
    face = faces[0]  # the slab's two big faces are the same shape
    return max([d for d in (0.5, 1.0, 1.5, ROD) if rod_fits(face, along, d)], default=0.0)


def rod_fits(face, along, d, step=0.1):
    """Whether a disc of diameter d fits inside a flat face standing across the edge: the face scanned in rows
    `step` apart into a grid, the grid eroded by the disc, anything left. (OCC's 2D offset gave nonsense here.)"""
    bb = face.BoundBox
    u0, u1 = (bb.YMin, bb.YMax) if along == "y" else (bb.XMin, bb.XMax)
    fixed = bb.XMin if along == "y" else bb.YMin
    us = np.arange(u0 + step / 2, u1, step)
    zs = np.arange(bb.ZMin + step / 2, bb.ZMax, step)
    grid = np.zeros((len(zs), len(us)), bool)
    for i, z in enumerate(zs):
        a, b = (V(fixed, u0 - 1, z), V(fixed, u1 + 1, z)) if along == "y" else (V(u0 - 1, fixed, z), V(u1 + 1, fixed, z))
        for e in Part.makeLine(a, b).common(face).Edges:
            p, q = e.Vertexes[0].Point, e.Vertexes[-1].Point
            lo, hi = sorted((p.y, q.y) if along == "y" else (p.x, q.x))
            grid[i] |= (us >= lo) & (us <= hi)
    r = int(round(d / 2 / step))
    eroded = grid.copy()
    for di in range(-r, r + 1):
        for dj in range(-r, r + 1):
            if di * di + dj * dj > r * r:
                continue
            shifted = np.zeros_like(grid)
            src = grid[max(di, 0):grid.shape[0] + min(di, 0), max(dj, 0):grid.shape[1] + min(dj, 0)]
            shifted[max(-di, 0):grid.shape[0] + min(-di, 0), max(-dj, 0):grid.shape[1] + min(-dj, 0)] = src
            eroded &= shifted
    return bool(eroded.any())


def resistor_bin(rep, name, nx, ny, n):
    gbin = gf.Bin(nx, ny, NU)
    env = gbin.envelope()
    boxes, walls, w = slots(gbin, n)
    shelf_z = gbin.rim - SHELF_UNDER_RIM
    shelf = gf.box_solid((-1.0, boxes[0][3], gbin.x + 1.0, gbin.y + 1.0), gf.FLOOR_Z - 0.1, shelf_z)
    inner = [gf.box_solid(wb, gf.FLOOR_Z - 0.1, gbin.rim) for wb in walls] + [shelf]
    b = env.cut(gbin.pocket()).fuse(gf.fuse_all(inner).common(env)).removeSplitter()
    # The edges a resistor would have to cross: every divider, and the shelf's front edge.
    edges = [(wb[0], boxes[0][1], wb[2], wb[3]) for wb in walls]
    front = (boxes[0][0], boxes[0][3], boxes[-1][2], boxes[0][3] + DIVIDER)
    if KEYS:
        b = b.fuse(gf.fuse_all(keys(gbin, [(e, gbin.rim) for e in edges] + [(front, shelf_z)]))).removeSplitter()
    b = b.cut(gf.fuse_all([gf.magnet_hole(c) for c in gbin.corner_magnets()])).removeSplitter()

    gf.check_solid(rep, name, b, gbin.x, gbin.y, gbin.top)
    gf.check_lip(rep, name, b, gbin)
    rep.check(f"{name}: {n} slots, {w:.2f} wide (>= {MIN_SLOT} for tweezers), dividers {DIVIDER}",
              w >= MIN_SLOT, f"{boxes[0][3] - boxes[0][1]:.1f} long")
    # Every slot takes a resistor lying flat with straight leads, touching nothing.
    hits = max(resistor_standin((bx0 + bx1) / 2, by0 + 0.3, gf.FLOOR_Z).common(b).Volume
               for bx0, by0, bx1, by1 in boxes)
    rep.check(f"{name}: a 1/4 W resistor, {RES_L:.1f} long with straight leads, lies in every slot",
              hits < 1e-6 and boxes[0][3] - boxes[0][1] >= RES_L + 0.6, f"overlap {hits:.4f} mm3")
    mid = (boxes[0][2] + boxes[1][0]) / 2  # the first divider's middle
    probe = Part.makeBox(0.2, 0.2, 0.2, V(mid - 0.1, gbin.y / 3, gbin.rim - 0.25))
    rep.check(f"{name}: dividers reach the rim, under the feet of a stacked bin (rim + {gf.STACK_OVER_RIM:.2f})",
              probe.common(b).Volume > 0.007, f"rim {gbin.rim:.1f}")
    # Stacked: a bin of the same size seated on our lip touches nothing but the lip, and over every divider and the
    # shelf's front edge, no opening between the two bins passes a rod a resistor's body can't get through.
    upper = gf.Bin(nx, ny, NU).envelope()
    zs = gbin.rim + gf.STACK_OVER_RIM
    upper.translate(V(0, 0, zs))
    clash = upper.common(b).Volume
    widest = [openings(b, upper, e, "y", gbin.rim - 0.01, zs + gf.FOOT_TOP) for e in edges]
    widest.append(openings(b, upper, front, "x", shelf_z - 0.01, zs + gf.FOOT_TOP))
    edge_names = [f"divider {k + 1} (x {e[0]:.1f})" for k, e in enumerate(edges)] + ["the shelf's front edge"]
    rep.check(f"{name}: a bin stacked on it seats on the lip and closes every slot: no opening over a divider or the "
              f"shelf's edge passes a {ROD} rod" + ("" if KEYS else " (built without keys: this must fail)"),
              clash < 1e-3 and max(widest) < ROD,
              f"overlap {clash:.4f} mm3; widest rod through: {max(widest):.1f} mm"
              f"{' at ' + ', '.join(edge_names[k] for k, w in enumerate(widest) if w >= ROD) if max(widest) >= ROD else ''}"
              f"; keys {'on' if KEYS else 'off'}")
    # The shelf: flat and blank, 1 mm under the rim, as deep as the tape.
    # The back wall steps in at 45 degrees from chamfer_z, so at the shelf's top the shelf ends at that step.
    usable = gbin.inner_box(shelf_z)[3] - boxes[0][3]
    # Over the first cell: the keys stand at the shelf's front edge on the grid lines.
    top = Part.makeBox(gf.CELL / 2, usable - 0.2, 0.2, V(gf.CELL / 4, boxes[0][3] + 0.1, shelf_z - 0.3))
    air_d = gbin.inner_box(shelf_z + 0.55)[3] - boxes[0][3] - 0.2  # the step moves in as it rises
    air = Part.makeBox(gf.CELL / 2, air_d, 0.5, V(gf.CELL / 4, boxes[0][3] + 0.1, shelf_z + 0.05))
    rep.check(f"{name}: a blank label shelf, its top {SHELF_UNDER_RIM} under the rim, flat for 12 mm tape",
              abs(top.common(b).Volume - top.Volume) < 1e-3 and air.common(b).Volume < 1e-6 and usable >= 12.0,
              f"at z {shelf_z:.1f}, {usable:.2f} deep there")
    gf.check_magnets(rep, name, b, gbin.corner_magnets(), gf.FLOOR_Z)
    gf.export(rep, name, b, OUT, name)
    rep.part(name, outside_mm=[round(gbin.x, 2), round(gbin.y, 2), round(gbin.top, 2)], slots=n,
             slot_mm=[round(w, 2), round(boxes[0][3] - boxes[0][1], 2), round(gbin.rim - gf.FLOOR_Z, 2)],
             solid_cm3=round(b.Volume / 1000, 2))


def main():
    rep = gf.Report(OUT, "resistors")
    for name, (nx, ny, n) in BINS.items():
        resistor_bin(rep, name, nx, ny, n)
    rep.finish()


gf.run(main)
