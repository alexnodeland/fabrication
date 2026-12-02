"""Breadboard holder: a 1x5x3U Gridfinity bin that keeps three full-size (830-point) and three mini (170-point)
breadboards standing on edge.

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

# The boards (estimated from common listings, not measured): length, height standing on edge, thickness with the
# adhesive backing. A full-size board is 165.1 x 54.6 x 8.5 without its backing; a mini 46.5 x 34.5 x 8.5.
LARGE = (165.1, 54.6, 10.0)
SMALL = (34.5, 46.5, 10.0)  # stands on its 34.5 side across the bin, 46.5 tall
COUNT = 3  # of each
END = 0.5  # clearance at each end of a slot
DIVIDER = 1.2  # three lines, as the resistor bins'
MIN_PLAY = 1.0  # a slot at least this much wider than a board


def layout(gbin):
    """The slot boxes: long ones along the bin from the front, then a cross divider, then short ones across. Laid
    out in the opening at the rim, the narrowest place: under it the wall steps in to the lip at 45 degrees."""
    x0, y0, x1, y1 = gbin.inner_box(gbin.rim)
    w = (x1 - x0 - (COUNT - 1) * DIVIDER) / COUNT
    long_y1 = y0 + LARGE[0] + 2 * END
    longs = [(x0 + k * (w + DIVIDER), y0, x0 + k * (w + DIVIDER) + w, long_y1) for k in range(COUNT)]
    s0 = long_y1 + DIVIDER
    d = (y1 - s0 - (COUNT - 1) * DIVIDER) / COUNT
    shorts = [(x0, s0 + k * (d + DIVIDER), x1, s0 + k * (d + DIVIDER) + d) for k in range(COUNT)]
    walls = [(b[2], -1.0, b[2] + DIVIDER, long_y1) for b in longs[:-1]]
    walls += [(-1.0, long_y1, gbin.x + 1.0, s0)]
    walls += [(-1.0, b[3], gbin.x + 1.0, b[3] + DIVIDER) for b in shorts[:-1]]
    return longs, shorts, walls, w, d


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
    longs, shorts, walls, w, d = layout(gbin)
    inner = gf.fuse_all([gf.box_solid(wb, gf.FLOOR_Z - 0.1, gbin.rim) for wb in walls]).common(env)
    b = env.cut(gbin.pocket()).fuse(inner).removeSplitter()
    b = b.cut(gf.fuse_all([gf.magnet_hole(c) for c in gbin.corner_magnets()])).removeSplitter()

    gf.check_solid(rep, NAME, b, gbin.x, gbin.y, gbin.top)
    gf.check_lip(rep, NAME, b, gbin)
    rep.check(f"{NAME}: {COUNT} long slots {w:.2f} wide and {COUNT} short ones {d:.2f} wide, for boards "
              f"{LARGE[2]} thick (>= {MIN_PLAY} of play)", min(w, d) >= LARGE[2] + MIN_PLAY,
              f"long {longs[0][3] - longs[0][1]:.1f}, short {shorts[0][2] - shorts[0][0]:.1f} long; dividers {DIVIDER}")
    boards = [board(s, True, LARGE) for s in longs] + [board(s, False, SMALL) for s in shorts]
    hits = max(p.common(b).Volume for p in boards)
    rep.check(f"{NAME}: three {LARGE[0]} x {LARGE[1]} boards and three {SMALL[1]} x {SMALL[0]} minis stand on edge, "
              f"on the floor, touching nothing", hits < 1e-6, f"overlap {hits:.4f} mm3")
    # Clearance at each end of a slot: a board END longer each end would just touch.
    longer = [board(s, True, (LARGE[0] + 2 * END + 0.2, LARGE[1], LARGE[2])) for s in longs[:1]]
    rep.check(f"{NAME}: {END} clear at each end of a long slot", longer[0].common(b).Volume > 0, "")
    mid = (longs[0][2] + longs[1][0]) / 2
    probe = Part.makeBox(0.2, 0.2, 0.2, V(mid - 0.1, 80.0, gbin.rim - 0.25))
    rep.check(f"{NAME}: dividers reach the rim", probe.common(b).Volume > 0.007, f"rim {gbin.rim:.1f}")
    gf.check_magnets(rep, NAME, b, gbin.corner_magnets(), gf.FLOOR_Z)
    gf.export(rep, NAME, b, OUT, NAME)
    rep.part(NAME, outside_mm=[round(gbin.x, 2), round(gbin.y, 2), round(gbin.top, 2)],
             long_slot_mm=[round(w, 2), round(longs[0][3] - longs[0][1], 2)],
             short_slot_mm=[round(shorts[0][2] - shorts[0][0], 2), round(d, 2)],
             board_tops_mm=[round(gf.FLOOR_Z + LARGE[1], 2), round(gf.FLOOR_Z + SMALL[1], 2)],
             solid_cm3=round(b.Volume / 1000, 2))
    rep.finish()


gf.run(main)
