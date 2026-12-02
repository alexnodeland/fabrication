"""A stackable 6x5 Gridfinity project tray whose Gridfinity sockets take 3U bins, and still stacks with them in.

Run headless:
    /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build.py
    HOLLOW_FEET=0 freecadcmd build.py        # solid feet (heavier; the bottom grips the bed more)

Writes out/gridfinity-tray-6x5.stl and .step, and out/report.json; exits 1 if any check fails.

The tray is itself a big Gridfinity bin: Gridfinity feet underneath, our stacking lip along the sides and back, a
shallow organiser inside. Its layout follows the Rugged Ultimate MakerTray's (MakerWorld 1356496): measured from that
file, rebuilt here from scratch, none of its geometry used. Like it: a back row of compartments, a ridged slot, a big
bay, a right column of three Gridfinity spots over two magnet trays, scoops at the front of the bay and the front
magnet tray, a front wall cut down and chamfered, a lattice in the walls, and Gridfinity feet under every cell. What's
ours: it is tall enough (36.9 mm instead of 23) that a 3U bin stands in a socket under the next tray, and its spots
are real Gridfinity sockets.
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

# The tray: the MakerTray's footprint, with Gridfinity feet under every cell (Alex, 2026-12-02: "the whole bottom
# should be gridfinity compatible").
NX, NY = 6, 5
TRAY_X = NX * PITCH - (PITCH - CELL)  # 251.5: fits the X2D's 256 mm bed
TRAY_Y = NY * PITCH - (PITCH - CELL)  # 209.5
WALL = 2.0  # the outer wall below the rim: a tray is big, so thicker than a bin's 1.2
FLOOR = 6.5  # the compartments' floor, as the MakerTray's (6.5 to 7.0); 1.75 over the gaps between feet
DECK = 11.35  # the dividers' top (the MakerTray's 11.7): compartments 4.85 deep
LIP_FIT = float(os.environ.get("LIP_FIT", "0.05"))  # our standard stacking fit (STANDARDS.md)
LIP_V = FOOT_BAND - LIP_FIT
# Where the tray above sits, over the rim: our lip stops at a 0.5 mm flat land, which a foot's top chamfer meets at
# the rim + 0.15 (STANDARDS.md).
STACK_OVER_RIM = LIP_H - FOOT_TOP + LIP_LAND  # 0.15

# The sockets are in the right edge column, inset from the walls like the MakerTray's spots, so they can't line up
# with the feet of the tray above, and with feet under every cell they can't sink below the floor either. Their tops
# are the deck, and the tray is as tall as a 3U bin standing in one needs to stay under the next tray.
BIN_H = 3 * UNIT_H + LIP_H  # 25.4
BIN_CLEAR = 0.5  # between a 3U bin's top and the bottom of the tray above
SOCKET_TOP = DECK
BIN_SEAT = SOCKET_TOP - SOCKET_DEPTH  # 6.7: a bin's bottom, on the socket's floor; 1.95 over the gaps between feet
RIM_Z = math.ceil((BIN_SEAT + BIN_H + BIN_CLEAR - STACK_OVER_RIM) * 10) / 10  # 32.5
LIP_TOP = RIM_Z + LIP_H  # 36.9
STACK_Z = RIM_Z + STACK_OVER_RIM  # 32.65

# Front: the wall cut down to FRONT_H, the side walls chamfered down to it at 45 degrees, scoops behind it.
FRONT_H = FLOOR + 8.7  # 15.2: the MakerTray's front wall is 8.7 over its floor
FRONT_D = WALL + 3.0  # the front wall's flat top, 5 mm deep as the MakerTray's
SCOOP_R = FRONT_H - FLOOR  # 8.7: a quarter round from the wall's top down to the floor

# The wall lattice: staggered diamonds through the side and back walls, between a solid band and the lip.
LAT_Z0, LAT_Z1 = DECK + 2.0, RIM_Z - 1.5  # 13.35 .. 26.5: under the wall's 45 degree step to the lip
LAT_PITCH = 6.0  # along the wall; rows LAT_PITCH / 2 apart, alternate rows offset by half a pitch
LAT_HALF = 2.2  # a diamond's half-diagonal: bars between them (6/2 - 2.2) * sqrt 2 = 1.13 mm wide
LAT_END = 10.0  # no holes within this of a corner, or of where the side walls are chamfered down

HOLLOW_FEET = os.environ.get("HOLLOW_FEET", "1") == "1"  # feet as 1.2 mm shells, open underneath (lighter)
FOOT_SHELL = 1.2

# Layout, in mm from the tray's front-left corner (x right, y back). Columns are cells 0..5, rows 0..4.
M = 3.0  # frame and dividers
R_COMP = 3.0
CHAMFER = 1.5  # a 45 degree foot at each compartment's floor edge, so parts slide out
IN0, IN1 = WALL + M, TRAY_X - WALL - M  # 5.0 .. 246.5
JN0, JN1 = WALL + M, TRAY_Y - WALL - M  # 5.0 .. 204.5
EDGE_GAP = 1.0  # between the sockets' well and the inside of the wall
COL_X1 = TRAY_X - WALL - EDGE_GAP  # 248.5: the right column's outer edge
COL_X0 = COL_X1 - PITCH  # 206.5: one 42 mm socket wide
WELL_Y1 = TRAY_Y - WALL - EDGE_GAP  # 206.5
SOCKETS = [(COL_X0, WELL_Y1 - (k + 1) * PITCH, COL_X1, WELL_Y1 - k * PITCH) for k in range(3)]  # back to front
WELL = (COL_X0, SOCKETS[-1][1], COL_X1, WELL_Y1)  # the sockets together: 206.5, 80.5 .. 248.5, 206.5
LEFT_X1 = COL_X0 - M  # 203.5: the main area's right edge
MAG_TRAY_D = (WELL[1] - M - JN0 - M) / 2  # two magnet trays in front of the well

# The main area keeps the MakerTray's proportions: a back row (large, 2x2 small, medium), the slot, the big bay.
TOP_D, SLOT_D = 52.0, 28.0  # the MakerTray's back-row and slot depths
TOP_Y0 = JN1 - TOP_D  # 152.5
SLOT_Y1 = TOP_Y0 - M
SLOT_Y0 = SLOT_Y1 - SLOT_D
BIG_Y1 = SLOT_Y0 - M
_avail = (LEFT_X1 - IN0) - 3 * M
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
    "magnet-back": (COL_X0, JN0 + MAG_TRAY_D + M, COL_X1, WELL[1] - M),
    "magnet-front": (COL_X0, JN0, COL_X1, JN0 + MAG_TRAY_D),
}
SCOOPED = ("big", "magnet-front")  # the compartments that meet the front
MAGNET_TRAYS = ("magnet-back", "magnet-front")
RIDGES, RIDGE_R, RIDGE_UP = 3, 1.2, 0.8  # low rounded ridges along the slot, as the MakerTray's

# Magnets, 6 x 2 mm, as the bins' (STANDARDS.md): kennetek's hole, 8 crush ribs to 5.9 mm.
MAG_HOLE_D, MAG_DEPTH = 6.5, 2.4
MAG_OFF = 13.0
RIBS, RIB_IN_D, RIB_R = 8, 5.9, 0.5
MAG_ENTRY = 0.5
TRAY_MAGNETS = 3  # under each magnet tray, pushed up from below to sit 1 mm under its floor
TRAY_SKIN = 1.0
TRAY_MAG_PITCH = 9.5

NAME = "gridfinity-tray-6x5"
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


def foot(box, profile=FOOT):
    return Part.makeLoft([inset_box(box, ins, R_OUT, z) for ins, z in profile], True, True)


def cell_box(i, j):
    return (i * PITCH, j * PITCH, i * PITCH + CELL, j * PITCH + CELL)


def cell_centre(i, j):
    return i * PITCH + CELL / 2, j * PITCH + CELL / 2


def corner_magnets():
    """Under the feet at the tray's four outer corners, as the bins'."""
    return [V(cell_centre(i, j)[0] + sx * MAG_OFF, cell_centre(i, j)[1] + sy * MAG_OFF, 0)
            for i, sx in ((0, -1), (NX - 1, 1)) for j, sy in ((0, -1), (NY - 1, 1))]


def socket_magnets():
    """Four in each socket's floor at kennetek's places, pressed in from above, as the MakerTray's spots have."""
    out = []
    for x0, y0, x1, y1 in SOCKETS:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        out += [V(cx + sx * MAG_OFF, cy + sy * MAG_OFF, BIN_SEAT) for sx in (-1, 1) for sy in (-1, 1)]
    return out


def tray_magnets():
    """In a row under each magnet tray, at the centre of the foot below it, pushed up from below."""
    out = []
    for name in MAGNET_TRAYS:
        x0, y0, x1, y1 = COMPARTMENTS[name]
        i = round(((x0 + x1) / 2 - CELL / 2) / PITCH)
        j = round(((y0 + y1) / 2 - CELL / 2) / PITCH)
        cx, cy = cell_centre(i, j)
        out += [V(cx + (k - (TRAY_MAGNETS - 1) / 2) * TRAY_MAG_PITCH, cy, 0) for k in range(TRAY_MAGNETS)]
    return out


def magnet_cells():
    """The cells with a magnet hole in or over their foot: those feet stay solid."""
    return {(int(c.x // PITCH), int(c.y // PITCH)) for c in corner_magnets() + tray_magnets() + socket_magnets()}


def feet():
    return [foot(cell_box(i, j)) for i in range(NX) for j in range(NY)]


def hollows():
    """1.2 mm shells: each plain foot hollowed from below, its ceiling at the foot's top, under the floor."""
    out = []
    for i in range(NX):
        for j in range(NY):
            if (i, j) in magnet_cells():
                continue
            prof = [(ins + FOOT_SHELL, z) for ins, z in FOOT[:-1]] + [(FOOT_SHELL, FOOT_TOP)]
            prof = [(prof[0][0], -1.0)] + prof
            out.append(foot(cell_box(i, j), prof))
    return out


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


def compartment(box):
    """A compartment's cutter: from the floor, with a 45 degree foot at its edges, up through the deck."""
    return Part.makeLoft([inset_box(box, CHAMFER, R_COMP, FLOOR), inset_box(box, 0, R_COMP, FLOOR + CHAMFER),
                          inset_box(box, 0, R_COMP, DECK + 1.0)], True, True)


def socket(box):
    """A baseplate socket down from SOCKET_TOP, kennetek's profile, its top the 42 mm pitch around a bin."""
    secs = [(0.0, 1.0)] + SOCKET
    return Part.makeLoft([inset_box(box, ins, SOCKET_R, SOCKET_TOP + dz) for ins, dz in secs][::-1], True, True)


def front_cut():
    """Everything over the front wall's height in front, and a 45 degree chamfer back up to the full height."""
    rise = LIP_TOP + 2.0 - FRONT_H
    pts = [V(0, -1.0, FRONT_H), V(0, FRONT_D, FRONT_H), V(0, FRONT_D + rise, FRONT_H + rise), V(0, -1.0, FRONT_H + rise)]
    face = Part.Face(Part.makePolygon(pts + [pts[0]]))
    face.translate(V(-1.0, 0, 0))
    return face.extrude(V(TRAY_X + 2.0, 0, 0))


def scoop(box):
    """A quarter round behind the front wall, from its top down to the floor, across the compartment."""
    x0, _, x1, _ = box
    x0, x1 = x0 + R_COMP, x1 - R_COMP
    block = Part.makeBox(x1 - x0, FRONT_D + SCOOP_R - WALL, FRONT_H - FLOOR + 0.01, V(x0, WALL, FLOOR - 0.01))
    hollow = Part.makeCylinder(SCOOP_R, x1 - x0 + 2, V(x0 - 1, FRONT_D + SCOOP_R, FLOOR + SCOOP_R), V(1, 0, 0))
    return block.cut(hollow)


def diamond(c, axis):
    """A diamond hole through a wall: a square turned 45 degrees in the wall's plane, `axis` through the wall."""
    a = LAT_HALF
    if axis == "x":  # through the left or right wall, the diamond in the y-z plane
        pts = [V(0, c.y - a, c.z), V(0, c.y, c.z - a), V(0, c.y + a, c.z), V(0, c.y, c.z + a)]
        d = V(WALL + 2.0, 0, 0)
        shift = V(c.x - 1.0, 0, 0)
    else:  # through the back wall, the diamond in the x-z plane
        pts = [V(c.x - a, 0, c.z), V(c.x, 0, c.z - a), V(c.x + a, 0, c.z), V(c.x, 0, c.z + a)]
        d = V(0, WALL + 2.0, 0)
        shift = V(0, c.y - 1.0, 0)
    face = Part.Face(Part.makePolygon(pts + [pts[0]]))
    face.translate(shift)
    return face.extrude(d)


def lattice_holes():
    """Staggered rows of diamonds in the left, right and back walls, clear of the corners and the front chamfer."""
    rows = []
    z = LAT_Z0 + LAT_HALF
    k = 0
    while z + LAT_HALF <= LAT_Z1 + 1e-9:
        rows.append((z, k % 2))
        z += LAT_PITCH / 2
        k += 1
    holes = []
    side_y0 = FRONT_D + (LIP_TOP - FRONT_H) + LAT_END  # past the chamfer down to the front wall
    for z, odd in rows:
        y = side_y0 + odd * LAT_PITCH / 2
        while y <= TRAY_Y - LAT_END:
            holes += [diamond(V(0.0, y, z), "x"), diamond(V(TRAY_X - WALL, y, z), "x")]
            y += LAT_PITCH
        x = LAT_END + odd * LAT_PITCH / 2
        while x <= TRAY_X - LAT_END:
            holes.append(diamond(V(x, TRAY_Y - WALL, z), "y"))
            x += LAT_PITCH
    return holes, rows


def tray():
    body = Part.Face(rrect(0, 0, TRAY_X, TRAY_Y, R_OUT, FOOT_TOP)).extrude(V(0, 0, RIM_Z - FOOT_TOP))
    ring = Part.Face(rrect(0, 0, TRAY_X, TRAY_Y, R_OUT, RIM_Z)).extrude(V(0, 0, LIP_H))
    prof = [(LIP_IN + 0.01, RIM_Z - 0.01), (LIP_V, RIM_Z + (LIP_IN - LIP_V)), (LIP_V, LIP_TOP - LIP_V),
            (LIP_LAND, LIP_TOP - LIP_LAND), (LIP_LAND, LIP_TOP + 0.1)]
    inner = Part.makeLoft([inset_box((0, 0, TRAY_X, TRAY_Y), ins, R_OUT, z) for ins, z in prof], True, True)
    t = fuse_all(feet() + [body, ring.cut(inner)])
    # The interior: open from the floor up, the wall stepping in at 45 degrees to the lip's opening at the rim.
    chamfer_z = RIM_Z - (LIP_IN - WALL)
    open_ = Part.makeLoft([inset_box((0, 0, TRAY_X, TRAY_Y), ins, R_OUT, z) for ins, z in
                           [(WALL, FLOOR), (WALL, chamfer_z), (LIP_IN, RIM_Z), (LIP_IN, LIP_TOP + 1.0)]], True, True)
    deck = Part.Face(inset_box((0, 0, TRAY_X, TRAY_Y), WALL, R_OUT, FLOOR)).extrude(V(0, 0, DECK - FLOOR))
    t = t.cut(open_).fuse(deck)
    t = t.fuse([scoop(COMPARTMENTS[n]) for n in SCOOPED] + [front_block()])
    cutters = [compartment(b) for b in COMPARTMENTS.values()] + [socket(b) for b in SOCKETS]
    t = t.cut(fuse_all(cutters))
    t = t.fuse([scoop(COMPARTMENTS[n]) for n in SCOOPED])  # the compartments' cutters took the scoops' ends
    x0, y0, x1, y1 = COMPARTMENTS["slot"]
    ridges = []
    for k in range(1, RIDGES + 1):
        y = y0 + k * (y1 - y0) / (RIDGES + 1)
        ridges.append(Part.makeCylinder(RIDGE_R, (x1 - x0) - 2 * (CHAMFER + 1.0),
                                        V(x0 + CHAMFER + 1.0, y, FLOOR + RIDGE_UP - RIDGE_R), V(1, 0, 0)))
    t = t.fuse(ridges)
    t = t.cut(front_cut())
    holes, _ = lattice_holes()
    t = t.cut(Part.makeCompound(holes))
    mags = [magnet_hole(c) for c in corner_magnets()]
    mags += [magnet_hole(c, depth=FLOOR - TRAY_SKIN, ribbed=MAG_DEPTH) for c in tray_magnets()]
    for c in socket_magnets():  # mouth up, from the socket's floor down
        h = magnet_hole(V(c.x, c.y, 0)).mirror(V(0, 0, 0), V(0, 0, 1))
        h.translate(V(0, 0, c.z))
        mags.append(h)
    t = t.cut(fuse_all(mags))
    if HOLLOW_FEET:
        t = t.cut(fuse_all(hollows()))
    return t.removeSplitter()


def front_block():
    """The front wall, solid from the floor to its top, across the inside, so the scoops have a wall behind them."""
    return Part.makeBox(TRAY_X - 2 * WALL, FRONT_D - WALL, FRONT_H - FLOOR, V(WALL, WALL, FLOOR))


def bin_standin(box):
    """A 1x1x3U bin with the standard lip, as built in ../bins, in a socket's box: its open top included."""
    rim = 3 * UNIT_H
    b = fuse_all([foot((0, 0, CELL, CELL)),
                  Part.Face(rrect(0, 0, CELL, CELL, R_OUT, FOOT_TOP)).extrude(V(0, 0, rim - FOOT_TOP))])
    ring = Part.Face(rrect(0, 0, CELL, CELL, R_OUT, rim)).extrude(V(0, 0, LIP_H))
    lip = [(LIP_IN + 0.01, rim - 0.01), (1.9, rim + 0.7), (1.9, rim + 2.5), (LIP_LAND, rim + 3.9),
           (LIP_LAND, rim + LIP_H + 0.1)]
    b = b.fuse(ring.cut(Part.makeLoft([inset_box((0, 0, CELL, CELL), i, R_OUT, z) for i, z in lip], True, True)))
    pocket = Part.makeLoft([inset_box((0, 0, CELL, CELL), ins, R_OUT, z) for ins, z in
                            [(1.2, 5.75), (1.2, rim - 1.4), (LIP_IN, rim), (LIP_IN, rim + LIP_H + 1)]], True, True)
    b = b.cut(pocket)
    b.translate(V(box[0] + 0.25, box[1] + 0.25, BIN_SEAT))
    return b


def probe(t, x, y0, y1, z):
    """The solid's extent along y at (x, z), from a thin bar between y0 and y1: (ymin, ymax) or None."""
    bar = Part.makeBox(0.1, y1 - y0, 0.02, V(x - 0.05, y0, z - 0.01))
    c = t.common(bar)
    return None if c.Volume < 1e-6 else (c.BoundBox.YMin, c.BoundBox.YMax)


def main():
    t = tray()
    bb = t.BoundBox
    check(f"tray valid, one solid, {TRAY_X:.1f} x {TRAY_Y:.1f} x {LIP_TOP:.1f}, fits the 256 mm bed",
          t.isValid() and len(t.Solids) == 1 and abs(bb.XLength - TRAY_X) < 0.01 and abs(bb.YLength - TRAY_Y) < 0.01
          and abs(bb.ZLength - LIP_TOP) < 0.01 and abs(bb.ZMin) < 1e-6 and max(bb.XLength, bb.YLength) <= 256,
          f"{bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f}")

    # The lip along the back wall, between the lattice's columns of holes (above the lattice anyway).
    errs = []
    dzs = (0.35, 1.5, LIP_H - LIP_V - 0.1, 3.5)
    for dz in dzs:
        ext = probe(t, TRAY_X / 2, TRAY_Y - 6.0, TRAY_Y + 1.0, RIM_Z + dz)
        errs.append(9.9 if ext is None else abs((TRAY_Y - ext[0]) - lip_inset(dz)))
    check(f"stacking lip along the back, straight band {LIP_V:.2f} in (fit {LIP_FIT:.2f} a side)", max(errs) < 0.02,
          ", ".join(f"+{dz:.2f}:{e:.3f}" for dz, e in zip(dzs, errs)))

    bins = [bin_standin(b) for b in SOCKETS]
    clash = max(t.common(b).Volume for b in bins)
    rests = []
    for b in bins:
        low = b.copy()
        low.translate(V(0, 0, -0.05))
        rests.append(t.common(low).Volume)
    check("a 3U bin seats in each socket, on its floor, touching nothing else",
          clash < 1e-3 and min(rests) > 1e-3, f"overlap {clash:.4f} mm3; lowered 0.05: {min(rests):.2f} mm3")
    top = max(b.BoundBox.ZMax for b in bins)
    check(f"a 3U bin's top is at least {BIN_CLEAR} under the next tray's bottom", STACK_Z - top >= BIN_CLEAR - 1e-6,
          f"bin top {top:.2f}, next tray from {STACK_Z:.2f}: {STACK_Z - top:.2f} mm")

    up = t.copy()
    up.translate(V(0, 0, STACK_Z))
    on_tray = up.common(t).Volume
    on_bins = max(up.common(b).Volume for b in bins)
    low = t.copy()
    low.translate(V(0, 0, STACK_Z - 0.05))
    rest = low.common(t).Volume
    check("a second tray stacks on the lip (sides and back), clear of the 3U bins",
          on_tray < 0.05 and on_bins < 1e-3 and rest > 0.05,
          f"tray on tray {on_tray:.3f} mm3, on bins {on_bins:.4f} mm3, lowered 0.05: {rest:.2f} mm3")

    # The front: cut down to FRONT_H, with a scoop behind it into the big bay and the front magnet tray.
    mid = (COMPARTMENTS["big"][0] + COMPARTMENTS["big"][2]) / 2
    front_top = probe(t, mid, -1.0, FRONT_D + 0.5, FRONT_H - 0.05) is not None and \
        probe(t, mid, -1.0, FRONT_D + 0.5, FRONT_H + 0.05) is None
    s = FRONT_D + SCOOP_R * (1 - math.cos(math.radians(45)))  # halfway round the scoop: solid under it, air over it
    zs = FLOOR + SCOOP_R * (1 - math.sin(math.radians(45)))
    scooped = all(probe(t, (COMPARTMENTS[n][0] + COMPARTMENTS[n][2]) / 2, s - 0.2, s + 0.2, zs - 0.5) is not None
                  and probe(t, (COMPARTMENTS[n][0] + COMPARTMENTS[n][2]) / 2, s - 0.2, s + 0.2, zs + 0.5) is None
                  for n in SCOOPED)
    side = probe(t, 0.25, -1.0, TRAY_Y + 1.0, LIP_TOP - 0.3)  # the left lip's land, where the chamfer lets it start
    check(f"front wall cut down to {FRONT_H:.1f}, sides chamfered to it, scoops into the bay and the front magnet tray",
          front_top and scooped and side is not None and side[0] > FRONT_D + (LIP_TOP - FRONT_H) - 1.0,
          f"the left lip starts at y {side[0] if side else 0:.1f}")

    holes, rows = lattice_holes()
    bar = (LAT_PITCH / 2 - LAT_HALF) * math.sqrt(2)
    check(f"wall lattice: {len(holes)} diamond holes in {len(rows)} rows, bars {bar:.2f} mm wide (>= 1.0)",
          bar >= 1.0 and len(rows) >= 3 and LAT_Z1 < RIM_Z - (LIP_IN - WALL), f"z {LAT_Z0:.2f} .. {LAT_Z1:.2f}")

    boxes = list(COMPARTMENTS.values()) + [WELL]
    gaps = []
    for a in range(len(boxes)):
        for b in range(a + 1, len(boxes)):
            p, q = boxes[a], boxes[b]
            dx, dy = max(q[0] - p[2], p[0] - q[2]), max(q[1] - p[3], p[1] - q[3])
            if max(dx, dy) >= 0:
                gaps.append(max(dx, dy) if min(dx, dy) < 0 else math.hypot(dx, dy))
    check(f"dividers >= {M} between compartments and the sockets' well", min(gaps) >= M - 1e-6,
          f"narrowest {min(gaps):.2f} mm")
    check("floor >= 1.5 over the gaps between feet, under the compartments and the sockets",
          FLOOR - FOOT_TOP >= 1.5 and BIN_SEAT - FOOT_TOP >= 1.5,
          f"{FLOOR - FOOT_TOP:.2f}, {BIN_SEAT - FOOT_TOP:.2f} mm")
    # Holes from below must start inside a foot's bottom (35.6 across); a socket's holes from above must end inside
    # its solid foot (no gap between feet under them), never in a hollow one.
    reach = 17.8 - MAG_HOLE_D / 2 - MAG_ENTRY
    from_below = corner_magnets() + tray_magnets()
    inside = [c for c in from_below
              if abs(c.x - cell_centre(int(c.x // PITCH), 0)[0]) <= reach
              and abs(c.y - cell_centre(0, int(c.y // PITCH))[1]) <= reach]
    deep = BIN_SEAT - MAG_DEPTH  # 4.3: where a socket's hole ends, inside the foot (it is 4.75 tall)
    in_foot = [c for c in socket_magnets()
               if abs(c.x - cell_centre(int(c.x // PITCH), 0)[0]) <= CELL / 2 - (FOOT_TOP - deep) - MAG_HOLE_D / 2
               and abs(c.y - cell_centre(0, int(c.y // PITCH))[1]) <= CELL / 2 - (FOOT_TOP - deep) - MAG_HOLE_D / 2]
    total = len(from_below) + len(socket_magnets())
    check(f"{total} magnet holes: 4 corners, {TRAY_MAGNETS} under each magnet tray, 4 in each socket, each in a "
          f"solid foot", len(inside) == len(from_below) and len(in_foot) == len(socket_magnets())
          and not ({(int(c.x // PITCH), int(c.y // PITCH)) for c in socket_magnets()} - magnet_cells()),
          f"socket holes end at {deep:.2f}; hollow feet elsewhere: {HOLLOW_FEET}")
    check("Gridfinity feet under all 30 cells", len(feet()) == NX * NY, f"{len(feet())} feet")

    stl = os.path.join(OUT, NAME + ".stl")
    m = MeshPart.meshFromShape(Shape=t, LinearDeflection=0.02, AngularDeflection=0.15, Relative=False)
    m.write(stl)
    check("STL one watertight body", Mesh.Mesh(stl).isSolid() and m.countComponents() == 1)
    t.exportStep(os.path.join(OUT, NAME + ".step"))
    REPORT["dims"] = {"outside_mm": [TRAY_X, TRAY_Y, LIP_TOP], "deck_mm": DECK, "floor_mm": FLOOR,
                      "bin_seat_mm": BIN_SEAT, "stack_z_mm": STACK_Z, "front_h_mm": FRONT_H,
                      "hollow_feet": HOLLOW_FEET, "solid_cm3": round(t.Volume / 1000, 1),
                      "compartments": {k: [round(v, 2) for v in b] for k, b in COMPARTMENTS.items()},
                      "sockets": [[round(v, 2) for v in b] for b in SOCKETS]}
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
