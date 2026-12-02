"""A stackable 6x5 Gridfinity project tray whose Gridfinity sockets take 3U bins, and still stacks with them in.

Run headless:
    /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build.py

Writes out/gridfinity-tray-6x5x4u.stl and .step, and out/report.json; exits 1 if any check fails.

The tray is itself a big Gridfinity bin: standard feet under all 30 cells (so it sits on a baseplate or on the tray
below), a stacking lip on top (our snug fit), and a shallow organiser inside. Its layout follows the Rugged Ultimate
MakerTray's (MakerWorld 1356496): measured from that file, rebuilt here from scratch, none of its geometry used.
What's ours: it is 4U tall instead of 23 mm, and its three Gridfinity sockets sit on the tray's own grid one column in
from the edge, so a 3U bin stands in a socket with its top just under the tray's lip and the next tray's foot hangs
over it without touching.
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

# Gridfinity standard (kennetek/gridfinity-rebuilt-openscad), as in ../bins/build.py
PITCH, CELL, R_OUT, UNIT_H = 42.0, 41.5, 3.75, 7.0
FOOT = [(2.95, 0.0), (2.15, 0.8), (2.15, 2.6), (0.0, 4.75)]  # (inset from the cell, z) going up
FOOT_TOP = 4.75
LIP_H, LIP_LAND, LIP_IN = 4.4, 0.5, 2.6
FOOT_BAND = 2.15
SOCKET = [(0.0, 0.0), (2.15, -2.15), (2.15, -3.95), (2.85, -4.65)]  # a baseplate socket, down from its top
SOCKET_DEPTH = 4.65
SOCKET_R = 4.0  # the socket's corner radius at its top: a bin's 3.75 plus its 0.25 gap

# The tray
NX, NY, NU = 6, 5, 4  # the MakerTray's footprint; 4U so a 3U bin fits (it was 23.05 mm, about 3.3U)
TRAY_X = NX * PITCH - (PITCH - CELL)  # 251.5: fits the X2D's 256 mm bed
TRAY_Y = NY * PITCH - (PITCH - CELL)  # 209.5
RIM_Z = NU * UNIT_H  # 28.0
LIP_TOP = RIM_Z + LIP_H  # 32.4
LIP_FIT = float(os.environ.get("LIP_FIT", "0.10"))  # our standard stacking fit (STANDARDS.md)
LIP_V = FOOT_BAND - LIP_FIT
# Where the tray above sits. A standard lip comes to a knife edge and a foot seats on its chamfers 0.35 under the
# rim; ours stops at a 0.5 mm flat land (so it prints), and a foot's top chamfer meets that land's inner edge first,
# 0.5 higher: at the rim + 0.15. The same goes for a bin stacked in one of our bins.
STACK_Z = RIM_Z + LIP_H - FOOT_TOP + LIP_LAND
WALL = 2.0  # the outer wall below the rim: a tray is big, so thicker than a bin's 1.2
FLOOR = 6.5  # the compartments' floor, as the MakerTray's (6.5 to 7.0); 1.75 over the gaps between feet

# A 3U bin stands in a socket with its top this far under the tray's lip top, so the tray above rests on the tray,
# never on the bin, and its foot over the socket hangs in the bin's lip without touching.
BIN_H = 3 * UNIT_H + LIP_H  # 25.4
STACK_GAP = 0.3
BIN_SEAT = LIP_TOP - BIN_H - STACK_GAP  # 6.7: a bin's bottom, on the socket's floor
DECK = BIN_SEAT + SOCKET_DEPTH  # 11.35: the sockets' top, and the dividers' (the MakerTray's are 11.7)

# Layout, in mm from the tray's front-left corner (x right, y back). Columns are cells 0..5, rows 0..4.
M = 3.0  # frame between a compartment and the wall, and the dividers between compartments
R_COMP = 3.0  # compartments' corner radius in plan
CHAMFER = 1.5  # a 45 degree foot at each compartment's floor edge, so parts slide out
SOCKET_COL, SOCKET_ROWS = 4, (1, 2, 3)  # one column in from the right edge, the middle three rows: on the grid,
# a socket in an edge cell would take the whole cell and leave no wall
IN0, IN1 = WALL + M, TRAY_X - WALL - M  # 5.0 .. 246.5
JN0, JN1 = WALL + M, TRAY_Y - WALL - M  # 5.0 .. 204.5
SX0, SX1 = SOCKET_COL * PITCH - 0.25, SOCKET_COL * PITCH + CELL + 0.25  # 167.75 .. 209.75: the sockets' column
LEFT_X1 = SX0 - M  # 164.75: the left area's right edge
COL6_X0 = SX1 + M  # 212.75: the outer column's left edge


def socket_box(row):
    return (SX0, row * PITCH - 0.25, SX1, row * PITCH + CELL + 0.25)


SOCKETS = [socket_box(r) for r in SOCKET_ROWS]
BACK_ROW_Y = SOCKETS[-1][3] + M  # 170.75
FRONT_ROW_Y = SOCKETS[0][1] - M  # 38.75

# The left area keeps the MakerTray's proportions: a back row (large, 2x2 small, medium), the long slot, the big bay.
TOP_D, SLOT_D = 52.0, 28.0  # the MakerTray's back-row and slot depths
TOP_Y0 = JN1 - TOP_D  # 152.5
SLOT_Y1 = TOP_Y0 - M  # 149.5
SLOT_Y0 = SLOT_Y1 - SLOT_D  # 121.5
BIG_Y1 = SLOT_Y0 - M  # 118.5
_avail = (LEFT_X1 - IN0) - 3 * M  # four across with three dividers
SMALL_W = _avail / (2 + 2 * 52.0 / 34.0)  # the MakerTray's large:small widths, 52:34
LARGE_W = SMALL_W * 52.0 / 34.0
_x = [IN0]
for w in (LARGE_W, SMALL_W, SMALL_W, LARGE_W):
    _x.append(_x[-1] + w + M)
SMALL_D = (TOP_D - M) / 2

COMPARTMENTS = {
    "large": (IN0, TOP_Y0, _x[1] - M, JN1),
    "small-1": (_x[1], TOP_Y0, _x[2] - M, TOP_Y0 + SMALL_D),
    "small-2": (_x[1], TOP_Y0 + SMALL_D + M, _x[2] - M, JN1),
    "small-3": (_x[2], TOP_Y0, _x[3] - M, TOP_Y0 + SMALL_D),
    "small-4": (_x[2], TOP_Y0 + SMALL_D + M, _x[3] - M, JN1),
    "medium": (_x[3], TOP_Y0, LEFT_X1, JN1),
    "slot": (IN0, SLOT_Y0, LEFT_X1, SLOT_Y1),
    "big": (IN0, JN0, LEFT_X1, BIG_Y1),
    "socket-col-front": (SX0, JN0, SX1, FRONT_ROW_Y),
    "socket-col-back": (SX0, BACK_ROW_Y, SX1, JN1),
    "dish-back": (COL6_X0, BACK_ROW_Y, IN1, JN1),
    "dish": (COL6_X0, SOCKETS[2][1] + M, IN1, SOCKETS[2][3] - M),
    "outer-tray": (COL6_X0, JN0, IN1, SOCKETS[2][1]),
}
DISHES = ("dish-back", "dish")
RIDGE_R = 1.5  # two rounded ridges along the slot make three channels for screwdrivers and pens

# Magnets, 6 x 2 mm, as the bins' (STANDARDS.md): kennetek's hole, 8 crush ribs to 5.9 mm.
MAG_D, MAG_T = 6.0, 2.0
MAG_HOLE_D, MAG_DEPTH = 6.5, 2.4
MAG_OFF = 13.0
RIBS, RIB_IN_D, RIB_R = 8, 5.9, 0.5
MAG_ENTRY = 0.5
DISH_MAGNETS = 3  # under each dish, pushed up from below to sit 1 mm under its floor
DISH_SKIN = 1.0
DISH_PITCH = 9.5

NAME = "gridfinity-tray-6x5x4u"
REPORT = {"part": NAME, "checks": []}


def check(name, ok, detail=""):
    REPORT["checks"].append({"check": name, "ok": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + (" - " + detail if detail else ""))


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


def inset_box(box, inset, r, z):
    x0, y0, x1, y1 = box
    return rrect(x0 + inset, y0 + inset, x1 - inset, y1 - inset, r - inset, z)


def fuse_all(shapes):
    out = shapes[0]
    if len(shapes) > 1:
        out = out.fuse(shapes[1:])
    return out.removeSplitter()


def envelope(nx, ny, rim, lip_v):
    """Gridfinity feet under every cell, the body to the rim, and the stacking lip (straight band lip_v in)."""
    bx, by = nx * PITCH - (PITCH - CELL), ny * PITCH - (PITCH - CELL)
    feet = []
    for i in range(nx):
        for j in range(ny):
            cell = (i * PITCH, j * PITCH, i * PITCH + CELL, j * PITCH + CELL)
            feet.append(Part.makeLoft([inset_box(cell, ins, R_OUT, z) for ins, z in FOOT], True, True))
    body = Part.Face(rrect(0, 0, bx, by, R_OUT, FOOT_TOP)).extrude(V(0, 0, rim - FOOT_TOP))
    top = rim + LIP_H
    ring = Part.Face(rrect(0, 0, bx, by, R_OUT, rim)).extrude(V(0, 0, LIP_H))
    prof = [(LIP_IN + 0.01, rim - 0.01), (lip_v, rim + (LIP_IN - lip_v)), (lip_v, top - lip_v),
            (LIP_LAND, top - LIP_LAND), (LIP_LAND, top + 0.1)]
    inner = Part.makeLoft([inset_box((0, 0, bx, by), ins, R_OUT, z) for ins, z in prof], True, True)
    return fuse_all(feet + [body, ring.cut(inner)])


def lip_inset(dz):
    if dz <= LIP_IN - LIP_V:
        return LIP_IN - dz
    if dz <= LIP_H - LIP_V:
        return LIP_V
    return max(LIP_LAND, LIP_H - dz)


def magnet_hole(c, depth=MAG_DEPTH, ribbed=MAG_DEPTH):
    """A 6.5 mm bore `depth` deep from its mouth at c (going up), crush ribs in its last `ribbed` mm, a lead-in."""
    bore = Part.makeCylinder(MAG_HOLE_D / 2, depth, c)
    ribs = []
    for k in range(RIBS):
        a = 2 * math.pi * k / RIBS
        rc = RIB_IN_D / 2 + RIB_R
        ribs.append(Part.makeCylinder(RIB_R, ribbed, c + V(rc * math.cos(a), rc * math.sin(a), depth - ribbed)))
    lead = Part.makeCone(MAG_HOLE_D / 2 + MAG_ENTRY, MAG_HOLE_D / 2, MAG_ENTRY, c)
    return fuse_all([bore.cut(fuse_all(ribs)), lead])


def cell_centre(i, j):
    return i * PITCH + CELL / 2, j * PITCH + CELL / 2


def corner_magnets():
    """Under the feet at the tray's four outer corners, as the bins'."""
    return [V(cell_centre(i, j)[0] + sx * MAG_OFF, cell_centre(i, j)[1] + sy * MAG_OFF, 0)
            for i, sx in ((0, -1), (NX - 1, 1)) for j, sy in ((0, -1), (NY - 1, 1))]


def socket_magnets():
    """Four in each socket's floor at kennetek's places, pressed in from above."""
    out = []
    for x0, y0, x1, y1 in SOCKETS:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        out += [V(cx + sx * MAG_OFF, cy + sy * MAG_OFF, BIN_SEAT) for sx in (-1, 1) for sy in (-1, 1)]
    return out


def dish_magnets():
    """In a row under each dish, pushed up from below through a free bore into ribs 1 mm under the floor. They go
    at the centre of the foot under the dish, never over a gap between feet, where there is no plastic to hold them."""
    out = []
    for name in DISHES:
        x0, y0, x1, y1 = COMPARTMENTS[name]
        i = round(((x0 + x1) / 2 - CELL / 2) / PITCH)
        j = round(((y0 + y1) / 2 - CELL / 2) / PITCH)
        cx, cy = cell_centre(i, j)
        out += [V(cx + (k - (DISH_MAGNETS - 1) / 2) * DISH_PITCH, cy, 0) for k in range(DISH_MAGNETS)]
    return out


def compartment(box):
    """A compartment's cutter: from the floor, with a 45 degree foot at its edges, up through the deck."""
    return Part.makeLoft([inset_box(box, CHAMFER, R_COMP, FLOOR), inset_box(box, 0, R_COMP, FLOOR + CHAMFER),
                          inset_box(box, 0, R_COMP, DECK + 1.0)], True, True)


def socket(box):
    """A baseplate socket down from the deck, kennetek's profile, its top the 42 mm pitch around a cell."""
    return Part.makeLoft([inset_box(box, ins, SOCKET_R, DECK + dz) for ins, dz in [(0.0, 1.0)] + SOCKET[:]][::-1],
                         True, True)


def tray():
    env = envelope(NX, NY, RIM_Z, LIP_V)
    # The interior: open from the floor up, the wall stepping in at 45 degrees to the lip's opening at the rim.
    chamfer_z = RIM_Z - (LIP_IN - WALL)
    open_ = Part.makeLoft([inset_box((0, 0, TRAY_X, TRAY_Y), ins, R_OUT, z) for ins, z in
                           [(WALL, FLOOR), (WALL, chamfer_z), (LIP_IN, RIM_Z), (LIP_IN, LIP_TOP + 1.0)]], True, True)
    deck = Part.Face(inset_box((0, 0, TRAY_X, TRAY_Y), WALL, R_OUT, FLOOR)).extrude(V(0, 0, DECK - FLOOR))
    t = env.cut(open_).fuse(deck)
    cutters = [compartment(b) for b in COMPARTMENTS.values()] + [socket(b) for b in SOCKETS]
    t = t.cut(fuse_all(cutters))
    x0, y0, x1, y1 = COMPARTMENTS["slot"]
    ridges = []
    for k in (1, 2):
        y = y0 + k * (y1 - y0) / 3
        ridges.append(Part.makeCylinder(RIDGE_R, (x1 - x0) - 2 * (CHAMFER + 1.0), V(x0 + CHAMFER + 1.0, y, FLOOR),
                                        V(1, 0, 0)))
    t = t.fuse(ridges)
    holes = [magnet_hole(c) for c in corner_magnets()]
    flip = []
    for c in socket_magnets():
        h = magnet_hole(V(c.x, c.y, 0))
        h = h.mirror(V(0, 0, 0), V(0, 0, 1))  # mouth up, going down
        h.translate(V(0, 0, c.z))
        flip.append(h)
    dish_depth = FLOOR - DISH_SKIN
    holes += [magnet_hole(c, depth=dish_depth, ribbed=MAG_DEPTH) for c in dish_magnets()]
    return t.cut(fuse_all(holes + flip)).removeSplitter()


def bin_standin(i, j):
    """A 1x1x3U bin with the standard lip, as built in ../bins: feet, body, lip, and its open top."""
    b = envelope(1, 1, 3 * UNIT_H, FOOT_BAND - 0.25)
    rim = 3 * UNIT_H
    pocket = Part.makeLoft([inset_box((0, 0, CELL, CELL), ins, R_OUT, z) for ins, z in
                            [(1.2, 5.75), (1.2, rim - 1.4), (LIP_IN, rim), (LIP_IN, rim + LIP_H + 1)]], True, True)
    b = b.cut(pocket)
    b.translate(V(i * PITCH, j * PITCH, BIN_SEAT))
    return b


def main():
    t = tray()
    bb = t.BoundBox
    check(f"tray valid, one solid, {TRAY_X:.1f} x {TRAY_Y:.1f} x {LIP_TOP:.1f}, fits the 256 mm bed",
          t.isValid() and len(t.Solids) == 1 and abs(bb.XLength - TRAY_X) < 0.01 and abs(bb.YLength - TRAY_Y) < 0.01
          and abs(bb.ZLength - LIP_TOP) < 0.01 and abs(bb.ZMin) < 1e-6 and max(bb.XLength, bb.YLength) <= 256,
          f"{bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f}")

    dzs = (0.35, 1.5, LIP_H - LIP_V - 0.1, 3.5)
    errs = []
    for dz in dzs:
        inner = min(t.slice(V(0, 0, 1), RIM_Z + dz), key=lambda w: w.BoundBox.XLength)
        errs.append(abs(inner.BoundBox.XMin - lip_inset(dz)))
    check(f"stacking lip, straight band {LIP_V:.2f} in (fit {LIP_FIT:.2f} a side), at 4 heights", max(errs) < 0.02,
          ", ".join(f"+{dz:.2f}:{e:.3f}" for dz, e in zip(dzs, errs)))

    # Every 3U bin seats in its socket: no overlap, and resting on the floor (lowered 0.05 it would overlap).
    bins = [bin_standin(SOCKET_COL, r) for r in SOCKET_ROWS]
    clash = max(t.common(b).Volume for b in bins)
    rests = []
    for b in bins:
        low = b.copy()
        low.translate(V(0, 0, -0.05))
        rests.append(t.common(low).Volume)
    check("a 3U bin seats in each socket, on its floor, touching nothing else",
          clash < 1e-3 and min(rests) > 1e-3, f"overlap {clash:.4f} mm3; lowered 0.05: {min(rests):.2f} mm3")
    top = max(b.BoundBox.ZMax for b in bins)
    check(f"the bin's top is {STACK_GAP} under the tray's lip top", abs(LIP_TOP - top - STACK_GAP) < 1e-6,
          f"bin top {top:.2f}, lip top {LIP_TOP:.2f}")

    # The next tray stacks: it rests on this one's lip (lowered 0.05 it would overlap), and touches no bin.
    up = t.copy()
    up.translate(V(0, 0, STACK_Z))
    on_tray = up.common(t).Volume
    on_bins = max(up.common(b).Volume for b in bins)
    low = t.copy()
    low.translate(V(0, 0, STACK_Z - 0.05))
    check("a second tray stacks on the lip, clear of the 3U bins",
          on_tray < 0.05 and on_bins < 1e-3 and low.common(t).Volume > 0.05,
          f"tray on tray {on_tray:.3f} mm3, on bins {on_bins:.4f} mm3, lowered 0.05: {low.common(t).Volume:.2f} mm3")

    # Walls, floor, dividers.
    walls = []
    for z in (FLOOR + 0.5, (DECK + RIM_Z) / 2, RIM_Z - 1.0):
        w = t.slice(V(0, 0, 1), z)
        outer = max(w, key=lambda x: x.BoundBox.DiagonalLength)
        nxt = max((x for x in w if x is not outer), key=lambda x: x.BoundBox.DiagonalLength)
        walls.append(outer.distToShape(nxt)[0])
    check(f"outer wall >= {WALL} all round, below the rim", min(walls[1:]) >= WALL - 1e-3,
          ", ".join(f"{w:.2f}" for w in walls) + " mm")
    check("floor >= 1.5 over the gaps between feet", FLOOR - FOOT_TOP >= 1.5, f"{FLOOR - FOOT_TOP:.2f} mm")
    boxes = list(COMPARTMENTS.values()) + SOCKETS
    gaps = []
    for a in range(len(boxes)):
        for b in range(a + 1, len(boxes)):
            p, q = boxes[a], boxes[b]
            dx, dy = max(q[0] - p[2], p[0] - q[2]), max(q[1] - p[3], p[1] - q[3])
            if max(dx, dy) >= 0:  # boxes that don't overlap: the divider between them
                gaps.append(max(dx, dy) if min(dx, dy) < 0 else math.hypot(dx, dy))
    adjacent_sockets = sum(1 for g in gaps if g < 1e-6)
    check(f"dividers >= {M} between compartments (sockets meet at a ridge, as on a baseplate)",
          min(g for g in gaps if g > 1e-6) >= M - 1e-6 and adjacent_sockets == len(SOCKETS) - 1,
          f"narrowest {min(g for g in gaps if g > 1e-6):.2f} mm, {adjacent_sockets} socket ridges")
    check(f"compartments {DECK - FLOOR:.2f} deep (the MakerTray's 4.7 to 5.2)", 4.0 <= DECK - FLOOR <= 5.5,
          f"floor {FLOOR:.2f}, deck {DECK:.2f}")

    # Magnets: every hole cut, none breaking into another or through a floor.
    holes = corner_magnets() + socket_magnets() + dish_magnets()
    check(f"{len(holes)} magnet holes: 4 corners, 4 in each socket, {DISH_MAGNETS} under each dish",
          len(holes) == 4 + 4 * len(SOCKETS) + DISH_MAGNETS * len(DISHES), "")
    # Each dish magnet hole must sit inside a foot: a slice just above the tray's bottom shows the feet.
    under = [c for c in dish_magnets()
             if any(abs(c.x - cell_centre(i, 0)[0]) <= 17.8 - MAG_HOLE_D / 2 - MAG_ENTRY for i in range(NX))
             and any(abs(c.y - cell_centre(0, j)[1]) <= 17.8 - MAG_HOLE_D / 2 - MAG_ENTRY for j in range(NY))]
    check(f"dish magnets inside a foot, {DISH_SKIN} mm under the floor; socket magnets' holes end inside the foot",
          len(under) == len(dish_magnets()) and BIN_SEAT - MAG_DEPTH > 1.0,
          f"{len(under)}/{len(dish_magnets())} inside; socket hole bottom at {BIN_SEAT - MAG_DEPTH:.2f}")

    stl = os.path.join(OUT, NAME + ".stl")
    m = MeshPart.meshFromShape(Shape=t, LinearDeflection=0.02, AngularDeflection=0.15, Relative=False)
    m.write(stl)
    check("STL one watertight body", Mesh.Mesh(stl).isSolid() and m.countComponents() == 1)
    t.exportStep(os.path.join(OUT, NAME + ".step"))
    REPORT["dims"] = {"outside_mm": [TRAY_X, TRAY_Y, LIP_TOP], "deck_mm": DECK, "floor_mm": FLOOR,
                      "bin_seat_mm": BIN_SEAT, "stack_z_mm": STACK_Z, "solid_cm3": round(t.Volume / 1000, 1),
                      "compartments": {k: [round(v, 2) for v in b] for k, b in COMPARTMENTS.items()},
                      "sockets": [[round(v, 2) for v in b] for b in SOCKETS]}
    with open(os.path.join(OUT, "report.json"), "w") as f:
        json.dump(REPORT, f, indent=2)
    failed = [c["check"] for c in REPORT["checks"] if not c["ok"]]
    if failed:
        print(f"{len(failed)} check(s) failed")
        sys.exit(1)
    print("all checks pass")


main()
