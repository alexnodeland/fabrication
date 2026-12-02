"""Breadboard holder: a 1x5x3U Gridfinity bin that keeps two full-size (830-point) and two mini (170-point)
breadboards standing on edge, with a narrow spare slot beside each pair.

    cd electronics && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd breadboards.py

Writes out/gridfinity-breadboards-1x5x3u (.stl, .step) and out/breadboards.json with every check; exits 1 if any
fails. Sized from the boards and our standards; see README.md.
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
NAME = "gridfinity-breadboards-1x5x3u"
NX, NY, NU = 1, 5, 3

# The boards: length, height standing on edge, thickness with the adhesive backing. A full-size board is 6.5 in long
# and just under half an inch thick (measured with a ruler, 2026-12-02); its height and the mini's sizes are
# estimated from common listings, the mini as thick as the full-size.
LARGE = (165.1, 54.6, 12.5)
SMALL = (34.5, 46.5, 12.5)  # stands on its 34.5 side across the bin, 46.5 tall
COUNT = 2  # of each: three of these don't fit across one cell (2026-12-02)
END = 0.5  # clearance at each end of a slot
DIVIDER = 1.2  # three lines, as the resistor bins'
PLAY = 1.0  # a slot this much wider than a board; what's left over in a section is a spare slot
MIN_SPARE = 4.0  # a spare slot at least this wide, or the room goes to the boards' slots


def split(a, b, w, middle):
    """COUNT slots of width w from a to b, DIVIDER apart, and a spare slot with what's left: in the middle or at the
    end. If the spare would be under MIN_SPARE, the boards' slots share the room instead. Returns (slots, spare)."""
    spare = b - a - COUNT * w - COUNT * DIVIDER
    if spare < MIN_SPARE:
        w = (b - a - (COUNT - 1) * DIVIDER) / COUNT
        return [(a + k * (w + DIVIDER), a + k * (w + DIVIDER) + w) for k in range(COUNT)], None
    if middle and COUNT == 2:
        return [(a, a + w), (b - w, b)], (a + w + DIVIDER, b - w - DIVIDER)
    slots = [(a + k * (w + DIVIDER), a + k * (w + DIVIDER) + w) for k in range(COUNT)]
    return slots, (slots[-1][1] + DIVIDER, b)


def layout(gbin):
    """The slots: long ones along the bin from the front, then a cross divider, then short ones across, and a spare
    slot in each section. Laid out in the opening at the rim, the narrowest place: under it the wall steps in to the
    lip at 45 degrees."""
    x0, y0, x1, y1 = gbin.inner_box(gbin.rim)
    long_y1 = y0 + LARGE[0] + 2 * END
    xs, xspare = split(x0, x1, LARGE[2] + PLAY, middle=True)
    longs = [(a, y0, b, long_y1) for a, b in xs]
    s0 = long_y1 + DIVIDER
    ys, yspare = split(s0, y1, SMALL[2] + PLAY, middle=False)
    shorts = [(x0, a, x1, b) for a, b in ys]
    spares = ([(xspare[0], y0, xspare[1], long_y1)] if xspare else []) + ([(x0, yspare[0], x1, yspare[1])] if yspare else [])
    # Walls: between neighbouring slots along x in the long section, and between rows along y behind it.
    edges_x = sorted({a for a, _ in xs} | {b for _, b in xs} | (set(xspare) if xspare else set()))
    walls = [(e, -1.0, e + DIVIDER, long_y1) for e in edges_x if x0 + 1e-6 < e < x1 - 1e-6 and
             any(abs(e - b) < 1e-6 for _, b in xs + ([xspare] if xspare else []))]
    walls += [(-1.0, long_y1, gbin.x + 1.0, s0)]
    rows = sorted(ys + ([yspare] if yspare else []))
    walls += [(-1.0, r[1], gbin.x + 1.0, r[1] + DIVIDER) for r in rows[:-1]]
    w = xs[0][1] - xs[0][0]
    d = ys[0][1] - ys[0][0]
    return longs, shorts, spares, walls, w, d


def board(box, along_y, size):
    """A board standing on edge in the middle of a slot, on the floor."""
    length, height, thick = size
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    if along_y:
        return Part.makeBox(thick, length, height, V(cx - thick / 2, cy - length / 2, gf.FLOOR_Z))
    return Part.makeBox(length, thick, height, V(cx - length / 2, cy - thick / 2, gf.FLOOR_Z))


def main():
    rep = gf.Report(OUT, "breadboards")
    gbin = gf.Bin(NX, NY, NU)
    env = gbin.envelope()
    longs, shorts, spares, walls, w, d = layout(gbin)
    inner = gf.fuse_all([gf.box_solid(wb, gf.FLOOR_Z - 0.1, gbin.rim) for wb in walls]).common(env)
    b = env.cut(gbin.pocket()).fuse(inner).removeSplitter()
    b = b.cut(gf.fuse_all([gf.magnet_hole(c) for c in gbin.corner_magnets()])).removeSplitter()

    gf.check_solid(rep, NAME, b, gbin.x, gbin.y, gbin.top)
    gf.check_lip(rep, NAME, b, gbin)
    spare_w = [round(min(s[2] - s[0], s[3] - s[1]), 2) for s in spares]
    rep.check(f"{NAME}: {COUNT} long slots {w:.2f} wide and {COUNT} short ones {d:.2f} wide, for boards "
              f"{LARGE[2]} thick (>= {PLAY} of play); spare slots {spare_w}",
              min(w, d) >= LARGE[2] + PLAY - 1e-6 and all(sw >= MIN_SPARE for sw in spare_w),
              f"long {longs[0][3] - longs[0][1]:.1f}, short {shorts[0][2] - shorts[0][0]:.1f} long; dividers {DIVIDER}")
    boards = [board(s, True, LARGE) for s in longs] + [board(s, False, SMALL) for s in shorts]
    hits = max(p.common(b).Volume for p in boards)
    rep.check(f"{NAME}: {COUNT} {LARGE[0]} x {LARGE[1]} x {LARGE[2]} boards and {COUNT} {SMALL[1]} x {SMALL[0]} minis "
              f"stand on edge, on the floor, touching nothing", hits < 1e-6, f"overlap {hits:.4f} mm3")
    # Clearance at each end of a slot: a board END longer each end would just touch.
    longer = [board(s, True, (LARGE[0] + 2 * END + 0.2, LARGE[1], LARGE[2])) for s in longs[:1]]
    rep.check(f"{NAME}: {END} clear at each end of a long slot", longer[0].common(b).Volume > 0, "")
    mid = walls[0][0] + DIVIDER / 2  # the first divider's middle
    probe = Part.makeBox(0.2, 0.2, 0.2, V(mid - 0.1, 80.0, gbin.rim - 0.25))
    rep.check(f"{NAME}: dividers reach the rim", probe.common(b).Volume > 0.007, f"rim {gbin.rim:.1f}")
    gf.check_magnets(rep, NAME, b, gbin.corner_magnets(), gf.FLOOR_Z)
    gf.export(rep, NAME, b, OUT, NAME)
    rep.part(NAME, outside_mm=[round(gbin.x, 2), round(gbin.y, 2), round(gbin.top, 2)],
             long_slot_mm=[round(w, 2), round(longs[0][3] - longs[0][1], 2)],
             short_slot_mm=[round(shorts[0][2] - shorts[0][0], 2), round(d, 2)],
             spare_slots_mm=[[round(v, 2) for v in s] for s in spares], boards=COUNT,
             long_slots=[[round(v, 2) for v in s] for s in longs], short_slots=[[round(v, 2) for v in s] for s in shorts],
             board_tops_mm=[round(gf.FLOOR_Z + LARGE[1], 2), round(gf.FLOOR_Z + SMALL[1], 2)],
             solid_cm3=round(b.Volume / 1000, 2))
    rep.finish()


gf.run(main)
