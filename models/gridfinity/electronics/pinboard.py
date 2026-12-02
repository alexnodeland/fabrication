"""A 2x2 Gridfinity pin board that stores through-hole parts by their leads, and a coupon to choose its slot width.

    cd electronics && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd pinboard.py
    SLOT_W=0.65 /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd pinboard.py   # after the coupon

Writes out/gridfinity-pinboard-2x2 and out/gridfinity-pinboard-coupon (.stl, .step), both upside down as they print
(the top plate on the bed), and out/pinboard.json with every check; exits 1 if any fails. Both are built and checked
the way up they are used, then turned over for export.

Everything here comes from the 2.54 mm (0.1 in) breadboard standard, common datasheet lead sizes (estimates, marked
so), our standards (STANDARDS.md) and lib/gridfinity.py. No other model's geometry is used.
"""

import math
import os
import sys

import FreeCAD as App
import MeshPart
import Part

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import gridfinity as gf  # noqa: E402

V = App.Vector
OUT = os.path.join(HERE, "out")
BOARD = "gridfinity-pinboard-2x2"
COUPON = "gridfinity-pinboard-coupon"

# The breadboard standard: holes on a 0.1 in lattice, linked in strips of 5, and a DIP channel that puts the inner
# holes of two collinear strips 3 pitches (7.62, 0.3 in) apart, the row spacing of a narrow DIP IC.
P = 2.54
STRIP = 5
CHANNEL = 3  # pitches between the inner holes of two strips in line
STRIP_L = (STRIP - 1) * P  # first hole to last: 10.16

# The board: 2 x 2 cells, 2U. The rim at 14 leaves 11.6 under a 2.4 plate. Short leads go in to their bodies (all
# estimated: a pin header's 6 mm tail, a DIP leg's 3.3, a TO-92 transistor's 12.7 mm leads, the last to 14 with the
# plate); longer ones (LEDs, resistors, capacitors: 17-28 mm) go in as far as they like and out through the open
# bottom onto whatever is under the bin, except at the holes beside the ribs between cells (92 of 480, the build
# counts them), where they stop on the foot's inside about 8.4 under the plate. The grip is in the plate either way,
# so 3U would only add height in the drawer. Whole units, so it lines up with the bins beside it.
NX = NY = 2
NU = 2
PLATE_T = 2.4  # 12 layers of 0.2: the depth the slot grips over; it spans 39 mm between walls and ribs
SHELL = gf.WALL  # 1.2, three lines: every wall under the plate, square to its face

# Slot width. PROVISIONAL until the coupon is printed and tried. Lead sizes (estimated from common datasheets): 1/4 W
# resistor and small-diode leads 0.5-0.6 round; 5 mm LED leads about 0.5 square; pin header posts 0.64 square
# (0.025 in, standard); DIP IC legs about 0.46 x 0.25 below a 1.5 mm shoulder. 0.55 is just under the round 0.6
# leads, so they press on both walls, and over the DIP legs, so an IC slides in and stands on its shoulders.
SLOT_W = float(os.environ.get("SLOT_W", "0.55"))
# A 45 degree lead-in round each slot's mouth, 0.3 deep. The mouths print on the bed, so it is the first layer and a
# half: it guides a lead in, it keeps elephant's foot from closing the mouths, and it overhangs at 45 degrees.
LEAD_IN = 0.3

# The leads we check with. A lead stand-in 0.4 thick goes 8 mm under the plate. A round 0.6 lead (a 1/4 W resistor's)
# sits within 0.1 a side of the slot: pressing up to 0.1 into each wall in the model (a light grip), or up to 0.1 clear
# of each, where the grip is the print's (printed gaps come out narrower than drawn), which is the coupon's question.
LEAD_T, LEAD_BELOW = 0.4, 8.0
GRIP_D, GRIP_MAX, GRIP_LOOSE = 0.6, 0.1, 0.1
# A DIP IC (estimated from common datasheets): legs 0.46 wide along the row, 0.25 thick, 3.3 below the seating plane;
# shoulders 1.52 wide; body 6.35 wide, 3.3 tall, 0.5 over the seating plane. Narrow (0.3 in) and wide (0.6 in) rows.
DIP_LEG_W, DIP_LEG_T, DIP_LEG_L = 0.46, 0.25, 3.3
DIP_SHOULDER_W, DIP_SHOULDER_H = 1.52, 1.0
DIP_BODY_W, DIP_BODY_H, DIP_STANDOFF = 6.35, 3.3, 0.5
DIP_ROWS, DIP_WIDE_ROWS = CHANNEL * P, 6 * P

# Magnets: in a solid boss, a column from the foot's bottom to the plate. It can't stop part way up: printed upside
# down, its top would be a ceiling over air. Round the hole: the hole's mouth plus a 1.2 wall.
R_BOSS = gf.MAG_HOLE_D / 2 + gf.MAG_ENTRY + SHELL  # 4.95
BOSS_CLEAR = 0.5  # a slot's mouth keeps this far from a boss, in plan
R_MIN = 0.05  # gf.rrect's smallest corner radius

OVERHANG_MAX = 45.0
OVERHANG_TOL = 1.0  # a 45 degree cone's mesh facets lean past it: 0.42 degrees at this mesh, 0.18 at a finer one
PLA_G_CM3 = 1.24

# The coupon: the board's slots at 4 widths, a group each, marked by 1 to 4 notches in the plate's front edge. Each
# group is 4 columns of two strips across a DIP channel, so a DIP-8, a header strip and single leads can all be tried
# in the webs the board has. The widths bracket the default and reach further above it than below: printed gaps come
# out narrower than drawn (estimated), and the 0.64 header post is the biggest lead.
COUPON_W = (0.5, 0.6, 0.7, 0.8)
C_COLS = 4
C_MARGIN = 1.0  # a lead stand-in's edge to the inside of a wall
C_LEDGE = 1.6  # the plate reaches past the front wall by this, so the notches cut the plate only
C_NOTCH = (0.8, 1.0, 1.6)  # width, depth, pitch
C_R = 2.0  # corner radius
C_MAX_G = 8.0  # "a few grams", solid PLA


def span(a, b):
    return min(a, b), max(a, b)


def runs(b, p0, p1):
    """The solid's runs along the segment p0 -> p1, as (from, to) distances from p0, touching runs merged."""
    d = p1 - p0
    d.normalize()
    out = []
    for e in Part.makeLine(p0, p1).common(b).Edges:
        ts = sorted((v.Point - p0).dot(d) for v in e.Vertexes)
        out.append([ts[0], ts[-1]])
    out.sort()
    merged = []
    for r in out:
        if merged and r[0] - merged[-1][1] < 1e-6:
            merged[-1][1] = max(merged[-1][1], r[1])
        else:
            merged.append(r)
    return [tuple(r) for r in merged]


def gaps(b, p0, p1):
    """The air between the solid's runs along p0 -> p1 (not before the first or after the last)."""
    r = runs(b, p0, p1)
    return [(a[1], c[0]) for a, c in zip(r, r[1:])]


def on_lattice(v, origin):
    k = (v - origin) / P - 0.5
    return abs(k - round(k)) < 1e-3


# ---------------------------------------------------------------------------------------------------------------- slots


def stacked(levels):
    """A solid through rectangles (x0, y0, x1, y1, z) going up, with planar faces only (a loft makes B-spline faces,
    whose bounding boxes reach past the part)."""
    rings = [[V(a, b, z), V(c, b, z), V(c, d, z), V(a, d, z)] for a, b, c, d, z in levels]
    faces = [Part.Face(Part.makePolygon(rings[0] + [rings[0][0]])), Part.Face(Part.makePolygon(rings[-1] + [rings[-1][0]]))]
    for lo, hi in zip(rings, rings[1:]):
        for k in range(4):
            q = [lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]]
            faces.append(Part.Face(Part.makePolygon(q + [q[0]])))
    s = Part.Solid(Part.Shell(faces))
    if s.Volume < 0:
        s.reverse()
    return s


def slot_tool(x, y0, y1, w, z0, z1):
    """A slot through a plate from z0 up to z1 at x, its holes from y0 to y1, w wide; its ends w/2 past the end holes.
    The lead-in widens the mouth at z1 at 45 degrees."""

    def sec(grow, z):
        return (x - w / 2 - grow, y0 - w / 2 - grow, x + w / 2 + grow, y1 + w / 2 + grow, z)

    return stacked([sec(0, z0 - 1), sec(0, z1 - LEAD_IN), sec(LEAD_IN + 1, z1 + 1)])


def mouth(s, w, z0, z1):
    """A slot's footprint at its mouth, as a prism from z0 to z1 (for plan distances)."""
    x, y0, y1 = s
    g = w / 2 + LEAD_IN
    return Part.makeBox(2 * g, y1 - y0 + 2 * g, z1 - z0, V(x - g, y0 - g, z0))


def lead_standins(slots, top, below):
    """A lead 0.4 thick anywhere along each slot: from `below` under the plate's underside up through the mouth."""
    z0 = top - PLATE_T - below
    return [Part.makeBox(LEAD_T, y1 - y0 + LEAD_T, top + 1 - z0, V(x - LEAD_T / 2, y0 - LEAD_T / 2, z0))
            for x, y0, y1 in slots]


def dip(pins, rows, x0, y_mid, top):
    """A DIP IC lying along x, its first leg at x0, rows `rows` apart about y_mid, seated on the plate's top: legs,
    shoulders and body as separate stand-ins."""
    legs, shoulders = [], []
    for r in (-1, 1):
        y = y_mid + r * rows / 2
        for k in range(pins // 2):
            x = x0 + k * P
            legs.append(Part.makeBox(DIP_LEG_W, DIP_LEG_T, DIP_LEG_L, V(x - DIP_LEG_W / 2, y - DIP_LEG_T / 2,
                                                                         top - DIP_LEG_L)))
            shoulders.append(Part.makeBox(DIP_SHOULDER_W, DIP_LEG_T, DIP_SHOULDER_H,
                                          V(x - DIP_SHOULDER_W / 2, y - DIP_LEG_T / 2, top)))
    body = Part.makeBox(pins // 2 * P, DIP_BODY_W, DIP_BODY_H, V(x0 - P / 2, y_mid - DIP_BODY_W / 2, top + DIP_STANDOFF))
    return legs, shoulders, body


def dip_fits(b, ics, top):
    """Every IC's legs pass through the plate into the air under it, its body clears, its shoulders sit on the plate."""
    legs = [leg for ic in ics for leg in ic[0]]
    shoulders = [s for ic in ics for s in ic[1]]
    hit = Part.makeCompound(legs + [ic[2] for ic in ics]).common(b).Volume + Part.makeCompound(shoulders).common(b).Volume
    sunk = [s.copy() for s in shoulders]
    for s in sunk:
        s.translate(V(0, 0, -0.05))
    seated = min(s.common(b).Volume for s in sunk)
    through = top - DIP_LEG_L < top - PLATE_T
    return hit < 1e-6 and seated > 1e-4 and through, hit, seated


def measure_columns(b, xs, y_from, y_to, z):
    """Slots found by probing along y at each x at height z: (x, first hole, last hole) from each gap's ends."""
    found = []
    for x in xs:
        for g0, g1 in gaps(b, V(x, y_from, z), V(x, y_to, z)):
            a, c = y_from + g0, y_from + g1
            found.append((x, a, c))
    return found


def measure_rows(b, ys, x_from, x_to, z):
    """Gaps probed along x at each y at height z: (centre x, width, y)."""
    found = []
    for y in ys:
        for g0, g1 in gaps(b, V(x_from, y, z), V(x_to, y, z)):
            found.append(((g0 + g1) / 2 + x_from, g1 - g0, y))
    return found


def overhangs(shape):
    """Mesh facets that face down (z < 0 normal), off the bed: the area past the limit, the steepest angle from
    vertical among all of them and where it is, the area on the bed, and the over-limit area by height."""
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.1, Relative=False)
    bad, worst, bed, by_z, at = 0.0, 0.0, 0.0, {}, None
    for f in m.Facets:
        n = V(*f.Normal)
        if n.Length < 1e-12 or n.z >= 0:
            continue
        ang = math.degrees(math.asin(min(1.0, -n.z / n.Length)))
        zs = [p[2] for p in f.Points]
        if max(zs) < 1e-6:
            bed += f.Area
            continue
        if ang > worst:
            worst, at = ang, tuple(round(sum(p[i] for p in f.Points) / 3, 2) for i in range(3))
        if ang > OVERHANG_MAX + OVERHANG_TOL:
            bad += f.Area
            k = round(min(zs), 2)
            by_z[k] = by_z.get(k, 0.0) + f.Area
    return bad, worst, bed, by_z, at


def flip(b, y, h):
    """Turned upside down by a half turn about x (not a mirror): the top at h goes to the bed."""
    f = b.copy()
    f.rotate(V(0, y / 2, h / 2), V(1, 0, 0), 180)
    return f


def top_area(b, z):
    """The planar faces at height z, facing up: their count and area."""
    faces = [f for f in b.Faces if abs(f.BoundBox.ZMin - z) < 1e-6 and abs(f.BoundBox.ZMax - z) < 1e-6
             and f.normalAt(*f.Surface.parameter(f.CenterOfMass)).z > 0.99]
    return len(faces), sum(f.Area for f in faces)


# ---------------------------------------------------------------------------------------------------------------- board


def shell_profile():
    """The inside of the 1.2 mm shell under the plate: the foot's profile, then the body's wall, moved SHELL into the
    material square to each face, as (inset from the cell's edge, z, corner centre) from the bottom up.

    A corner's arcs stay concentric (one centre) along each 45 degree face, so the corner leans 45 degrees too; the
    bottom chamfer is offset past R_OUT, so its corners take a centre of their own, and the vertical band above it
    moves them back (about 12 degrees from vertical, which prints)."""
    prof = gf.FOOT + [(0.0, gf.UNIT_H * NU - PLATE_T)]
    lines = []
    for (i0, z0), (i1, z1) in zip(prof, prof[1:]):
        d = V(i1 - i0, z1 - z0, 0)
        d.normalize()
        n = V(d.y, -d.x, 0)  # every face here rises and steps out, so this points into the material
        lines.append((V(i0, z0, 0) + n * SHELL, d))
    pts = []
    p, d = lines[0]
    pts.append(p + d * (-p.y / d.y))  # where the first face meets z = 0
    for (pa, da), (pb, db) in zip(lines, lines[1:]):
        den = da.x * db.y - da.y * db.x
        s = ((pb.x - pa.x) * db.y - (pb.y - pa.y) * db.x) / den
        pts.append(pa + da * s)
    p, d = lines[-1]
    pts.append(V(p.x, prof[-1][1], 0))
    cs = [gf.R_OUT] * len(pts)
    for k in range(len(pts) - 1):
        if abs(pts[k].x - pts[k + 1].x) > 1e-9:  # a sloped face: one centre for both ends
            need = max(pts[k].x, pts[k + 1].x) + R_MIN
            if need > gf.R_OUT:
                cs[k] = cs[k + 1] = need
    out = [(pts[0].x, -1.0, cs[0])] + [(p.x, p.y, c) for p, c in zip(pts, cs)]
    return out


def hollow_inset(prof, z):
    """The shell's inside at height z, in from the cell's edge."""
    for (i0, z0, _), (i1, z1, _) in zip(prof, prof[1:]):
        if z0 <= z <= z1:
            return i0 + (i1 - i0) * (z - z0) / (z1 - z0)
    raise ValueError(z)


def boss(gbin, m, z1):
    """The solid column a magnet sits in: a disk round it merged into the cell's outer corner, so no crevice is left
    between it and the walls; z -1 to z1."""
    i, j = int(m.x // gf.PITCH), int(m.y // gf.PITCH)
    x0, y0, x1, y1 = gbin.cell_box(i, j)
    sx = 1 if m.x > (x0 + x1) / 2 else -1
    sy = 1 if m.y > (y0 + y1) / 2 else -1
    ox, oy = (x1 if sx > 0 else x0), (y1 if sy > 0 else y0)  # the cell's outer corner

    def block(xs, ys):
        return Part.makeBox(xs[1] - xs[0], ys[1] - ys[0], z1 + 1, V(xs[0], ys[0], -1))

    a = block(span(ox + sx, m.x), span(oy + sy, m.y - sy * R_BOSS))
    c = block(span(ox + sx, m.x - sx * R_BOSS), span(oy + sy, m.y))
    return gf.fuse_all([a, c, Part.makeCylinder(R_BOSS, z1 + 1, V(m.x, m.y, -1))])


def layout(gbin, prof, bosses, top):
    """The slots: the global 2.54 lattice, centred on the board so it is the same in every cell (mirrored), and
    every lattice line that a lead can go down 8 mm without touching a wall. Along y from the rib: a strip, a DIP
    channel, a strip; the rib between the cells is itself a DIP channel, since the lattice puts the nearest holes
    either side of it 7.62 apart. Slots whose mouths come within BOSS_CLEAR of a boss are left out."""
    cx, cy = gbin.x / 2, gbin.y / 2
    reach = hollow_inset(prof, top - PLATE_T - LEAD_BELOW)  # the shell's inside where a lead's tip gets to
    lo, hi = (gf.PITCH - gf.CELL) / 2 + reach + LEAD_T / 2, gbin.x / 2 - reach - LEAD_T / 2
    offs = [P * (k + 0.5) for k in range(40) if lo <= P * (k + 0.5) <= hi]
    strips = []
    k = 0
    while k + STRIP <= len(offs):
        strips.append((offs[k], offs[k + STRIP - 1]))
        k += STRIP + CHANNEL - 1
    slots, dropped = [], 0
    for sx in (-1, 1):
        for sy in (-1, 1):
            for o in offs:
                for a, c in strips:
                    y0, y1 = span(cy + sy * a, cy + sy * c)
                    s = (cx + sx * o, y0, y1)
                    near = min(mouth(s, SLOT_W, -1, top + 1).distToShape(bb)[0] for bb in bosses)
                    if near < BOSS_CLEAR:
                        dropped += 1
                        continue
                    slots.append(s)
    return slots, offs, strips, dropped


def board(rep):
    gbin = gf.Bin(NX, NY, NU, lip=False)
    top = gbin.rim
    plate_z0 = top - PLATE_T
    cx, cy = gbin.x / 2, gbin.y / 2
    env = gbin.envelope()
    prof = shell_profile()
    mags = gbin.corner_magnets()
    bosses = [boss(gbin, m, plate_z0) for m in mags]
    holes = []
    for i in range(NX):
        for j in range(NY):
            box = gbin.cell_box(i, j)
            h = Part.makeLoft([gf.inset_rrect(box, ins, z, c) for ins, z, c in prof], True, True)
            holes.append(h.cut(gf.fuse_all(bosses)))
    slots, offs, strips, dropped = layout(gbin, prof, bosses, top)
    b = env.cut(Part.makeCompound(holes))
    b = b.cut(Part.makeCompound([slot_tool(x, y0, y1, SLOT_W, plate_z0, top) for x, y0, y1 in slots]))
    b = b.cut(gf.fuse_all([gf.magnet_hole(m) for m in mags])).removeSplitter()

    # --- the envelope
    gf.check_solid(rep, f"{BOARD}: 2U (rim {top:.0f}), no stacking lip: nothing stacks on a pin field; in use", b,
                   gbin.x, gbin.y, top)
    # The feet, probed along x and y through both rows of cells, clear of the bosses: each foot's outside (outer
    # sides and the sides facing the gap between feet) against the standard profile, and the gap closing at 4.75.
    def foot_inset(z):
        for (i0, z0), (i1, z1) in zip(gf.FOOT, gf.FOOT[1:]):
            if z0 <= z <= z1:
                return i0 + (i1 - i0) * (z - z0) / (z1 - z0)

    errs, gap_shut = [], True
    for zp in (0.05, 0.4, 1.5, 3.5, 4.7):
        e = foot_inset(zp)
        want = [e, gf.CELL - e, gf.PITCH + e, gbin.x - e]
        for u in (gf.CELL / 2, gf.PITCH + gf.CELL / 2):
            for p0, p1 in ((V(-1, u, zp), V(gbin.x + 1, u, zp)), (V(u, -1, zp), V(u, gbin.y + 1, zp))):
                r = runs(b, p0, p1)
                mid = [g for g in gaps(b, p0, p1) if g[0] - 1 < cx < g[1] - 1]
                got = [r[0][0] - 1, mid[0][0] - 1 if mid else -9, mid[0][1] - 1 if mid else -9, r[-1][1] - 1]
                errs.append(max(abs(g - w) for g, w in zip(got, want)))
    for u in (gf.CELL / 2, gf.PITCH + gf.CELL / 2):
        gap_shut &= not [g for g in gaps(b, V(-1, u, gf.FOOT_TOP + 0.05), V(gbin.x + 1, u, gf.FOOT_TOP + 0.05))
                         if g[0] - 1 < cx < g[1] - 1]
    rep.check(f"{BOARD}: 4 standard Gridfinity feet (profile probed on outer and gap sides; gap shut above "
              f"{gf.FOOT_TOP})", max(errs) < 0.01 and gap_shut, f"worst {max(errs):.4f} mm over {len(errs)} probes")

    # --- the plate
    pts = [(cx + sx * 20.0, cy + sy * 36.0) for sx in (-1, 1) for sy in (-1, 1)]  # the outer band
    mid_ch = (strips[0][1] + strips[1][0]) / 2 if len(strips) > 1 else strips[0][1] + P
    pts += [(cx + sx * offs[2], cy + sy * mid_ch) for sx in (-1, 1) for sy in (-1, 1)]  # a channel
    thick = []
    for x, y in pts:
        r = runs(b, V(x, y, -1), V(x, y, top + 1))
        thick.append((len(r), r[0][0] - 1, r[0][1] - 1))
    n_top, a_top = top_area(b, top)
    rep.check(f"{BOARD}: a flat plate {PLATE_T} thick at {plate_z0:.1f}-{top:.1f}, nothing above it, air under it",
              all(n == 1 and abs(z0 - plate_z0) < 1e-4 and abs(z1 - top) < 1e-4 for n, z0, z1 in thick)
              and n_top == 1 and abs(b.BoundBox.ZMax - top) < 1e-6,
              f"{len(pts)} probes; the top one plane face, {a_top:.0f} mm2")

    # --- the hollow
    clear = sum(Part.makeCylinder(6.0, plate_z0 - 0.01 + 1, V(gbin.cell_box(i, j)[0] + gf.CELL / 2,
                                                              gbin.cell_box(i, j)[1] + gf.CELL / 2, -1))
                .common(b).Volume for i in range(NX) for j in range(NY))
    rep.check(f"{BOARD}: hollow under the plate, open at the bottom (a 12 mm column from below each cell's centre "
              "reaches the plate)", clear < 1e-6, f"overlap {clear:.4f} mm3; bottom opening "
              f"{gf.CELL - 2 * prof[0][0]:.2f} square")
    # Walls, measured through the solid: the outer wall and the rib between cells above the feet, the feet's vertical
    # band, square across both 45 degree faces (outer side and gap side), and the boss round each magnet's bore.
    u = gf.PITCH + gf.CELL / 2  # the back row's middle, clear of the bosses
    s2 = math.sqrt(2) / 2
    meas = {}
    r = runs(b, V(-1, u, 8.0), V(gbin.x + 1, u, 8.0))
    meas["outer wall"] = r[0][1] - r[0][0]
    meas["rib"] = [b_ - a for a, b_ in r if a - 1 < cx < b_ - 1][0]
    r = runs(b, V(-1, u, 2.0), V(gbin.x + 1, u, 2.0))
    meas["foot band"] = r[0][1] - r[0][0]
    for label, (i0, z0) in (("lower 45", ((gf.FOOT[0][0] + gf.FOOT[1][0]) / 2, gf.FOOT[1][1] / 2)),
                            ("upper 45", (gf.FOOT[2][0] / 2, (gf.FOOT[2][1] + gf.FOOT[3][1]) / 2))):
        back = 0.15
        for side, x_edge, sgn in (("outer", 0.0, 1), ("gap", gf.CELL, -1)):
            p0 = V(x_edge + sgn * (i0 - back * s2), u, z0 - back * s2)
            p1 = p0 + V(sgn * s2, 0, s2) * 3.0
            rr = runs(b, p0, p1)
            meas[f"{label} {side}"] = rr[0][1] - rr[0][0]
    for zp in (0.25, 1.5):
        ws = []
        for m in mags:
            k = V(gbin.x / 2 - m.x, gbin.y / 2 - m.y, 0)
            k.normalize()
            d = V(k.x * math.cos(math.radians(22.5)) - k.y * math.sin(math.radians(22.5)),
                  k.x * math.sin(math.radians(22.5)) + k.y * math.cos(math.radians(22.5)), 0)  # between two ribs
            rr = runs(b, V(m.x, m.y, zp), V(m.x, m.y, zp) + d * 10.0)
            ws.append(rr[0][1] - rr[0][0])
        meas[f"boss at z {zp}"] = min(ws)
    rep.check(f"{BOARD}: walls >= {SHELL} everywhere under the plate", min(meas.values()) >= SHELL - 1e-3,
              ", ".join(f"{k} {v:.2f}" for k, v in meas.items()))

    # --- the slots
    leads = lead_standins(slots, top, LEAD_BELOW)
    hit = Part.makeCompound(leads).common(b).Volume
    below = b.common(gf.box_solid((-1, -1, gbin.x + 1, gbin.y + 1), -1, plate_z0))
    short = [Part.makeBox(LEAD_T, y1 - y0 + LEAD_T, LEAD_BELOW, V(x - LEAD_T / 2, y0 - LEAD_T / 2, plate_z0 - LEAD_BELOW))
             for x, y0, y1 in slots]
    gap_min = Part.makeCompound(short).distToShape(below)[0]
    # And a real 0.6 lead pushed all the way: at most holes it reaches the open bottom, where a baseplate or a desk
    # stops it (plate_z0 under the plate); beside the ribs it meets the foot's inside first. Count those holes and how
    # deep they let a lead go.
    holes = [(x, y0 + k * P) for x, y0, _ in slots for k in range(STRIP)]
    full = Part.makeCompound([Part.makeCylinder(GRIP_D / 2, plate_z0 + 1, V(x, y, -1)) for x, y in holes]).common(below)
    stop = {}  # hole: where its lead first meets the solid (centre of mass and a tight box: a trimmed B-spline
    # face's BoundBox reaches far past it)
    for sol in full.Solids:
        c = sol.CenterOfMass
        h = min(holes, key=lambda q: (q[0] - c.x) ** 2 + (q[1] - c.y) ** 2)
        stop[h] = max(stop.get(h, -1.0), sol.optimalBoundingBox().ZMax)
    inside = [z for z in stop.values() if z > 1.0]  # stopped inside the foot, not grazing its bottom edge
    shallow = plate_z0 - max(inside) if inside else plate_z0
    rep.check(f"{BOARD}: every slot opens into the hollow: a lead {LEAD_T} thick anywhere along it goes {LEAD_BELOW:.0f} "
              "under the plate touching nothing", hit < 1e-6 and gap_min > 0,
              f"overlap {hit:.4f} mm3; closest wall {gap_min:.3f} mm. A {GRIP_D} lead pushed right in reaches the "
              f"bottom (a baseplate under it stops it there, {plate_z0:.1f} under the plate) at "
              f"{len(holes) - len(stop)} of {len(holes)} holes, grazes the foot's bottom edge at "
              f"{len(stop) - len(inside)}, and at the {len(inside)} beside the ribs stops on the foot's inside, "
              f"{shallow:.1f} or more under the plate")

    # Layout, measured: probes along y down every lattice column find the slots; probes along x through each strip's
    # middle hole measure their widths.
    xs = sorted({x for x, _, _ in slots})
    found = measure_columns(b, xs, -1, gbin.y + 1, plate_z0 + 1.0)
    found = [(x, a + SLOT_W / 2, c - SLOT_W / 2) for x, a, c in found]
    lengths_ok = all(abs((y1 - y0) - STRIP_L) < 1e-3 for _, y0, y1 in found)
    holes_ok = all(on_lattice(x, cx) and on_lattice(y0, cy) and on_lattice(y1, cy) for x, y0, y1 in found)
    channels = []
    for x in xs:
        col = sorted((y0, y1) for xx, y0, y1 in found if xx == x)
        channels += [c[0] - a[1] for a, c in zip(col, col[1:])]
    rep.check(f"{BOARD}: {len(slots)} slots of {STRIP} holes on the global 2.54 lattice, strips along y, every pair in "
              f"line a {CHANNEL * P:.2f} DIP channel apart (the rib too)",
              len(found) == len(slots) and lengths_ok and holes_ok
              and all(abs(c - CHANNEL * P) < 1e-3 for c in channels),
              f"{len(found)} found; {len(xs)} columns, {len(offs)} lattice lines a cell each way; {dropped} left out at "
              f"the bosses; channels {min(channels):.2f}-{max(channels):.2f}")
    mids = sorted({cy + sy * (a + c) / 2 for sy in (-1, 1) for a, c in strips})
    widths = measure_rows(b, mids, -1, gbin.x + 1, plate_z0 + 1.0)
    w_lo, w_hi = min(w for _, w, _ in widths), max(w for _, w, _ in widths)
    grip = (GRIP_D - w_hi) / 2  # into each wall, in the model; below 0, clear of it
    # Both walls are there along every slot: a stand-in a little over the slot (the lead itself when it is wider)
    # presses into both, in every slot, as two half-rounds.
    probe_d = GRIP_D if grip > 0 else w_hi + 0.02
    half = Part.makeCylinder(probe_d / 2, PLATE_T + 2, V(0, 0, plate_z0 - 1)).common(
        Part.makeBox(probe_d, probe_d * 2, PLATE_T + 2, V(0, -probe_d, plate_z0 - 1)))
    halves = []
    for x, y0, y1 in slots:
        for a in (0, 180):
            h = half.copy()
            h.rotate(V(0, 0, 0), V(0, 0, 1), a)
            h.translate(V(x, (y0 + y1) / 2, 0))
            halves.append(h)
    pressed = Part.makeCompound(halves).common(b)
    if grip > 0:
        name = (f"a {GRIP_D} lead (1/4 W resistor) is gripped in every slot, pressing {grip:.3f} into each wall "
                f"(a light grip: up to {GRIP_MAX} a side)")
    else:
        name = (f"a {GRIP_D} lead (1/4 W resistor) sits {-grip:.3f} clear of each wall in the model: the grip is the "
                f"print's narrower gap (within {GRIP_LOOSE} a side, the coupon's range)")
    rep.check(f"{BOARD}: {name}",
              len(widths) == len(slots) and w_hi - w_lo < 1e-3 and abs(w_hi - SLOT_W) < 1e-3
              and -GRIP_LOOSE - 1e-9 <= grip <= GRIP_MAX and len(pressed.Solids) == len(halves),
              f"SLOT_W {SLOT_W} (provisional until the coupon); measured {w_lo:.3f}-{w_hi:.3f} in {len(widths)} slots; "
              f"both walls there in {len(pressed.Solids) // 2}")

    # DIP ICs straddle the channels, lying along x: across each rib between rows of cells, and in each cell where both
    # strips are; a wide (0.6 in) one across a rib too, its rows in the middle of the strips.
    ics, sites = [], []
    for sx in (-1, 1):
        cols = sorted(cx + sx * o for o in offs)
        ics.append(dip(2 * len(cols), DIP_ROWS, cols[0], cy, top))
        sites.append(f"DIP-{2 * len(cols)} over a rib")
        for sy in (-1, 1):
            ya = cy + sy * strips[0][1]
            yb = cy + sy * strips[1][0]
            both = sorted(x for x in cols if any(abs(xx - x) < 1e-6 and min(y0, y1) <= ya <= max(y0, y1)
                                                 for xx, y0, y1 in slots)
                          and any(abs(xx - x) < 1e-6 and y0 - 1e-6 <= yb <= y1 + 1e-6 for xx, y0, y1 in slots))
            ics.append(dip(2 * len(both), DIP_ROWS, both[0], (ya + yb) / 2, top))
            sites.append(f"DIP-{2 * len(both)} in a cell")
    cols = sorted(cx + o for o in offs)
    ics.append(dip(2 * len(cols), DIP_WIDE_ROWS, cols[0], cy - P / 2, top))
    sites.append(f"wide DIP-{2 * len(cols)} over a rib")
    ok, hit, seated = dip_fits(b, ics, top)
    rep.check(f"{BOARD}: DIP ICs fit, rows {DIP_ROWS:.2f} apart (and {DIP_WIDE_ROWS:.2f}) on {P} pitch: legs through, "
              "shoulders on the plate", ok, f"{', '.join(sites)}; overlap {hit:.4f} mm3, shoulders seat "
              f"({seated:.4f} mm3 at 0.05 lower)")

    # --- magnets and bosses
    gf.check_magnets(rep, BOARD, b, mags, plate_z0)
    # Solid from each hole's roof to the plate's top, one run.
    col_ok = True
    for m in mags:
        r = runs(b, V(m.x, m.y, gf.MAG_DEPTH + 0.01), V(m.x, m.y, top + 1))
        col_ok &= len(r) == 1 and r[0][0] < 1e-6 and abs(r[0][1] - (top - gf.MAG_DEPTH - 0.01)) < 1e-4
    near = Part.makeCompound([mouth(s, SLOT_W, -1, top + 1) for s in slots]).distToShape(
        Part.makeCompound(bosses))[0]
    rep.check(f"{BOARD}: each magnet in a solid boss up to the plate, and no slot over a boss (mouths >= {BOSS_CLEAR} "
              "away in plan)", col_ok and near >= BOSS_CLEAR - 1e-6, f"closest mouth {near:.2f} mm from a boss")

    # --- printing: upside down, the plate on the bed
    pr = flip(b, gbin.y, top)
    bad, worst, bed, _, at = overhangs(pr)
    _, _, _, use_by_z, _ = overhangs(b)
    ceiling = sum(a for z, a in use_by_z.items() if abs(z - plate_z0) < 0.01)
    rep.check(f"{BOARD}: printed upside down, nothing overhangs past {OVERHANG_MAX:.0f} degrees (and the same test, "
              "the way up it is used, catches the plate's underside)",
              bad < 1e-6 and worst <= OVERHANG_MAX + OVERHANG_TOL and ceiling > 4000,
              f"over the limit {bad:.3f} mm2, steepest {worst:.2f} deg at {at}; in use {ceiling:.0f} mm2 of ceiling caught")
    pb = pr.BoundBox
    rep.check(f"{BOARD}: export upside down: on z = 0, the plate's top on the bed",
              abs(pb.ZMin) < 1e-6 and abs(pb.ZMax - top) < 1e-6 and abs(bed - a_top) / a_top < 0.005,
              f"bed {bed:.0f} mm2, the plate's top {a_top:.0f} mm2")
    gf.export(rep, BOARD, pr, OUT, BOARD)
    rep.part(BOARD, outside_mm=[round(gbin.x, 2), round(gbin.y, 2), round(top, 2)], slots=len(slots),
             holes=len(slots) * STRIP, slot_w_mm=SLOT_W, lead_in_mm=LEAD_IN, plate_mm=PLATE_T,
             under_plate_mm=round(plate_z0, 2), solid_cm3=round(b.Volume / 1000, 2),
             solid_pla_g=round(b.Volume / 1000 * PLA_G_CM3, 1), slot_list=[[round(v, 3) for v in s] for s in slots])
    return slots


# --------------------------------------------------------------------------------------------------------------- coupon


def coupon(rep):
    under = LEAD_BELOW  # as deep under the plate as the board's lead check goes
    top = under + PLATE_T
    x0 = SHELL + C_MARGIN + LEAD_T / 2
    y0 = C_LEDGE + SHELL + C_MARGIN + LEAD_T / 2
    ncol = len(COUPON_W) * (C_COLS + 1) - 1
    w_out = 2 * x0 + (ncol - 1) * P
    rows = 2 * STRIP + CHANNEL - 1  # lattice positions in a column: strip, channel (2 empty), strip
    d_out = y0 + (rows - 1) * P + LEAD_T / 2 + C_MARGIN + SHELL
    plate = Part.Face(gf.rrect(0, 0, w_out, d_out, C_R, under)).extrude(V(0, 0, PLATE_T))
    ring = Part.Face(gf.rrect(0, C_LEDGE, w_out, d_out, C_R, 0)).extrude(V(0, 0, under))
    ring = ring.cut(Part.Face(gf.rrect(SHELL, C_LEDGE + SHELL, w_out - SHELL, d_out - SHELL, C_R - SHELL, -1))
                    .extrude(V(0, 0, under + 2)))
    slots, groups = [], []
    for g, w in enumerate(COUPON_W):
        mine = []
        for k in range(C_COLS):
            x = x0 + (g * (C_COLS + 1) + k) * P
            for a in (0, STRIP + CHANNEL - 1):
                mine.append((x, y0 + a * P, y0 + (a + STRIP - 1) * P))
        slots += [(s, w) for s in mine]
        groups.append(mine)
    nw, nd, npitch = C_NOTCH
    notches = []
    for g in range(len(COUPON_W)):
        xc = x0 + (g * (C_COLS + 1) + (C_COLS - 1) / 2) * P
        for k in range(g + 1):
            xn = xc + (k - g / 2) * npitch
            notches.append(Part.makeBox(nw, nd + 1, PLATE_T + 2, V(xn - nw / 2, -1, under - 1)))
    b = plate.fuse(ring)
    b = b.cut(Part.makeCompound([slot_tool(x, a, c, w, under, top) for (x, a, c), w in slots]))
    b = b.cut(Part.makeCompound(notches)).removeSplitter()

    bb = b.BoundBox
    rep.check(f"{COUPON}: valid, one solid, {w_out:.1f} x {d_out:.1f} x {top:.1f}, in use",
              b.isValid() and len(b.Solids) == 1 and abs(bb.XLength - w_out) < 0.01 and abs(bb.YLength - d_out) < 0.01
              and abs(bb.ZLength - top) < 0.01 and abs(bb.ZMin) < 1e-6,
              f"{bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f}")
    # The plate, as the board's: probed in the gap between the first two groups, in the channel.
    xg = x0 + C_COLS * P
    yc = y0 + (STRIP - 1 + CHANNEL / 2) * P
    r = runs(b, V(xg, yc, -1), V(xg, yc, top + 1))
    rep.check(f"{COUPON}: the board's plate, {PLATE_T} thick, {under:.0f} over the table (the board's lead depth)",
              len(r) == 1 and abs(r[0][0] - 1 - under) < 1e-4 and abs(r[0][1] - 1 - top) < 1e-4,
              f"plate at {r[0][0] - 1:.2f}-{r[0][1] - 1:.2f}")
    # Each group's slots, measured: widths through the strips' middle holes, lengths and channel down each column.
    mids = [y0 + (STRIP - 1) / 2 * P, y0 + (STRIP + CHANNEL - 1 + (STRIP - 1) / 2) * P]
    widths = measure_rows(b, mids, -1, w_out + 1, under + 1.0)
    per, ok = [], True
    for g, w in enumerate(COUPON_W):
        xs = sorted({x for x, _, _ in groups[g]})
        mine = [ww for xc, ww, _ in widths if xs[0] - 0.1 < xc < xs[-1] + 0.1]
        cols = measure_columns(b, xs, -1, d_out + 1, under + 1.0)
        found = sorted((x, a + w / 2, c - w / 2) for x, a, c in cols)
        lengths = all(abs((c - a) - STRIP_L) < 1e-3 for _, a, c in found)
        chans = [found[k + 1][1] - found[k][2] for k in range(0, len(found), 2)]
        ok &= (len(mine) == 2 * C_COLS and all(abs(ww - w) < 1e-3 for ww in mine) and len(found) == 2 * C_COLS
               and lengths and all(abs(c - CHANNEL * P) < 1e-3 for c in chans))
        per.append(f"{g + 1} notch{'es' if g else ''}: {min(mine):.3f} wide, {len(found)} slots")
    rep.check(f"{COUPON}: {len(COUPON_W)} groups of {2 * C_COLS} board slots ({STRIP} holes, {CHANNEL * P:.2f} channel) "
              f"at {', '.join(str(w) for w in COUPON_W)}", ok, "; ".join(per))
    gz = runs(b, V(-1, nd / 2, under + PLATE_T / 2), V(w_out + 1, nd / 2, under + PLATE_T / 2))
    ns = [(a[1] + c[0]) / 2 - 1 for a, c in zip(gz, gz[1:])]
    counts = []
    for g in range(len(COUPON_W)):
        xs = sorted({x for x, _, _ in groups[g]})
        counts.append(sum(1 for n in ns if xs[0] - P < n < xs[-1] + P))
    rep.check(f"{COUPON}: marked by 1 to {len(COUPON_W)} notches in the front edge, under each group",
              counts == list(range(1, len(COUPON_W) + 1)), f"counts {counts}")
    all_slots = [s for s, _ in slots]
    hit = Part.makeCompound(lead_standins(all_slots, top, LEAD_BELOW)).common(b).Volume
    rep.check(f"{COUPON}: a lead {LEAD_T} thick goes {LEAD_BELOW:.0f} under the plate in every slot, touching nothing",
              hit < 1e-6, f"overlap {hit:.4f} mm3; a {GRIP_D} lead presses "
              + ", ".join(f"{(GRIP_D - w) / 2:+.2f}" for w in COUPON_W) + " a side")
    ics = []
    for g in range(len(COUPON_W)):
        xs = sorted({x for x, _, _ in groups[g]})
        ics.append(dip(2 * len(xs), DIP_ROWS, xs[0], yc, top))
    ok, hit, seated = dip_fits(b, ics, top)
    rep.check(f"{COUPON}: a DIP-{2 * C_COLS} straddles each group's channel", ok,
              f"overlap {hit:.4f} mm3, shoulders seat ({seated:.4f} mm3 at 0.05 lower)")
    rw = runs(b, V(-1, d_out / 2, under / 2), V(w_out + 1, d_out / 2, under / 2))
    rf = runs(b, V(w_out / 2, -1, under / 2), V(w_out / 2, d_out + 1, under / 2))
    walls = [rw[0][1] - rw[0][0], rw[-1][1] - rw[-1][0], rf[0][1] - rf[0][0], rf[-1][1] - rf[-1][0]]
    rep.check(f"{COUPON}: walls >= {SHELL}, open underneath", min(walls) >= SHELL - 1e-3 and len(rw) == 2 and len(rf) == 2,
              ", ".join(f"{w:.2f}" for w in walls))
    pr = flip(b, d_out, top)
    bad, worst, bed, _, at = overhangs(pr)
    _, a_top = top_area(b, top)
    pb = pr.BoundBox
    rep.check(f"{COUPON}: printed upside down like the board: the plate on the bed, nothing past {OVERHANG_MAX:.0f} "
              "degrees", bad < 1e-6 and worst <= OVERHANG_MAX + OVERHANG_TOL and abs(pb.ZMin) < 1e-6
              and abs(bed - a_top) / a_top < 0.005, f"over the limit {bad:.3f} mm2, steepest {worst:.2f} deg at {at}; bed "
              f"{bed:.0f} mm2 = plate top {a_top:.0f}")
    grams = b.Volume / 1000 * PLA_G_CM3
    rep.check(f"{COUPON}: a few grams (<= {C_MAX_G:.0f} g as solid PLA)", grams <= C_MAX_G,
              f"{b.Volume / 1000:.2f} cm3, {grams:.1f} g solid")
    gf.export(rep, COUPON, pr, OUT, COUPON)
    rep.part(COUPON, outside_mm=[round(w_out, 2), round(d_out, 2), round(top, 2)], widths_mm=list(COUPON_W),
             notches=list(range(1, len(COUPON_W) + 1)), lead_in_mm=LEAD_IN, solid_cm3=round(b.Volume / 1000, 2),
             solid_pla_g=round(grams, 1))


def main():
    rep = gf.Report(OUT, "pinboard")
    board(rep)
    coupon(rep)
    rep.finish()


gf.run(main)
