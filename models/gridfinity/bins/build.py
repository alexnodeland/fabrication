"""Plain, open Gridfinity bins: one pocket, any size (default 1x1x3U).

Run headless:
    /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build.py
    NX=2 NY=1 NU=6 freecadcmd build.py      # another size

Writes out/gridfinity-bin-<NX>x<NY>x<NU>u.stl and .step, and out/report.json; exits 1 if any check fails.
The envelope (feet, body, stacking lip) is the X2D parts' (../x2d), checked there against kennetek's standard.
"""

import json
import math
import os
import sys

import FreeCAD as App
import Mesh
import MeshPart
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

# Gridfinity standard (kennetek/gridfinity-rebuilt-openscad src/core/standard.scad)
PITCH = 42.0
CELL = 41.5
R_OUT = 3.75
UNIT_H = 7.0
NX, NY, NU = (int(os.environ.get(k, d)) for k, d in (("NX", 1), ("NY", 1), ("NU", 3)))
BIN_X = NX * PITCH - (PITCH - CELL)
BIN_Y = NY * PITCH - (PITCH - CELL)
RIM_Z = NU * UNIT_H  # height without the stacking lip
FOOT = [(2.95, 0.0), (2.15, 0.8), (2.15, 2.6), (0.0, 4.75)]  # (inset, z) going up
FOOT_TOP = 4.75
LIP_H = 4.4
LIP_LAND = 0.5  # the lip's knife edge stopped at a flat so it prints
LIP_IN = 2.6  # the lip's inner inset at its base
LIP_TOP = RIM_Z + LIP_H
# The stacking fit: the gap, each side, between a stacked bin's feet (their straight band is 2.15 in from the
# cell's edge) and this bin's lip. The standard's 0.25 leaves stacked bins loose; less makes the lip grip them
# (2026-12-02: snug friction, see STANDARDS.md). Only the lip's straight band moves in, so the feet stay standard and fit any
# baseplate. Printed walls come out a little fat, so the value is settled by coupons (COUPON=1), not by sums.
LIP_FIT = float(os.environ.get("LIP_FIT", "0.05"))  # ours (STANDARDS.md); Gridfinity's own is 0.25
FOOT_BAND = 2.15
LIP_V = FOOT_BAND - LIP_FIT  # the lip's straight inner band, in from the outside (1.9 at the standard fit)

# The pocket
WALL = 1.2  # side walls below the rim: three lines of a 0.4 nozzle
FLOOR_Z = FOOT_TOP + 1.0  # above the gap between feet (bins wider than one cell cross it)
# The wall steps in to the lip at 45 degrees from CHAMFER_Z: no overhang. A 1U bin is too short for the whole step
# (1.4 mm of rise, 1.25 between floor and rim), so its pocket starts part way along it, FLOOR_IN in from the outside.
CHAMFER_Z = max(RIM_Z - (LIP_IN - WALL), FLOOR_Z)
FLOOR_IN = max(WALL, LIP_IN - (RIM_Z - FLOOR_Z))  # the pocket's inset at the floor: WALL, or more on a 1U bin

# Magnets: 6 x 2 mm, pressed in from below after printing (2026-12-02). kennetek's positions and hole, with
# its crush-rib option: 8 ribs bring the 6.5 mm hole down to 5.9, so the 6.0 magnet grips without glue.
MAGNETS = os.environ.get("MAGNETS", "1") == "1"
MAG_D, MAG_T = 6.0, 2.0
MAG_HOLE_D, MAG_DEPTH = 6.5, 2.4  # the magnet sits 0.4 up inside the foot
MAG_OFF = 13.0  # from the cell's centre each way (26 mm apart), 4.8 in from the foot's bottom outline
RIBS, RIB_IN_D, RIB_R = 8, 5.9, 0.5  # rib count, the diameter across the ribs, each rib's round profile
MAG_ENTRY = 0.5  # 45 degree lead-in at the mouth: no ribs there, so the magnet starts straight

# A coupon is the top of a 1x1 bin, 2 mm of wall below the rim and the whole lip, to test LIP_FIT against the
# feet of a bin already printed. MARK small notches on one side tell coupons apart.
COUPON = os.environ.get("COUPON", "0") == "1"
MARK = int(os.environ.get("MARK", "0"))
COUPON_BELOW = 2.0
if COUPON:
    NX = NY = 1
NAME = (f"gridfinity-lip-coupon-fit{LIP_FIT:.2f}" if COUPON else
        f"gridfinity-bin-{NX}x{NY}x{NU}u" + ("-mag" if MAGNETS else "") + ("" if LIP_FIT == 0.25 else f"-fit{LIP_FIT:.2f}"))


def rrect(x0, y0, x1, y1, r, z):
    """Closed rounded-rectangle wire at height z (4 lines + 4 arcs, same topology always)."""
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


def inset_rrect(x0, y0, x1, y1, inset, z):
    return rrect(x0 + inset, y0 + inset, x1 - inset, y1 - inset, R_OUT - inset, z)


def fuse_all(shapes):
    out = shapes[0]
    if len(shapes) > 1:
        out = out.fuse(shapes[1:])
    return out.removeSplitter()


def gridfinity_envelope():
    feet = []
    for i in range(NX):
        for j in range(NY):
            x0, y0 = i * PITCH, j * PITCH
            secs = [inset_rrect(x0, y0, x0 + CELL, y0 + CELL, ins, z) for ins, z in FOOT]
            feet.append(Part.makeLoft(secs, True, True))
    body = Part.Face(rrect(0, 0, BIN_X, BIN_Y, R_OUT, FOOT_TOP)).extrude(V(0, 0, RIM_Z - FOOT_TOP))
    ring = Part.Face(rrect(0, 0, BIN_X, BIN_Y, R_OUT, RIM_Z)).extrude(V(0, 0, LIP_H))
    lip_profile = [(LIP_IN + 0.01, RIM_Z - 0.01), (LIP_V, RIM_Z + (LIP_IN - LIP_V)), (LIP_V, LIP_TOP - LIP_V),
                   (LIP_LAND, LIP_TOP - LIP_LAND), (LIP_LAND, LIP_TOP + 0.1)]
    inner = Part.makeLoft([inset_rrect(0, 0, BIN_X, BIN_Y, ins, z) for ins, z in lip_profile], True, True)
    ring = ring.cut(inner)
    return fuse_all(feet + [body, ring])


def pocket():
    """The one open pocket: straight walls, then 45 degrees in to the lip's opening, then up through it."""
    straight = [(WALL, FLOOR_Z)] if CHAMFER_Z > FLOOR_Z else []
    prof = straight + [(FLOOR_IN, CHAMFER_Z), (LIP_IN, RIM_Z), (LIP_IN, LIP_TOP + 1.0)]
    return Part.makeLoft([inset_rrect(0, 0, BIN_X, BIN_Y, ins, z) for ins, z in prof], True, True)


def magnet_centres():
    """The bin's outer corners only, whatever its size (2026-12-02): 4 magnets, kennetek's "only corners"."""
    return [V(i * PITCH + CELL / 2 + sx * MAG_OFF, j * PITCH + CELL / 2 + sy * MAG_OFF, 0)
            for i, sx in ((0, -1), (NX - 1, 1)) for j, sy in ((0, -1), (NY - 1, 1))]


def lip_inset(dz):
    """The lip's inner inset from the outside, dz above the rim: the 45 degree chamfer, the straight band, the top."""
    if dz <= LIP_IN - LIP_V:
        return LIP_IN - dz
    if dz <= LIP_H - LIP_V:
        return LIP_V
    return max(LIP_LAND, LIP_H - dz)


def magnet_hole(c):
    """The hole as a cutting tool: a 6.5 mm bore less 8 ribs, with a lead-in cone at the mouth."""
    bore = Part.makeCylinder(MAG_HOLE_D / 2, MAG_DEPTH, c)
    ribs = []
    for k in range(RIBS):
        a = 2 * math.pi * k / RIBS
        rc = RIB_IN_D / 2 + RIB_R
        ribs.append(Part.makeCylinder(RIB_R, MAG_DEPTH, c + V(rc * math.cos(a), rc * math.sin(a), 0)))
    lead = Part.makeCone(MAG_HOLE_D / 2 + MAG_ENTRY, MAG_HOLE_D / 2, MAG_ENTRY, c)
    return fuse_all([bore.cut(fuse_all(ribs)), lead])


REPORT = {"bin": NAME, "checks": []}


def check(name, ok, detail=""):
    REPORT["checks"].append({"check": name, "ok": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + (" - " + detail if detail else ""))


def lip_probes(b, base):
    """The lip's inner outline at four heights against lip_inset, `base` being where the rim is in `b`."""
    dzs = (0.35, 1.5, LIP_H - LIP_V - 0.1, 3.5)
    errs = []
    for dz in dzs:
        inner = min(b.slice(V(0, 0, 1), base + dz), key=lambda w: w.BoundBox.XLength)
        errs.append(abs(inner.BoundBox.XMin - lip_inset(dz)))
    check(f"stacking lip profile, straight band {LIP_V:.2f} in (fit {LIP_FIT:.2f} a side), at 4 heights",
          max(errs) < 0.02, ", ".join(f"+{dz:.2f}:{e:.3f}" for dz, e in zip(dzs, errs)))


def coupon(env, tool):
    """The top of the bin, from COUPON_BELOW under the rim, set on the bed, with MARK notches on its front."""
    cut = RIM_Z - COUPON_BELOW
    top = env.cut(tool).common(Part.makeBox(BIN_X + 2, BIN_Y + 2, LIP_H + COUPON_BELOW + 1, V(-1, -1, cut)))
    top.translate(V(0, 0, -cut))
    # Notches in the wall below the rim only (the lip's top land is 0.5 thick): 1 mm wide, 0.6 deep, 3 mm apart.
    marks = [Part.makeBox(1.0, 0.6, COUPON_BELOW - 0.6, V(BIN_X / 2 - 3.0 * (MARK - 1) / 2 + 3.0 * k - 0.5, -0.01, -0.01))
             for k in range(MARK)]
    return (top.cut(fuse_all(marks)) if marks else top).removeSplitter()


def main():
    env = gridfinity_envelope()
    tool = pocket()
    if COUPON:
        b = coupon(env, tool)
        bb = b.BoundBox
        height = LIP_H + COUPON_BELOW
        check(f"coupon valid, one solid, {BIN_X:.1f} x {BIN_Y:.1f} x {height:.1f}",
              b.isValid() and len(b.Solids) == 1 and abs(bb.XLength - BIN_X) < 0.01 and abs(bb.ZLength - height) < 0.01
              and abs(bb.ZMin) < 1e-6, f"{bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f}, {MARK} notches")
        lip_probes(b, COUPON_BELOW)
        stl = os.path.join(OUT, NAME + ".stl")
        m = MeshPart.meshFromShape(Shape=b, LinearDeflection=0.02, AngularDeflection=0.15, Relative=False)
        m.write(stl)
        check("STL one watertight body", Mesh.Mesh(stl).isSolid() and m.countComponents() == 1)
        REPORT["dims"] = {"outside_mm": [round(BIN_X, 2), round(BIN_Y, 2), round(height, 2)],
                          "lip_fit_mm": LIP_FIT, "solid_cm3": round(b.Volume / 1000, 2)}
        return finish()
    b = env.cut(tool).removeSplitter()
    if MAGNETS:
        b = b.cut(fuse_all([magnet_hole(c) for c in magnet_centres()])).removeSplitter()

    bb = b.BoundBox
    check(f"bin valid, one solid, {BIN_X:.1f} x {BIN_Y:.1f} x {LIP_TOP:.1f}",
          b.isValid() and len(b.Solids) == 1 and abs(bb.XLength - BIN_X) < 0.01 and abs(bb.YLength - BIN_Y) < 0.01
          and abs(bb.ZLength - LIP_TOP) < 0.01 and abs(bb.ZMin) < 1e-6,
          f"{bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f}")

    lip_probes(b, RIM_Z)

    above = Part.makeBox(BIN_X + 2, BIN_Y + 2, LIP_H + 2, V(-1, -1, RIM_Z))
    lost = env.common(above).Volume - b.common(above).Volume
    check("the pocket leaves the stacking lip whole", abs(lost) < 1e-3, f"{lost:.4f} mm3")

    # Side walls: the gap between the outer and inner outline of a cross-section, corners included, just above the
    # floor, halfway up and just under the rim.
    walls = []
    for z in (FLOOR_Z + 0.1, (FLOOR_Z + RIM_Z) / 2, RIM_Z - 0.1):
        w = b.slice(V(0, 0, 1), z)
        walls.append(w[0].distToShape(w[1])[0] if len(w) == 2 else 0.0)
    check(f"side walls >= {WALL} all round", min(walls) >= WALL - 1e-3,
          ", ".join(f"{w:.2f}" for w in walls) + " mm")

    check("floor above the gap between feet, chamfer at 45 degrees",
          FLOOR_Z > FOOT_TOP and abs((RIM_Z - CHAMFER_Z) - (LIP_IN - FLOOR_IN)) < 1e-9 and CHAMFER_Z >= FLOOR_Z
          and FLOOR_IN >= WALL,
          f"floor {FLOOR_Z:.2f} at inset {FLOOR_IN:.2f}, chamfer {CHAMFER_Z:.2f} to {RIM_Z:.2f}")

    if MAGNETS:
        cs = magnet_centres()
        magnet = [Part.makeCylinder(MAG_D / 2, MAG_T, c + V(0, 0, MAG_DEPTH - MAG_T)) for c in cs]
        probe = [Part.makeCylinder(RIB_IN_D / 2 - 0.05, MAG_T, c + V(0, 0, MAG_DEPTH - MAG_T)) for c in cs]
        grip = [m.common(b).Volume for m in magnet]
        free = max(p.common(b).Volume for p in probe)
        check(f"{len(cs)} magnet holes: a {MAG_D} x {MAG_T} magnet seated at the roof presses on all {RIBS} ribs, "
              f"a {RIB_IN_D - 0.1:.1f} probe clears them",
              len(cs) == 4 and min(grip) > 0 and free < 1e-6,
              f"rib overlap {min(grip):.3f}-{max(grip):.3f} mm3 a magnet, probe {free:.4f} mm3")
        sec = b.slice(V(0, 0, 1), 1.5)
        across = min(min(e.distToShape(Part.Vertex(c + V(0, 0, 1.5)))[0] for e in w.Edges) for w in sec
                     for c in cs[:1] if w.BoundBox.XLength < MAG_HOLE_D + 0.1)
        check(f"across the ribs {RIB_IN_D} mm", abs(2 * across - RIB_IN_D) < 0.01, f"{2 * across:.3f} mm")
        def foot_of(c):
            x0, y0 = (c.x // PITCH) * PITCH, (c.y // PITCH) * PITCH
            return Part.Wire(Part.Face(inset_rrect(x0, y0, x0 + CELL, y0 + CELL, FOOT[0][0], 0)).OuterWire)
        edge = min(Part.Face(Part.Wire(Part.makeCircle(MAG_HOLE_D / 2 + MAG_ENTRY, c))).distToShape(foot_of(c))[0]
                   for c in cs)
        check("each hole's mouth >= 1.0 from the foot's bottom edge", edge >= 1.0, f"{edge:.2f} mm")
        roof = FLOOR_Z - MAG_DEPTH
        check("solid >= 2 mm between the magnets and the pocket floor", roof >= 2.0, f"{roof:.2f} mm")

    stl = os.path.join(OUT, NAME + ".stl")
    m = MeshPart.meshFromShape(Shape=b, LinearDeflection=0.02, AngularDeflection=0.15, Relative=False)
    m.write(stl)
    check("STL one watertight body", Mesh.Mesh(stl).isSolid() and m.countComponents() == 1)
    b.exportStep(os.path.join(OUT, NAME + ".step"))

    cap = env.common(tool).Volume
    REPORT["dims"] = {"outside_mm": [round(BIN_X, 2), round(BIN_Y, 2), round(LIP_TOP, 2)],
                      "pocket_floor_mm": FLOOR_Z, "capacity_ml": round(cap / 1000, 1),
                      "solid_cm3": round(b.Volume / 1000, 2)}
    print(f"{NAME}: holds {cap / 1000:.1f} mL, {b.Volume / 1000:.2f} cm3 of plastic if solid")
    finish()


def finish():
    with open(os.path.join(OUT, "report.json"), "w") as f:
        json.dump(REPORT, f, indent=2)
    failed = [c["check"] for c in REPORT["checks"] if not c["ok"]]
    if failed:
        print(f"{len(failed)} check(s) failed")
        sys.exit(1)
    print("all checks pass")


try:
    main()
except SystemExit:
    raise
except Exception:  # freecadcmd prints an exception and exits 0, so make would go on: fail the build instead
    import traceback

    traceback.print_exc()
    sys.exit(1)
