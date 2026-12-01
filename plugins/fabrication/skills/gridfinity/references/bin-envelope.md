# A Gridfinity bin envelope in FreeCAD

From gridfinity-x2d's `build.py` (FreeCAD 1.1.4, about 8 s for two bins and two coupons with all checks). The
envelope is the empty solid bin: feet, body and stacking lip. Pockets are then cut out of it.

```python
PITCH, CELL, R_OUT, UNIT_H = 42.0, 41.5, 3.75, 7.0
NX, NY, NU = 2, 1, 3
BIN_X = NX * PITCH - (PITCH - CELL)                 # 83.5
BIN_Y = NY * PITCH - (PITCH - CELL)                 # 41.5
RIM_Z = NU * UNIT_H                                  # 21.0
FOOT = [(2.95, 0.0), (2.15, 0.8), (2.15, 2.6), (0.0, 4.75)]   # (inset, z)
FOOT_TOP = 4.75
LIP_H, LIP_LAND, LIP_IN = 4.4, 0.5, 2.6
LIP_TOP = RIM_Z + LIP_H                              # 25.4


def rrect(x0, y0, x1, y1, r, z):
    """Closed rounded-rectangle wire at height z: 4 lines and 4 arcs, the same topology always, so any two loft."""
    r = max(r, 0.05)
    pts = [(V(x0 + r, y0, z), V(x1 - r, y0, z)), (V(x1, y0 + r, z), V(x1, y1 - r, z)),
           (V(x1 - r, y1, z), V(x0 + r, y1, z)), (V(x0, y1 - r, z), V(x0, y0 + r, z))]
    corners = [(V(x1 - r, y0 + r, z), V(x1 - r, y0, z), V(x1, y0 + r, z)),
               (V(x1 - r, y1 - r, z), V(x1, y1 - r, z), V(x1 - r, y1, z)),
               (V(x0 + r, y1 - r, z), V(x0 + r, y1, z), V(x0, y1 - r, z)),
               (V(x0 + r, y0 + r, z), V(x0, y0 + r, z), V(x0 + r, y0, z))]
    edges = []
    for (a, b), (c, s, e) in zip(pts, corners):
        edges.append(Part.LineSegment(a, b).toShape())
        mid = c + (V((s - c).x + (e - c).x, (s - c).y + (e - c).y, 0)).normalize() * r
        edges.append(Part.Arc(s, mid, e).toShape())
    return Part.Wire(edges)


def inset_rrect(x0, y0, x1, y1, inset, z):
    return rrect(x0 + inset, y0 + inset, x1 - inset, y1 - inset, R_OUT - inset, z)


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
    return fuse_all(feet + [body, ring.cut(inner)])
```

Notes:

- The lip's cutting loft starts 0.01 below the rim and ends 0.1 above the top, so its faces never coincide with the
  ring's.
- With this envelope the bin is solid from the feet to the rim; pockets are cut down into it. A thin-walled bin
  (kennetek style) instead hollows the body to `d_wall` 0.95 and needs the 45° support under the lip.
- The feet are separate per cell and joined only by the body above 4.75: a pocket that crosses the gap between two
  feet must keep its floor above 4.75 (gridfinity-x2d's sock pockets start at 6.0), and a pocket inside one foot can go
  down to 1.2 (its hotend pockets).
