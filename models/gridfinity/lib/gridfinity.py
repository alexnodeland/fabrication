"""Shared Gridfinity geometry and checks, for the builds that import it (electronics/ so far).

The numbers and shapes are bins/build.py's: kennetek's envelope (feet, body, stacking lip), our lip land and fit,
the pocket, and the corner magnet holes with crush ribs (STANDARDS.md). bins/ and trays/ keep their own copies for
now. A build imports this with its folder's parent on the path:

    sys.path.insert(0, os.path.join(HERE, "..", "lib"))
    import gridfinity as gf

Distances are millimetres; a box is (x0, y0, x1, y1) from the part's front-left corner at the feet's bottom.
"""

import json
import math
import os
import sys
import traceback

import FreeCAD as App
import Mesh
import MeshPart
import Part

V = App.Vector

# Gridfinity standard (kennetek/gridfinity-rebuilt-openscad src/core/standard.scad)
PITCH = 42.0
CELL = 41.5
R_OUT = 3.75
UNIT_H = 7.0
FOOT = [(2.95, 0.0), (2.15, 0.8), (2.15, 2.6), (0.0, 4.75)]  # (inset, z) going up
FOOT_TOP = 4.75
FOOT_BAND = 2.15  # a foot's straight band, in from the cell's edge
LIP_H = 4.4
LIP_IN = 2.6  # the lip's inner inset at its base
# Ours (STANDARDS.md): the lip's knife edge stopped at a flat so it prints, and the stacking fit.
LIP_LAND = 0.5
LIP_FIT = 0.05  # the gap, each side, between a stacked bin's feet and this lip (the standard's is 0.25)
STACK_OVER_RIM = LIP_H - FOOT_TOP + LIP_LAND  # 0.15: where a stacked part's feet sit, over the rim

# The pocket
WALL = 1.2  # side walls below the rim: three lines of a 0.4 nozzle
FLOOR_Z = FOOT_TOP + 1.0  # above the gap between feet

# Magnets: 6 x 2 mm, pressed in from below, at the outer corners (STANDARDS.md)
MAG_D, MAG_T = 6.0, 2.0
MAG_HOLE_D, MAG_DEPTH = 6.5, 2.4
MAG_OFF = 13.0  # from a cell's centre each way
RIBS, RIB_IN_D, RIB_R = 8, 5.9, 0.5
MAG_ENTRY = 0.5


def size(n):
    """A part's outside length over n cells: 41.5 for one, 83.5 for two."""
    return n * PITCH - (PITCH - CELL)


def rrect(x0, y0, x1, y1, r, z):
    """Closed rounded-rectangle wire at height z (4 lines + 4 arcs, same topology always, so lofts match up)."""
    r = max(r, 0.05)
    pts = [
        (V(x0 + r, y0, z), V(x1 - r, y0, z)),
        (V(x1, y0 + r, z), V(x1, y1 - r, z)),
        (V(x1 - r, y1, z), V(x0 + r, y1, z)),
        (V(x0, y1 - r, z), V(x0, y0 + r, z)),
    ]
    corners = [
        (V(x1 - r, y0 + r, z), V(x1 - r, y0, z), V(x1, y0 + r, z)),
        (V(x1 - r, y1 - r, z), V(x1, y1 - r, z), V(x1 - r, y1, z)),
        (V(x0 + r, y1 - r, z), V(x0 + r, y1, z), V(x0, y1 - r, z)),
        (V(x0 + r, y0 + r, z), V(x0, y0 + r, z), V(x0 + r, y0, z)),
    ]
    edges = []
    for (a, b), (c, s, e) in zip(pts, corners):
        edges.append(Part.LineSegment(a, b).toShape())
        mid = c + (V((s - c).x + (e - c).x, (s - c).y + (e - c).y, 0)).normalize() * r
        edges.append(Part.Arc(s, mid, e).toShape())
    return Part.Wire(edges)


def inset_rrect(box, inset, z, r_out=R_OUT):
    x0, y0, x1, y1 = box
    return rrect(x0 + inset, y0 + inset, x1 - inset, y1 - inset, r_out - inset, z)


def fuse_all(shapes):
    out = shapes[0]
    if len(shapes) > 1:
        out = out.fuse(shapes[1:])
    return out.removeSplitter()


def box_solid(box, z0, z1):
    x0, y0, x1, y1 = box
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


class Bin:
    """A Gridfinity bin's envelope over nx x ny cells, nu units tall, with or without our stacking lip."""

    def __init__(self, nx, ny, nu, lip=True, lip_fit=LIP_FIT):
        self.nx, self.ny, self.nu, self.lip, self.lip_fit = nx, ny, nu, lip, lip_fit
        self.x, self.y = size(nx), size(ny)
        self.box = (0.0, 0.0, self.x, self.y)
        self.rim = nu * UNIT_H
        self.top = self.rim + (LIP_H if lip else 0.0)
        self.lip_v = FOOT_BAND - lip_fit  # the lip's straight inner band, in from the outside
        # The pocket's wall steps in to the lip's opening at 45 degrees from chamfer_z; a 1U bin starts part way.
        self.chamfer_z = max(self.rim - (LIP_IN - WALL), FLOOR_Z)
        self.floor_in = max(WALL, LIP_IN - (self.rim - FLOOR_Z))

    def cell_box(self, i, j):
        return (i * PITCH, j * PITCH, i * PITCH + CELL, j * PITCH + CELL)

    def feet(self):
        return [Part.makeLoft([inset_rrect(self.cell_box(i, j), ins, z) for ins, z in FOOT], True, True)
                for i in range(self.nx) for j in range(self.ny)]

    def envelope(self):
        body = Part.Face(rrect(*self.box, R_OUT, FOOT_TOP)).extrude(V(0, 0, self.rim - FOOT_TOP))
        parts = self.feet() + [body]
        if self.lip:
            ring = Part.Face(rrect(*self.box, R_OUT, self.rim)).extrude(V(0, 0, LIP_H))
            prof = [(LIP_IN + 0.01, self.rim - 0.01), (self.lip_v, self.rim + (LIP_IN - self.lip_v)),
                    (self.lip_v, self.top - self.lip_v), (LIP_LAND, self.top - LIP_LAND), (LIP_LAND, self.top + 0.1)]
            inner = Part.makeLoft([inset_rrect(self.box, ins, z) for ins, z in prof], True, True)
            parts.append(ring.cut(inner))
        return fuse_all(parts)

    def pocket(self, floor_z=FLOOR_Z):
        """The open pocket: straight walls, then 45 degrees in to the lip's opening, then up through it."""
        chamfer_z = max(self.rim - (LIP_IN - WALL), floor_z)
        floor_in = max(WALL, LIP_IN - (self.rim - floor_z))
        straight = [(WALL, floor_z)] if chamfer_z > floor_z else []
        prof = straight + [(floor_in, chamfer_z), (LIP_IN, self.rim), (LIP_IN, self.top + 1.0)]
        return Part.makeLoft([inset_rrect(self.box, ins, z) for ins, z in prof], True, True)

    def inner_box(self, z):
        """The pocket's outline at height z as a box, its corners square (for laying out dividers)."""
        ins = WALL if z <= self.chamfer_z else min(LIP_IN, WALL + (z - self.chamfer_z))
        return (ins, ins, self.x - ins, self.y - ins)

    def lip_inset(self, dz):
        """The lip's inner inset from the outside, dz above the rim."""
        if dz <= LIP_IN - self.lip_v:
            return LIP_IN - dz
        if dz <= LIP_H - self.lip_v:
            return self.lip_v
        return max(LIP_LAND, LIP_H - dz)

    def corner_magnets(self):
        """The part's outer corners only, whatever its size: 4 magnets (STANDARDS.md)."""
        return [V(i * PITCH + CELL / 2 + sx * MAG_OFF, j * PITCH + CELL / 2 + sy * MAG_OFF, 0)
                for i, sx in ((0, -1), (self.nx - 1, 1)) for j, sy in ((0, -1), (self.ny - 1, 1))]


def magnet_hole(c):
    """The hole as a cutting tool, mouth down at c: a 6.5 mm bore less 8 ribs, with a lead-in cone at the mouth."""
    bore = Part.makeCylinder(MAG_HOLE_D / 2, MAG_DEPTH, c)
    ribs = []
    for k in range(RIBS):
        a = 2 * math.pi * k / RIBS
        rc = RIB_IN_D / 2 + RIB_R
        ribs.append(Part.makeCylinder(RIB_R, MAG_DEPTH, c + V(rc * math.cos(a), rc * math.sin(a), 0)))
    lead = Part.makeCone(MAG_HOLE_D / 2 + MAG_ENTRY, MAG_HOLE_D / 2, MAG_ENTRY, c)
    return fuse_all([bore.cut(fuse_all(ribs)), lead])


class Report:
    """Checks and dimensions for one build, written to out/<name>.json; finish() exits 1 if any check failed."""

    def __init__(self, out, name):
        self.out, self.name = out, name
        os.makedirs(out, exist_ok=True)
        self.data = {"build": name, "checks": [], "parts": {}}
        # A build that dies before finish() must not leave the last run's report to be read as this one's.
        stale = os.path.join(out, name + ".json")
        if os.path.exists(stale):
            os.remove(stale)

    def check(self, name, ok, detail=""):
        self.data["checks"].append({"check": name, "ok": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + name + (" - " + detail if detail else ""))
        return ok

    def part(self, name, **dims):
        self.data["parts"][name] = dims

    def finish(self):
        with open(os.path.join(self.out, self.name + ".json"), "w") as f:
            json.dump(self.data, f, indent=2)
        failed = [c["check"] for c in self.data["checks"] if not c["ok"]]
        if failed:
            print(f"{self.name}: {len(failed)} check(s) failed")
            sys.stdout.flush()  # under freecadcmd, sys.exit drops what stdout still buffers
            sys.exit(1)
        print(f"{self.name}: all checks pass")


def run(main):
    """Run a build's main. freecadcmd prints an exception and exits 0, which would let `make` go on as if every
    check passed: here an exception exits 1."""
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        print("build failed with an exception")
        sys.stdout.flush()  # under freecadcmd, sys.exit drops what stdout still buffers
        sys.exit(1)


def check_solid(rep, label, b, x, y, z):
    """One valid solid of exactly x by y by z, standing on z = 0."""
    bb = b.BoundBox
    return rep.check(f"{label}: valid, one solid, {x:.1f} x {y:.1f} x {z:.1f}",
                     b.isValid() and len(b.Solids) == 1 and abs(bb.XLength - x) < 0.01
                     and abs(bb.YLength - y) < 0.01 and abs(bb.ZLength - z) < 0.01 and abs(bb.ZMin) < 1e-6,
                     f"{bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f}")


def check_lip(rep, label, b, gbin, y=None):
    """The lip's inner outline against lip_inset at four heights, measured along x at one y (the middle)."""
    y = gbin.y / 2 if y is None else y
    dzs = (0.35, 1.5, LIP_H - gbin.lip_v - 0.1, 3.5)
    errs = []
    for dz in dzs:
        line = Part.makeLine(V(-1, y, gbin.rim + dz), V(LIP_IN + 1.0, y, gbin.rim + dz))  # the lip zone only
        hits = sorted(p.X for p in (line.common(b).Vertexes or []))
        inner = max(hits) if hits else 0.0
        errs.append(abs(inner - gbin.lip_inset(dz)))
    return rep.check(f"{label}: stacking lip, straight band {gbin.lip_v:.2f} in (fit {gbin.lip_fit:.2f} a side)",
                     max(errs) < 0.02, ", ".join(f"+{dz:.2f}:{e:.3f}" for dz, e in zip(dzs, errs)))


def check_magnets(rep, label, b, centres, roof_over):
    """Each magnet seated at its hole's roof presses on all the ribs, a probe just inside them clears; the solid
    above the roof is at least 2 mm to roof_over (the floor over it)."""
    magnet = [Part.makeCylinder(MAG_D / 2, MAG_T, c + V(0, 0, MAG_DEPTH - MAG_T)) for c in centres]
    probe = [Part.makeCylinder(RIB_IN_D / 2 - 0.05, MAG_T, c + V(0, 0, MAG_DEPTH - MAG_T)) for c in centres]
    grip = [m.common(b).Volume for m in magnet]
    free = max(p.common(b).Volume for p in probe)
    roof = roof_over - MAG_DEPTH
    return rep.check(f"{label}: {len(centres)} magnet holes, each magnet grips all {RIBS} ribs, >= 2 mm over them",
                     min(grip) > 0 and free < 1e-6 and roof >= 2.0,
                     f"rib overlap {min(grip):.3f}-{max(grip):.3f} mm3, probe {free:.4f} mm3, roof {roof:.2f} mm")


def export(rep, label, b, out, name, step=True):
    """STL (checked watertight, one body) and STEP."""
    stl = os.path.join(out, name + ".stl")
    m = MeshPart.meshFromShape(Shape=b, LinearDeflection=0.02, AngularDeflection=0.15, Relative=False)
    m.write(stl)
    rep.check(f"{label}: STL one watertight body", Mesh.Mesh(stl).isSolid() and m.countComponents() == 1)
    if step:
        b.exportStep(os.path.join(out, name + ".step"))
