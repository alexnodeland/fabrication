"""Gridfinity 2x1x3U holders for the Bambu Lab X2D (H2/P2S family) hotend and its silicone sock.

Run headless:
    /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build.py

Builds two bins + two fit coupons, validates them, and writes STL + STEP into out/.
Every dimension that came from photos (not a datasheet) is a named parameter below;
change it, rerun, reprint the coupon.
"""

import json
import math
import os
import sys

import FreeCAD as App
import MeshPart
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
OUT = os.path.join(HERE, "out")
REF = os.path.join(OUT, "ref")
os.makedirs(REF, exist_ok=True)

# ---------------------------------------------------------------------------
# Gridfinity standard (kennetek/gridfinity-rebuilt-openscad src/core/standard.scad)
# ---------------------------------------------------------------------------
PITCH = 42.0
CELL = 41.5  # BASE_TOP_DIMENSIONS
R_OUT = 3.75  # BASE_TOP_RADIUS
UNIT_H = 7.0
NX, NY, NU = 2, 1, 3
BIN_X = NX * PITCH - (PITCH - CELL)  # 83.5
BIN_Y = NY * PITCH - (PITCH - CELL)  # 41.5
RIM_Z = NU * UNIT_H  # 21.0, height excluding the stacking lip
# foot profile (inset, z) from the bottom: 0.8 chamfer, 1.8 vertical, 2.15 chamfer
FOOT = [(2.95, 0.0), (2.15, 0.8), (2.15, 2.6), (0.0, 4.75)]
FOOT_TOP = 4.75
# stacking lip inner profile (STACKING_LIP_LINE), going up from the rim: 0.7 chamfer (inset 2.6 -> 1.9),
# 1.8 vertical, 1.9 chamfer out to the outer edge. It mirrors the foot of the bin stacked on top.
# The spec ends in a knife edge; we stop the last chamfer at a LIP_LAND flat so it prints
# (kennetek fillets it with r 0.6 instead).
LIP_H = 4.4
LIP_LAND = 0.5
LIP_IN = 2.6  # inner inset of the lip at its base: nothing may poke outside this line
LIP_TOP = RIM_Z + LIP_H  # 25.4

# ---------------------------------------------------------------------------
# X2D hotend, measured from Bambu Lab's product photos (FAH059 front, FAH060 side,
# FAH061 high-flow), scaled by the store's "Length 49.2 mm". u runs along the axis
# from the top of the inlet stub (u=0) to the nozzle tip.
# ---------------------------------------------------------------------------
H_LEN = 49.2
STUB_L, STUB_D = 3.3, 4.7
HS_U0, HS_U1 = 3.3, 19.2  # heatsink along the axis (15.9)
HS_W = 17.6  # across the label face
HS_D = 21.8  # through the fins (label face to back), envelope incl. the top latch plate
NECK_U1, NECK_D = 22.0, 4.9
SLV_U1 = 43.6  # flat steel sleeve 22.0..43.6
SLV_W, SLV_T = 9.9, 5.7  # sleeve is a flat bar, wide in the label direction
TAB_U0, TAB_U1, TAB_OUT = 22.1, 23.5, 5.0  # latch tab on the sleeve, sticks out 5.0 from the axis
TAPER_U1 = 45.9
TIP_D0, TIP_D1 = 2.95, 1.25

# X2D silicone sock, front outline from Bambu's P2S/X2D sock photo (proportions exact),
# absolute size from its width.  THICKNESS IS AN ESTIMATE (no side view anywhere).
SOCK_W = 19.5
SOCK_L = 34.1
SOCK_T = 16.5  # <- estimate; print the coupon

# ---------------------------------------------------------------------------
# Fit
# ---------------------------------------------------------------------------
C_HS = 1.2  # heatsink pocket clearance per side. Generous on purpose: the product photos give
            # 17.6 wide, a tray photo suggested up to ~19.8; a storage pocket loses nothing by being loose
C_SLV = 0.5  # sleeve channel clearance per side
C_SOCK = 1.0  # sock outline offset (silicone is soft)
HS_FLOOR = 1.2  # heatsink rests here (inside the foot; below the foot top)
SOCK_FLOOR = 6.0  # sock pockets cross the foot gap, so stay above it (gap tops out at 4.75)
DIV = 2.4  # wall between sock pockets

# Layout: two hotends head-to-tail, labels up. A has its stub at -X, B is A rotated 180 deg.
SEP = 12.9  # axis-to-axis in Y (leaves a 2.0 wall between the sleeve channels)
YA = BIN_Y / 2 - SEP / 2
XA0 = 4.0  # A's stub top, from the bin's -X outer face
Z_AX = HS_FLOOR + HS_D / 2  # hotend axis height (label up)
CTR = V(BIN_X / 2, BIN_Y / 2, 0)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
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


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def capsule_x(xa, xb, y, z, r):
    """Cylinder along X from xa to xb (sphere centres) with spherical ends."""
    c = Part.makeCylinder(r, xb - xa, V(xa, y, z), V(1, 0, 0))
    return c.fuse([Part.makeSphere(r, V(xa, y, z)), Part.makeSphere(r, V(xb, y, z))]).removeSplitter()


def rot180(shape):
    s = shape.copy()
    s.rotate(CTR, V(0, 0, 1), 180)
    return s


def fuse_all(shapes):
    out = shapes[0]
    if len(shapes) > 1:
        out = out.fuse(shapes[1:])
    return out.removeSplitter()


# ---------------------------------------------------------------------------
# Gridfinity envelope: feet + body + stacking lip
# ---------------------------------------------------------------------------
def gridfinity_envelope():
    feet = []
    for i in range(NX):
        for j in range(NY):
            x0, y0 = i * PITCH, j * PITCH
            secs = [inset_rrect(x0, y0, x0 + CELL, y0 + CELL, ins, z) for ins, z in FOOT]
            feet.append(Part.makeLoft(secs, True, True))
    body = Part.Face(rrect(0, 0, BIN_X, BIN_Y, R_OUT, FOOT_TOP)).extrude(V(0, 0, RIM_Z - FOOT_TOP))
    ring = Part.Face(rrect(0, 0, BIN_X, BIN_Y, R_OUT, RIM_Z)).extrude(V(0, 0, LIP_H))
    lip_profile = [(LIP_IN + 0.01, RIM_Z - 0.01), (1.9, RIM_Z + 0.7), (1.9, RIM_Z + 2.5),
                   (LIP_LAND, RIM_Z + 2.5 + (1.9 - LIP_LAND)), (LIP_LAND, LIP_TOP + 0.1)]
    inner = Part.makeLoft([inset_rrect(0, 0, BIN_X, BIN_Y, ins, z) for ins, z in lip_profile], True, True)
    ring = ring.cut(inner)
    return fuse_all(feet + [body, ring])


# ---------------------------------------------------------------------------
# Hotend: cutting tools (pocket) and a reference body (for checks + renders)
# ---------------------------------------------------------------------------
def hotend_tools(x0=XA0, y=YA, scoop=True):
    t = []
    # heatsink pocket
    t.append(box(x0 + HS_U0 - C_HS, x0 + HS_U1 + C_HS, y - HS_W / 2 - C_HS, y + HS_W / 2 + C_HS, HS_FLOOR, 40))
    # inlet stub slot
    t.append(box(x0 - 0.5, x0 + HS_U0 + 0.1, y - STUB_D / 2 - 0.6, y + STUB_D / 2 + 0.6,
                 Z_AX - STUB_D / 2 - 0.6, 40))
    # neck + sleeve + taper + tip channel (sleeve flat face rests on its floor)
    w = SLV_W / 2 + C_SLV
    t.append(box(x0 + HS_U1 - 0.1, x0 + H_LEN + 1.5, y - w, y + w, Z_AX - SLV_T / 2 - C_SLV, 40))
    # relief for the latch tab, whichever way up the hotend goes in
    t.append(box(x0 + TAB_U0 - 0.6, x0 + TAB_U1 + 1.0, y - w, y + w, Z_AX - TAB_OUT - 0.6, 40))
    if scoop:
        # finger scoop beside the heatsink (the side away from the wall)
        r = 9.0
        ys = y + HS_W / 2 + C_HS + 3.5
        t.append(capsule_x(x0 + 8.5, x0 + 14.0, ys, RIM_Z - 1.5, r))
    return t


def hotend_ref(x0=XA0, y=YA, tab_up=True):
    """Reference hotend, label up, axis along +X. Returns dict of named parts."""
    zc = Z_AX
    parts = {}
    parts["stub"] = Part.makeCylinder(STUB_D / 2, STUB_L, V(x0, y, zc), V(1, 0, 0))
    # heatsink: label block + fin stack + spine, envelope HS_W x HS_D
    hs_x0, hs_x1 = x0 + HS_U0, x0 + HS_U1
    label_l = 2.9
    pieces = [box(hs_x1 - label_l, hs_x1, y - HS_W / 2, y + HS_W / 2, zc - HS_D / 2, zc + HS_D / 2)]
    pieces.append(box(hs_x0, hs_x1 - label_l, y - HS_W / 2, y + HS_W / 2, zc - 2.4, zc + 2.4))  # spine
    n_fin, fin_t = 8, 0.75
    pitch = (hs_x1 - label_l - hs_x0 - fin_t) / (n_fin - 1)
    for k in range(n_fin):
        fx = hs_x0 + k * pitch
        pieces.append(box(fx, fx + fin_t, y - HS_W / 2, y + HS_W / 2, zc - HS_D / 2, zc + HS_D / 2))
    parts["heatsink"] = fuse_all(pieces)
    parts["neck"] = Part.makeCylinder(NECK_D / 2, NECK_U1 - HS_U1 + 0.2, V(x0 + HS_U1 - 0.1, y, zc), V(1, 0, 0))
    slv = box(x0 + NECK_U1, x0 + SLV_U1, y - SLV_W / 2, y + SLV_W / 2, zc - SLV_T / 2, zc + SLV_T / 2)
    slv = slv.makeFillet(1.6, [e for e in slv.Edges if abs(e.tangentAt(e.FirstParameter).x) > 0.99])
    tz = (zc + SLV_T / 2 - 0.2, zc + TAB_OUT) if tab_up else (zc - TAB_OUT, zc - SLV_T / 2 + 0.2)
    tab = box(x0 + TAB_U0, x0 + TAB_U1, y - 3.0, y + 3.0, *tz)
    taper = Part.makeCone(SLV_W / 2 - 0.6, 3.2, TAPER_U1 - SLV_U1, V(x0 + SLV_U1, y, zc), V(1, 0, 0))
    taper = taper.common(box(x0 + SLV_U1 - 1, x0 + TAPER_U1 + 1, y - 9, y + 9, zc - SLV_T / 2, zc + SLV_T / 2))
    parts["sleeve"] = fuse_all([slv, tab, taper])
    parts["tip"] = Part.makeCone(TIP_D0 / 2, TIP_D1 / 2, H_LEN - TAPER_U1, V(x0 + TAPER_U1, y, zc), V(1, 0, 0))
    return parts


def hotend_envelope(x0=XA0, y=YA, tab_up=True):
    """Conservative solid envelope used for the interference checks."""
    p = hotend_ref(x0, y, tab_up)
    hs = box(x0 + HS_U0, x0 + HS_U1, y - HS_W / 2, y + HS_W / 2, Z_AX - HS_D / 2, Z_AX + HS_D / 2)
    return fuse_all([p["stub"], hs, p["neck"], p["sleeve"], p["tip"]])


# ---------------------------------------------------------------------------
# Sock
# ---------------------------------------------------------------------------
def sock_half_outline():
    """Right half (x >= 0) of the sock's face outline in mm; y=0 at the clip-tab end.

    Traced from Bambu's P2S/X2D sock photo (sock = 135 x 236 px): clip tab 50 px wide x 35 px,
    body 135 px wide with ~3.5 mm top corners, steps in to 114 px at 144-168 px, lower part to
    210 px, then a chamfer to 60 px wide at the bottom. Scaled so the width is SOCK_W.
    """
    s = SOCK_W / 135.0
    hw, r = SOCK_W / 2, 3.5
    pts = [(25 * s, 0.0), (25 * s, 35 * s), (hw - r, 35 * s)]
    for k in range(1, 9):  # top corner arc, centre (hw - r, 35s + r)
        a = math.radians(90 - 90 * k / 8)
        pts.append((hw - r + r * math.cos(a), 35 * s + r - r * math.sin(a)))
    pts += [(hw, 144 * s), (57 * s, 168 * s), (57 * s, 210 * s), (30 * s, 236 * s)]
    return pts


def sock_face(cx, y0, z, offset=0.0):
    half = sock_half_outline()
    right = [V(cx + x, y0 + yy, z) for x, yy in half]
    left = [V(cx - x, y0 + yy, z) for x, yy in reversed(half)]
    poly = right + left
    poly.append(poly[0])
    f = Part.Face(Part.makePolygon(poly))
    if offset:
        f = f.makeOffset2D(offset, join=0)
    return f


def sock_layout():
    pitch = SOCK_W + 2 * C_SOCK + DIV
    y0 = BIN_Y / 2 - SOCK_L / 2
    return [(BIN_X / 2 + (k - 1) * pitch, y0) for k in range(3)]


def sock_tools():
    t = [sock_face(cx, y0, SOCK_FLOOR, C_SOCK).extrude(V(0, 0, 40)) for cx, y0 in sock_layout()]
    # one long finger scoop across all three pockets at the body's widest part
    yb = sock_layout()[0][1] + 13.0
    t.append(capsule_x(3.5 + 10.0, BIN_X - 3.5 - 10.0, yb, RIM_Z + 5.0, 10.0))
    return t


def sock_ref(cx, y0):
    f = sock_face(cx, y0, SOCK_FLOOR)
    s = f.extrude(V(0, 0, SOCK_T))
    try:
        top = [e for e in s.Edges if abs(e.BoundBox.ZMin - (SOCK_FLOOR + SOCK_T)) < 1e-6 and e.BoundBox.ZLength < 1e-6]
        s = s.makeFillet(2.0, top)
    except Exception:
        pass
    return s


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------
def tools_hotend_bin():
    a = hotend_tools()
    return a + [rot180(t) for t in a]


def build_hotend_bin(env):
    return env.cut(fuse_all(tools_hotend_bin())).removeSplitter()


def build_sock_bin(env):
    return env.cut(fuse_all(sock_tools())).removeSplitter()


def build_hotend_coupon():
    zt = Z_AX + 1.0
    blk = box(XA0 - 2.5, XA0 + H_LEN + 3.5, YA - 12.5, YA + 12.5, 0, zt)
    blk = blk.makeFillet(1.0, [e for e in blk.Edges if e.BoundBox.ZLength > 1])
    tools = [t.translate(V(0, 0, 0)) for t in hotend_tools(scoop=False)]
    return blk.cut(fuse_all(tools)).removeSplitter()


def build_sock_coupon():
    floor, wall_h = 1.2, 8.0
    cx, y0 = 0.0, 0.0
    pocket = sock_face(cx, y0, floor, C_SOCK).extrude(V(0, 0, 40))
    bb = pocket.BoundBox
    blk = box(bb.XMin - 2.4, bb.XMax + 2.4, bb.YMin - 2.4, bb.YMax + 2.4, 0, floor + wall_h)
    return blk.cut(pocket).removeSplitter()


# ---------------------------------------------------------------------------
# checks
# ---------------------------------------------------------------------------
REPORT = {}


def check(name, ok, detail=""):
    REPORT.setdefault("checks", []).append({"check": name, "ok": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + (" - " + detail if detail else ""))


def interference(solid, body):
    c = solid.common(body)
    return c.Volume if not c.isNull() else 0.0


def lift_clear(solid, body, to_z=LIP_TOP + 1.0, step=1.0):
    worst = 0.0
    z = 0.0
    while z <= to_z:
        worst = max(worst, interference(solid.translated(V(0, 0, z)), body))
        z += step
    return worst


def min_wall(tools, env):
    """Smallest distance from any cavity to the outside skin below the rim (sides + bottom)."""
    skin = [f for f in env.Faces if f.BoundBox.ZMax <= RIM_Z + 1e-6
            and not (f.BoundBox.ZLength < 1e-6 and abs(f.BoundBox.ZMax - RIM_Z) < 1e-6)]  # not the open top
    sk = Part.Compound(skin)
    return min(t.common(env).distToShape(sk)[0] if not t.common(env).isNull() else 99 for t in tools)


def mesh_of(shape, path):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.15, Relative=False)
    m.write(path)
    return m


def main():
    env = gridfinity_envelope()
    check("envelope valid", env.isValid() and len(env.Solids) == 1, f"{len(env.Solids)} solid(s)")
    bb = env.BoundBox
    probes = {RIM_Z + 0.35: 2.25, RIM_Z + 1.5: 1.9, RIM_Z + 2.4: 1.9, RIM_Z + 3.5: 0.9}
    errs = []
    for z, want in probes.items():
        sec = env.slice(V(0, 0, 1), z)
        inner = min((w for w in sec), key=lambda w: w.BoundBox.XLength)
        got = inner.BoundBox.XMin
        errs.append(abs(got - want))
    check("stacking lip profile 0.7/1.8/1.9 (insets at 4 heights)", max(errs) < 0.02,
          ", ".join(f"z{z:.2f}:{e:.3f}" for z, e in zip(probes, errs)))
    check("envelope bbox 83.5 x 41.5 x 25.4",
          abs(bb.XLength - 83.5) < 0.01 and abs(bb.YLength - 41.5) < 0.01 and abs(bb.ZLength - LIP_TOP) < 0.01,
          f"{bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f}")

    # ---------------- hotend bin ----------------
    hb = build_hotend_bin(env)
    check("hotend bin valid, one solid", hb.isValid() and len(hb.Solids) == 1, f"vol {hb.Volume:.0f} mm3")
    for tab_up in (True, False):
        ea = hotend_envelope(tab_up=tab_up)
        eb = rot180(ea)
        tag = "tab up" if tab_up else "tab down"
        check(f"hotend A seats, zero interference ({tag})", interference(ea, hb) < 1e-3, f"{interference(ea, hb):.4f} mm3")
        check(f"hotend B seats, zero interference ({tag})", interference(eb, hb) < 1e-3, f"{interference(eb, hb):.4f} mm3")
        check(f"hotends lift straight out ({tag})", max(lift_clear(ea, hb), lift_clear(eb, hb)) < 1e-3)
    ea = hotend_envelope()
    check("hotends clear each other", interference(ea, rot180(ea)) < 1e-6)
    top = ea.BoundBox.ZMax
    check("hotend top stays under the lip top", top < LIP_TOP - 1.0, f"top {top:.2f} vs lip {LIP_TOP:.2f} (rim {RIM_Z})")
    check("hotends inside the lip opening",
          ea.BoundBox.XMin >= LIP_IN and ea.BoundBox.YMin >= LIP_IN and rot180(ea).BoundBox.YMax <= BIN_Y - LIP_IN,
          f"A xmin {ea.BoundBox.XMin:.2f}, A ymin {ea.BoundBox.YMin:.2f}, B ymax {rot180(ea).BoundBox.YMax:.2f}")
    w = min_wall(tools_hotend_bin(), env)
    check("hotend bin min wall to outside >= 1.2", w >= 1.2, f"{w:.2f} mm")
    a_t = fuse_all(hotend_tools(scoop=False))
    sep = a_t.distToShape(rot180(a_t))[0]
    check("wall between the two hotend pockets >= 1.6", sep >= 1.6, f"{sep:.2f} mm")

    # ---------------- sock bin ----------------
    sb = build_sock_bin(env)
    check("sock bin valid, one solid", sb.isValid() and len(sb.Solids) == 1, f"vol {sb.Volume:.0f} mm3")
    socks = [sock_ref(cx, y0) for cx, y0 in sock_layout()]
    worst = max(interference(s, sb) for s in socks)
    check("socks seat, zero interference", worst < 1e-3, f"{worst:.4f} mm3")
    check("socks lift straight out", max(lift_clear(s, sb) for s in socks) < 1e-3)
    st = max(s.BoundBox.ZMax for s in socks)
    check("sock top stays under the lip top", st < LIP_TOP - 1.0, f"top {st:.2f} (est. thickness {SOCK_T})")
    sbb = Part.makeCompound(socks).BoundBox
    check("socks inside the lip opening", sbb.XMin >= LIP_IN and sbb.YMin >= LIP_IN - 1e-6 and sbb.YMax <= BIN_Y - LIP_IN,
          f"x {sbb.XMin:.2f}..{sbb.XMax:.2f}, y {sbb.YMin:.2f}..{sbb.YMax:.2f}")
    w = min_wall(sock_tools()[:3], env)
    check("sock bin min wall to outside >= 1.2", w >= 1.2, f"{w:.2f} mm")
    pk = [sock_face(cx, y0, SOCK_FLOOR, C_SOCK).extrude(V(0, 0, 10)) for cx, y0 in sock_layout()]
    div = min(pk[0].distToShape(pk[1])[0], pk[1].distToShape(pk[2])[0])
    check("divider between sock pockets >= 1.6", div >= 1.6, f"{div:.2f} mm")

    # ---------------- coupons ----------------
    hc = build_hotend_coupon()
    sc = build_sock_coupon()
    check("coupons valid", hc.isValid() and sc.isValid())

    # both coupons on one plate: side by side, 8 mm apart, centred in Y, flat on z=0
    gap = 8.0
    a = hc.translated(V(-hc.BoundBox.XMin, -hc.BoundBox.Center.y, 0))
    b = sc.translated(V(a.BoundBox.XMax + gap - sc.BoundBox.XMin, -sc.BoundBox.Center.y, 0))
    plate = Part.makeCompound([a, b])
    pbb = plate.BoundBox
    check("coupon plate: 2 bodies, no overlap, flat on the bed",
          len(plate.Solids) == 2 and a.distToShape(b)[0] >= gap - 0.01 and abs(pbb.ZMin) < 1e-6,
          f"{pbb.XLength:.1f} x {pbb.YLength:.1f} x {pbb.ZLength:.1f} mm, gap {a.distToShape(b)[0]:.1f}")

    # ---------------- export ----------------
    outs = {
        "x2d-hotend-bin-2x1x3u": (hb, 1),
        "x2d-sock-bin-2x1x3u": (sb, 1),
        "coupon-hotend-fit": (hc, 1),
        "coupon-sock-fit": (sc, 1),
        "coupons-plate": (plate, 2),
    }
    for name, (shp, bodies) in outs.items():
        shp.exportStep(os.path.join(OUT, name + ".step"))
        m = mesh_of(shp, os.path.join(OUT, name + ".stl"))
        ok = m.isSolid() and not m.hasNonManifolds() and m.countComponents() == bodies
        check(f"{name}.stl watertight", ok, f"{m.CountFacets} facets, {m.countComponents()} body(ies)")

    # reference parts for renders
    ref = hotend_ref()
    for k, s in ref.items():
        mesh_of(s, os.path.join(REF, f"hotendA_{k}.stl"))
        mesh_of(rot180(s), os.path.join(REF, f"hotendB_{k}.stl"))
    for i, s in enumerate(socks):
        mesh_of(s, os.path.join(REF, f"sock{i}.stl"))

    REPORT["dims"] = {
        "bin": [BIN_X, BIN_Y, RIM_Z, LIP_TOP],
        "hotend_top_z": round(top, 2),
        "sock_top_z": round(st, 2),
        "hotend_axis_z": round(Z_AX, 2),
        "params": {k: v for k, v in globals().items() if k.isupper() and isinstance(v, (int, float))},
    }
    with open(os.path.join(OUT, "report.json"), "w") as fh:
        json.dump(REPORT, fh, indent=2)
    fails = [c for c in REPORT["checks"] if not c["ok"]]
    print(f"\n{len(REPORT['checks']) - len(fails)}/{len(REPORT['checks'])} checks passed")
    return 1 if fails else 0


try:
    rc = main()
    if rc:
        sys.exit(rc)
except SystemExit:
    raise
except Exception:  # freecadcmd prints an exception and exits 0, so make would go on: fail the build instead
    import traceback

    traceback.print_exc()
    sys.exit(1)
