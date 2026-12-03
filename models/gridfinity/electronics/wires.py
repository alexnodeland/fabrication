"""Jumper wire holders: Gridfinity plates with upright combs that hold breadboard jumper wires ("Dupont" wires)
straight and sorted by colour, one colour to a gap, and a coupon to settle the grip.

    cd electronics && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd wires.py

Writes out/gridfinity-wires-10cm-3x2, -15cm-4x2, -20cm-5x2 and gridfinity-wires-coupon (.stl, .step), and
out/wires.json with every check; exits 1 if any fails.

A wire lies across the holder (along x), held near both ends in the gaps of two combs of straight upright fins, its
housings beyond them. Each fin face has a small bump near the top, so a gap narrows to a pinch narrower than the wire:
we push a wire down past it, the fins give, and below it the wire is held, even upside down. The bump's underside is
45 degrees, so it prints without supports. Our own design: straight fins with a detent, nothing curved.

Every number of the contents is an estimate (no wire measured yet); the coupon settles the pinch.
"""

import math
import os
import sys

import FreeCAD as App
import Mesh
import Part

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import gridfinity as gf  # noqa: E402

V = App.Vector
OUT = os.path.join(HERE, "out")

# The contents. The wire's diameter and the housing's section are estimated (26-28 AWG jumpers, 2.54 mm housings).
WIRE_D = 1.2  # insulation across, nominal
WIRE_D_MIN, WIRE_D_MAX = 1.0, 1.4  # the range we design for
# A jumper's length is the wire alone, and each plug adds about half an inch, pins included (measured with a ruler,
# 2026-12-02): a 20 cm jumper is 225.4 mm tip to tip.
HOUSING_W, HOUSING_L = 2.6, 12.7

# The holders: (wire length, cells across). Two cells deep: the combs run along the depth. The cells hold the wire
# and the combs; the plugs reach the ends, or past them by up to PLUG_PAST_MAX (the smaller sizes, chosen
# 2026-12-02): the cell beyond each end must stay clear of anything taller than the plate.
HOLDERS = [(100.0, 3), (150.0, 4), (200.0, 5)]
PLUG_PAST_MAX = 8.5  # a plug's tip at most this past the bin's end
NY = 2

# The comb. Fins are straight and upright, thin across the comb (y), COMB_T long along the wire (x).
GAP = 1.8  # a gap below the pinch: the thickest wire (1.4) plus 0.4, since printed slots come out narrower
FIN_MIN = 1.2  # a fin where it meets the gap's bottom, at least: three lines of a 0.4 nozzle
FIN_T = 1.2  # ours: the minimum, for the most gaps and a fin that gives
PITCH = GAP + FIN_T  # 3.0; never under HOUSING_W, or the housings of neighbouring gaps collide
END_MIN = 1.6  # the comb's end walls, at least
COMB_T = 4.0  # along the wire: the length of wire each pinch grips
# Wires a gap holds, up to the thickest (1.4): one colour of a 40-wire ribbon, which we read as 10 colours, 4 of
# each, and a spare.
N_HOLD = 5
HOLD_H = N_HOLD * WIRE_D_MAX  # 7.0: the straight fin below the pinch; most of its flex length
PINCH = 0.9  # the pinch: narrower than the thinnest wire, so every wire is held (provisional: the coupon settles it)
PINCH_FRAC = 0.6  # and at least this fraction of the thickest wire, so that one can be pushed past
BUMP_A = math.radians(45)  # the bump's underside from upright: the most that prints, and the most hold
CREST_H = 0.4  # the pinch's straight crest: two layers
LEAD_H = 1.5  # the lead-in above the crest, which guides a wire into the pinch and spreads the fins
TIP_T = 0.8  # a fin's top: two lines
TIP_IN = (FIN_T - TIP_T) / 2
MAX_SPAN = 60.0  # between comb centres, before a middle comb (plain gaps, no pinch) keeps the lines apart (estimated)

# The coupon: one comb of the holders' fins on a small plate, its gaps' pinches varied; dots in line with each gap
# (1 to 4) say which. The end gaps are plain: they show a wire falls out without the pinch, and keep every tested gap
# between two fins of FIN_T as in a holder.
COUPON_PINCH = [None, 0.7, 0.8, 0.9, 1.0, None]
COUPON_BASE_T = 1.2
COUPON_SPINE = 1.0  # the comb's spine over the plate; the fins from their root up are the holders'
COUPON_APRON = 9.0  # the plate before and behind the comb, room for the dots
DOT_D, DOT_H, DOT_STEP, DOT_FROM = 1.2, 0.6, 1.8, 2.0
PLA_G_CM3 = 1.24

# Derived: how far the housings fan, where the combs stand, how high the wires sit.
# A gap's N_HOLD wires stack about N_HOLD x their thickness high, but their housings need N_HOLD x 2.6 at each end,
# so beyond the comb the wires fan out: the outermost housing sits FAN off its wire, the most with the thinnest wire.
FAN = (N_HOLD - 1) / 2 * (HOUSING_W - WIRE_D_MIN)  # 3.2
FAN_MAX = math.radians(30)  # the steepest bend we allow between a comb and a housing (estimated; jumpers bend tighter)
MARGIN = math.ceil(FAN / math.tan(FAN_MAX) * 2) / 2  # 6.0: from an outer comb's outside to the housings
HOUSING_CLEAR = 0.5  # the fanned housings over the plate (on the 10 cm, the housings' inner 5.75 mm is over it)
SEAT_Z = gf.FLOOR_Z + HOUSING_CLEAR + N_HOLD * (HOUSING_W - WIRE_D_MIN) / 2  # 10.25: the gaps' bottom
B_MAX = (GAP - min(p for p in COUPON_PINCH + [PINCH] if p)) / 2  # the largest bump; it sets the crest's height
CREST_Z = HOLD_H + B_MAX / math.tan(BUMP_A)  # the crest's bottom over a gap's bottom
FIN_H = CREST_Z + CREST_H + LEAD_H  # 9.45: a fin, root to top

# Fin stiffness, a model estimate (mechanisms skill): a cantilever from the gap's bottom, loaded at the crest.
E_PLA = 3000.0  # MPa, printed, a round number
FLEX_L = CREST_Z + CREST_H / 2


def fin_estimate(wire, pinch):
    """Per fin, if the insulation doesn't give: deflection, root strain, spring force; and the push to get the wire
    in (up the lead-in) and to pull it out (down the bump's underside), both without friction."""
    d = max(0.0, (wire - pinch) / 2)
    strain = 3 * FIN_T * d / (2 * FLEX_L ** 2)
    force = 3 * E_PLA * (COMB_T * FIN_T ** 3 / 12) * d / FLEX_L ** 3
    lead = math.atan(((GAP - pinch) / 2 + TIP_IN) / LEAD_H)
    return d, strain, force, 2 * force * math.tan(lead), 2 * force * math.tan(BUMP_A)


def layout(depth):
    """As many gaps as a comb `depth` long takes, the end walls (at least END_MIN) taking the slack."""
    n = int((depth - 2 * END_MIN + FIN_T + 1e-9) // PITCH)
    end = (depth - n * GAP - (n - 1) * FIN_T) / 2
    return [end + k * PITCH for k in range(n)], end


def comb(x0, y0, starts, end, pinches, z0, seat):
    """A comb: its cross-section across y and z, extruded COMB_T along x from x0. A spine from z0 up to the gaps'
    bottom (seat), then straight fins; each gap narrows to its pinch (None: a plain gap) near the top."""
    zc0, zc1, zt = seat + CREST_Z, seat + CREST_Z + CREST_H, seat + FIN_H
    ylen = starts[-1] + GAP + end
    pts = [(0.0, z0), (ylen, z0), (ylen, zt)]
    for k in reversed(range(len(starts))):
        b = 0.0 if pinches[k] is None else (GAP - pinches[k]) / 2
        rise = b / math.tan(BUMP_A)
        yr = starts[k] + GAP  # the gap's far wall, facing -y: down it from the top
        pts += [(yr + TIP_IN, zt), (yr - b, zc1), (yr - b, zc0), (yr, zc0 - rise), (yr, seat)]
        yl = starts[k]  # its near wall, facing +y: up it
        pts += [(yl, seat), (yl, zc0 - rise), (yl + b, zc0), (yl + b, zc1), (yl - TIP_IN, zt)]
    pts.append((0.0, zt))
    clean = [p for i, p in enumerate(pts) if i == 0 or max(abs(p[0] - pts[i - 1][0]), abs(p[1] - pts[i - 1][1])) > 1e-9]
    wire = Part.makePolygon([V(x0, y0 + y, z) for y, z in clean] + [V(x0, y0 + clean[0][0], clean[0][1])])
    return Part.Face(wire).extrude(V(COMB_T, 0, 0))


def intervals(b, a, c):
    """The solid's spans along the line from a to c, as (start, end) distances from a, touching spans merged."""
    line = Part.makeLine(a, c)
    d = c - a
    unit = d * (1.0 / d.Length)
    spans = sorted(tuple(sorted(((v.Point - a).dot(unit)) for v in e.Vertexes[:2])) for e in line.common(b).Edges)
    merged = []
    for s, t in spans:
        if merged and s - merged[-1][1] < 1e-6:
            merged[-1] = (merged[-1][0], max(merged[-1][1], t))
        else:
            merged.append((s, t))
    return merged


def gaps_of(spans):
    return [(spans[k][1], spans[k + 1][0]) for k in range(len(spans) - 1)]


def check_feet(rep, label, b, gbin):
    """Every cell's foot, probed along x through the cell's middle at three heights, against kennetek's profile; a
    probe that starts in the gap between cells also finds nothing there."""
    zs = (0.4, 1.7, 3.675)

    def inset(z):
        for (i0, z0), (i1, z1) in zip(gf.FOOT, gf.FOOT[1:]):
            if z0 <= z <= z1:
                return i0 + (i1 - i0) * (z - z0) / (z1 - z0)

    errs = []
    for i in range(gbin.nx):
        for j in range(gbin.ny):
            x0, y = i * gf.PITCH, j * gf.PITCH + gf.CELL / 2
            for z in zs:
                sp = intervals(b, V(x0 - 0.25, y, z), V(x0 + gf.CELL / 2, y, z))
                errs.append(abs(sp[0][0] - 0.25 - inset(z)) if sp else 99.0)
    return rep.check(f"{label}: standard feet under all {gbin.nx * gbin.ny} cells, the profile probed at 3 heights",
                     max(errs) < 0.02, f"worst {max(errs):.3f} mm off kennetek's insets")


TESS_TOL = 1.5  # degrees: FreeCAD's mesh of an exact 45 degree cone (feet corners, magnet lead-in) reads up to 46.1


def check_overhangs(rep, label, stl, above, flats):
    """On the exported mesh, every facet facing down. Above z `above` (our combs, all flat faces): none over 45
    degrees from upright. Below it (the standard feet and the magnet holes): none over 45 but for the mesh's
    tolerance on the exact 45 degree cones, and flat only at the given heights: the bed, the magnet holes' roofs and
    the 0.5 mm ledges where their ribs start over the lead-in, and the plate over the gaps between feet."""
    worst_up, worst_low, bad = 0.0, 0.0, []
    for f in Mesh.Mesh(stl).Facets:
        n = f.Normal
        if n.z >= 0:
            continue
        ang = 90 - math.degrees(math.acos(min(1.0, -n.z)))  # the face's angle from upright
        z = sum(p[2] for p in f.Points) / 3
        if z > above:
            worst_up = max(worst_up, ang)
            if ang > 45.0 + 1e-3:
                bad.append(round(z, 2))
        elif ang > 89.99 and any(abs(z - zf) < 1e-3 for zf in flats):
            continue
        else:
            worst_low = max(worst_low, ang)
            if ang > 45.0 + TESS_TOL:
                bad.append(round(z, 2))
    return rep.check(f"{label}: no overhang over 45 degrees (flat bridges only at z {', '.join(f'{z:g}' for z in flats)})",
                     not bad, f"steepest {worst_up:.2f} over z {above:g}, {worst_low:.2f} below (mesh of 45 degree cones)"
                     + (f"; {len(bad)} facets over, at z {sorted(set(bad))[:6]}" if bad else ""))


def check_combs(rep, label, b, combs_x, seat, starts, y0, pinched):
    """Gap count and pitch, fin thickness at the root, and the pinch, each probed on the solid through every comb."""
    ylen = starts[-1] + GAP + starts[0]
    n = len(starts)
    counts, widths, pitches, roots, pinch_w, plain_w = [], [], [], [], [], []
    for x, has_pinch in zip(combs_x, pinched):
        xc = x + COMB_T / 2
        low = intervals(b, V(xc, y0 - 1, seat + 0.5), V(xc, y0 + ylen + 1, seat + 0.5))
        g = gaps_of(low)
        counts.append(len(g))
        widths += [t - s for s, t in g]
        mids = [(s + t) / 2 for s, t in g]
        pitches += [mids[k + 1] - mids[k] for k in range(len(mids) - 1)]
        root = intervals(b, V(xc, y0 - 1, seat + 0.02), V(xc, y0 + ylen + 1, seat + 0.02))
        roots += [t - s for s, t in root[1:-1]]  # the fins between gaps; the end walls are thicker
        crest = intervals(b, V(xc, y0 - 1, seat + CREST_Z + CREST_H / 2), V(xc, y0 + ylen + 1, seat + CREST_Z + CREST_H / 2))
        (pinch_w if has_pinch else plain_w).extend(t - s for s, t in gaps_of(crest))
    ok = all(c == n for c in counts) and max(abs(w - GAP) for w in widths) < 0.01 and \
        max(abs(p - PITCH) for p in pitches) < 0.01 and min(pitches) >= HOUSING_W
    rep.check(f"{label}: {n} gaps in each of {len(combs_x)} combs, {GAP} wide at a {PITCH:.1f} pitch (>= a housing, "
              f"{HOUSING_W})", ok, f"counts {counts}, widths {min(widths):.3f}-{max(widths):.3f}, "
              f"pitch {min(pitches):.3f}-{max(pitches):.3f}")
    rep.check(f"{label}: fins at least {FIN_MIN} thick where they meet the gaps' bottom",
              min(roots) >= FIN_MIN - 1e-3, f"{min(roots):.3f}-{max(roots):.3f} at the root, {TIP_T} at the top")
    return pinch_w, plain_w


def standin_check(rep, title, b, shapes):
    """Stand-ins that must touch nothing: one boolean over all of them."""
    over = Part.makeCompound(shapes).common(b).Volume
    return rep.check(title, over < 1e-6, f"{len(shapes)} stand-ins, overlap {over:.5f} mm3")


def holder(rep, length, nx):
    gbin = gf.Bin(nx, NY, 1, lip=False)  # for its feet, outline and corner magnets; no rim and no lip
    name = f"gridfinity-wires-{length / 10:.0f}cm-{nx}x{NY}"
    bare = length  # the wire alone
    tip = length + 2 * HOUSING_L  # plug tip to plug tip
    span = bare - 2 * MARGIN  # the outer combs' outsides
    cx = gbin.x / 2
    outer = [cx - span / 2, cx + span / 2 - COMB_T]
    centres = [x + COMB_T / 2 for x in outer]
    n_mid = max(0, math.ceil((centres[1] - centres[0]) / MAX_SPAN) - 1)
    mids = [centres[0] + (centres[1] - centres[0]) * (k + 1) / (n_mid + 1) - COMB_T / 2 for k in range(n_mid)]
    combs_x = [outer[0]] + mids + [outer[1]]
    pinched = [True] + [False] * n_mid + [True]
    starts, end = layout(gbin.y)
    seat = SEAT_Z
    top = seat + FIN_H

    plate = Part.Face(gf.rrect(*gbin.box, gf.R_OUT, gf.FOOT_TOP)).extrude(V(0, 0, gf.FLOOR_Z - gf.FOOT_TOP))
    combs = [comb(x, 0.0, starts, end, [PINCH if p else None for _ in starts], gf.FLOOR_Z - 0.1, seat)
             for x, p in zip(combs_x, pinched)]
    b = gf.fuse_all(gbin.feet() + [plate] + combs)
    b = b.cut(gf.fuse_all([gf.magnet_hole(c) for c in gbin.corner_magnets()])).removeSplitter()

    gf.check_solid(rep, name, b, gbin.x, gbin.y, top)
    check_feet(rep, name, b, gbin)
    # The cells hold the wire and the combs, clear of the corner radius; the plugs reach at most PLUG_PAST_MAX past.
    past = (tip - gbin.x) / 2
    rep.check(f"{name}: {nx} cells across hold the {length:.0f} mm wire; its plugs ({tip:.1f} tip to tip) reach at most "
              f"{PLUG_PAST_MAX} past the ends",
              bare <= gbin.x and past <= PLUG_PAST_MAX and outer[0] >= gf.R_OUT - 1e-9
              and gbin.x - (outer[1] + COMB_T) >= gf.R_OUT - 1e-9,
              f"plug tips {past:+.2f} past each end; combs {outer[0]:.2f} in ({span:.1f} outside to outside)")
    pinch_w, plain_w = check_combs(rep, name, b, combs_x, seat, starts, 0.0, pinched)
    rep.check(f"{name}: the outer combs' pinch, {PINCH} on the solid, holds the thinnest wire ({WIRE_D_MIN}) and lets "
              f"the thickest ({WIRE_D_MAX}) past (>= {PINCH_FRAC:.0%} of it); middle combs plain",
              max(abs(w - PINCH) for w in pinch_w) < 0.01 and PINCH < WIRE_D_MIN and PINCH >= PINCH_FRAC * WIRE_D_MAX
              and all(abs(w - GAP) < 0.01 for w in plain_w),
              f"{len(pinch_w)} pinches {min(pinch_w):.3f}-{max(pinch_w):.3f}; {len(plain_w)} plain gaps")
    d, strain, force, push, pull = fin_estimate(WIRE_D_MAX, PINCH)
    rep.check(f"{name}: model estimate, fin root strain <= 1 % pushing a {WIRE_D_MAX} wire past the pinch",
              strain <= 0.01, f"{strain:.2%} at {d:.2f} a fin (bending across the layers: the coupon's cycles settle "
              f"it); {force:.1f} N a fin, push in ~{push:.1f} N, pull out ~{pull:.1f} N a comb, before friction")

    gap_y = [s + GAP / 2 for s in starts]
    # A wire seated at the bottom of every gap of every comb, and a full gap's stack of the thickest, touch nothing.
    r = WIRE_D / 2
    seated = [Part.makeCylinder(r, COMB_T + 2, V(x - 1, y, seat + r + 0.01), V(1, 0, 0)) for x in combs_x for y in gap_y]
    standin_check(rep, f"{name}: a {WIRE_D} wire seated at the bottom of all {len(seated)} gaps touches nothing",
                  b, seated)
    rm = WIRE_D_MAX / 2
    stack = [Part.makeCylinder(rm, COMB_T + 2, V(x - 1, y, seat + rm + 0.01 + k * WIRE_D_MAX), V(1, 0, 0))
             for x in combs_x for y in gap_y for k in range(N_HOLD)]
    standin_check(rep, f"{name}: {N_HOLD} wires of {WIRE_D_MAX} stack under the pinch in every gap (one colour of a "
                  f"ribbon and a spare)", b, stack)
    # A whole jumper, housings included, in every gap: straight across, through every comb, the housings beyond the
    # outer combs.
    x0, x1 = cx - bare / 2, cx + bare / 2
    zc = seat + r + 0.01
    h = HOUSING_W / 2
    jumpers = []
    for y in gap_y:
        jumpers.append(Part.makeCylinder(r, bare, V(x0, y, zc), V(1, 0, 0)))
        jumpers.append(Part.makeBox(HOUSING_L, HOUSING_W, HOUSING_W, V(x0 - HOUSING_L, y - h, zc - h)))
        jumpers.append(Part.makeBox(HOUSING_L, HOUSING_W, HOUSING_W, V(x1, y - h, zc - h)))
    # The combs as the solid has them, along x through a fin: the housings' inner ends past the outer combs.
    fin_y = starts[0] + GAP + FIN_T / 2
    found = [(s - 1, t - 1) for s, t in intervals(b, V(-1, fin_y, seat + 0.5), V(gbin.x + 1, fin_y, seat + 0.5))]
    beyond = min(found[0][0] - x0, x1 - found[-1][1])
    ok = standin_check(rep, f"{name}: a {length / 10:.0f} cm jumper, housings included, lies across in every gap "
                       f"touching nothing", b, jumpers)
    rep.check(f"{name}: {len(found)} combs found on the solid; the housings lie {MARGIN} beyond the outer combs",
              ok and len(found) == len(combs_x) and abs(beyond - MARGIN) < 0.01,
              f"combs at x {', '.join(f'{s:.2f}' for s, _ in found)}; housings from {x0:.2f} and {x1:.2f}")
    # A full gap's housings fan out beyond the combs: stacked about the wires' middle, thinnest wires (the most fan).
    mid = seat + N_HOLD * WIRE_D_MIN / 2
    fans = []
    for y in gap_y:
        for k in range(N_HOLD):
            z = mid + (k - (N_HOLD - 1) / 2) * (HOUSING_W + 0.01) - h
            fans.append(Part.makeBox(HOUSING_L, HOUSING_W, HOUSING_W, V(x0 - HOUSING_L, y - h, z)))
            fans.append(Part.makeBox(HOUSING_L, HOUSING_W, HOUSING_W, V(x1, y - h, z)))
    standin_check(rep, f"{name}: a full gap's {N_HOLD} housings, fanned {FAN:.1f} over {MARGIN} "
                  f"({math.degrees(math.atan(FAN / MARGIN)):.0f} degrees), clear the plate and the combs", b, fans)

    gf.check_magnets(rep, name, b, gbin.corner_magnets(), gf.FLOOR_Z)
    gf.export(rep, name, b, OUT, name)
    check_overhangs(rep, name, os.path.join(OUT, name + ".stl"), gf.FLOOR_Z,
                    (0.0, gf.MAG_ENTRY, gf.MAG_DEPTH, gf.FOOT_TOP))
    rep.part(name, outside_mm=[round(gbin.x, 2), round(gbin.y, 2), round(top, 2)], length_mm=round(tip, 2),
             bare_wire_mm=bare, combs_x_mm=[round(x, 2) for x in combs_x], middle_combs=n_mid, gaps=len(starts),
             gap_mm=GAP, pitch_mm=PITCH, pinch_mm=PINCH, seat_z_mm=round(seat, 2), wires_per_gap=N_HOLD,
             plug_past_end_mm=round(past, 2), solid_cm3=round(b.Volume / 1000, 2),
             gap_y_mm=[round(g + GAP / 2, 3) for g in starts])


def coupon(rep):
    name = "gridfinity-wires-coupon"
    starts, end = layout(len(COUPON_PINCH) * GAP + (len(COUPON_PINCH) - 1) * FIN_T + 2 * END_MIN)
    ylen = starts[-1] + GAP + end
    xlen = COUPON_APRON * 2 + COMB_T
    seat = COUPON_BASE_T + COUPON_SPINE
    top = seat + FIN_H
    base = Part.makeBox(xlen, ylen, COUPON_BASE_T)
    gap_y = [s + GAP / 2 for s in starts]
    marks = {k: COUPON_PINCH[1:-1].index(p) + 1 for k, p in enumerate(COUPON_PINCH) if p}
    dots = [Part.makeCylinder(DOT_D / 2, DOT_H + 0.1, V(COUPON_APRON - DOT_FROM - i * DOT_STEP, gap_y[k],
                                                        COUPON_BASE_T - 0.1))
            for k, n in marks.items() for i in range(n)]
    c = comb(COUPON_APRON, 0.0, starts, end, COUPON_PINCH, COUPON_BASE_T - 0.1, seat)
    b = gf.fuse_all([base, c] + dots)

    bb = b.BoundBox
    rep.check(f"{name}: valid, one solid, {xlen:.1f} x {ylen:.1f} x {top:.2f}, on z = 0",
              b.isValid() and len(b.Solids) == 1 and abs(bb.XLength - xlen) < 0.01 and abs(bb.YLength - ylen) < 0.01
              and abs(bb.ZLength - top) < 0.01 and abs(bb.ZMin) < 1e-6,
              f"{bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f}")
    pinch_w, _ = check_combs(rep, name, b, [COUPON_APRON], seat, starts, 0.0, [True])
    tested = [p for p in COUPON_PINCH if p]
    ok = all(abs(w - (p if p else GAP)) < 0.01 for w, p in zip(pinch_w, COUPON_PINCH))
    rep.check(f"{name}: pinches {', '.join(f'{p}' for p in tested)} on the solid (plain ends), each narrower than "
              f"the {WIRE_D} wire; the fins from the root up are the holders'",
              ok and all(p < WIRE_D for p in tested) and abs(top - seat - FIN_H) < 1e-9,
              ", ".join(f"{w:.3f}" for w in pinch_w))
    r = WIRE_D / 2
    seated = [Part.makeCylinder(r, xlen + 2, V(-1, y, seat + r + 0.01), V(1, 0, 0)) for y in gap_y]
    standin_check(rep, f"{name}: a {WIRE_D} wire seated in every gap, across the plate, touches nothing", b, seated)
    counts = [len(intervals(b, V(-1, y, COUPON_BASE_T + DOT_H / 2), V(COUPON_APRON - 0.5, y, COUPON_BASE_T + DOT_H / 2)))
              for y in gap_y]
    rep.check(f"{name}: dots in line with each gap mark its pinch, 1 to {len(tested)}",
              counts == [marks.get(k, 0) for k in range(len(COUPON_PINCH))], f"dots {counts}")
    grams = b.Volume / 1000 * PLA_G_CM3
    rep.check(f"{name}: a few grams (solid, before infill: at most 5 g of PLA)", grams <= 5.0,
              f"{b.Volume / 1000:.2f} cm3, {grams:.1f} g solid")
    gf.export(rep, name, b, OUT, name)
    check_overhangs(rep, name, os.path.join(OUT, name + ".stl"), 0.0, (0.0,))
    rep.part(name, outside_mm=[round(xlen, 2), round(ylen, 2), round(top, 2)], pinches_mm=COUPON_PINCH,
             marks=marks, solid_cm3=round(b.Volume / 1000, 2))


def main():
    rep = gf.Report(OUT, "wires")
    rep.part("design", wire_d_mm=[WIRE_D_MIN, WIRE_D, WIRE_D_MAX], housing_mm=[HOUSING_W, HOUSING_W, HOUSING_L],
             margin_mm=MARGIN, fan_mm=FAN, seat_z_mm=SEAT_Z, fin_h_mm=FIN_H, crest_z_mm=round(CREST_Z, 3),
             estimates={f"{w}": [round(v, 4) for v in fin_estimate(w, PINCH)] for w in (WIRE_D_MIN, WIRE_D, WIRE_D_MAX)})
    for length, nx in HOLDERS:
        holder(rep, length, nx)
    coupon(rep)
    rep.finish()


gf.run(main)
