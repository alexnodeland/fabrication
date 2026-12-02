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
LIP_FIT = 0.25                                       # standard; 0.10 stacked snugly in print, 0.05 provisional
LIP_V = 2.15 - LIP_FIT                               # the lip's straight band, inset: 1.9 at the standard fit
LIP_TOP = RIM_Z + LIP_H                              # 25.4
STACK_Z = RIM_Z + LIP_H - FOOT_TOP + LIP_LAND        # 21.15: where a stacked bin's feet sit, on the land's edge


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
    lip_profile = [(LIP_IN + 0.01, RIM_Z - 0.01), (LIP_V, RIM_Z + (LIP_IN - LIP_V)), (LIP_V, LIP_TOP - LIP_V),
                   (LIP_LAND, LIP_TOP - LIP_LAND), (LIP_LAND, LIP_TOP + 0.1)]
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
- **`LIP_FIT` moves only the lip's straight band** (`LIP_V`); the 45° faces above and below it stay at 45°, and the
  feet never change. At the standard 0.25 the profile is the table's: 1.9 from rim + 0.7 to rim + 2.5.
- Run on FreeCAD 1.1.4 (2026-12-02) for a 2 × 2 bin at `LIP_FIT` 0.25 and 0.05: one valid solid each, the lip
  probes exact (`references/profiles.md`).
- **`STACK_Z`** is where a stacked bin's feet sit: the land's inner top edge (inset 0.5, at the lip's top) meets the
  foot's upper 45° face 4.25 above its bottom, so rim + 0.15. A knife-edge lip would put them at rim − 0.35. Check
  every stack height (the next bin, a tray's lid) against `STACK_Z`.

## Keys: closing compartments under a stacked bin

The channel between two cells' feet runs along every internal grid line: 6.4 wide at the bottom (`2 × 2.95 + 0.5`)
and 4.75 deep. A divider stopped at the rim leaves that channel open over it. A key is the channel's own profile, less
`KEY_CLEAR` each side, standing on the divider from the rim up into the stacked bin's channel. From the gridfinity
resistor bins (FreeCAD 1.1.4):

```python
KEY_CLEAR, KEY_TOP = 0.3, 4.1      # clear of the stacked feet; the key's top over the stacked bin's bottom (1.2 wide)
FLOOR_Z = FOOT_TOP + 1.0           # the pockets' floor, above the gap between feet
DIVIDERS = [...]                   # each divider's footprint (x0, y0, x1, y1), standing up to the rim

def key_prism(axis, at):
    """The channel along one grid line at `at`, less KEY_CLEAR a side, from the floor up to KEY_TOP over STACK_Z."""
    half = [(PITCH - CELL) / 2 + ins - KEY_CLEAR for ins, _ in FOOT]          # 2.9, 2.1, 2.1, ...
    top = (PITCH - CELL) / 2 + (FOOT[2][0] - (KEY_TOP - FOOT[2][1])) - KEY_CLEAR
    prof = [(half[0], FLOOR_Z), (half[0], STACK_Z), (half[1], STACK_Z + FOOT[1][1]),
            (half[2], STACK_Z + FOOT[2][1]), (top, STACK_Z + KEY_TOP)]
    pts = prof + [(-d, z) for d, z in reversed(prof)]
    if axis == "x":
        wire = Part.makePolygon([V(-1.0, at + d, z) for d, z in pts] + [V(-1.0, at + pts[0][0], pts[0][1])])
        return Part.Face(wire).extrude(V(BIN_X + 2.0, 0, 0))
    wire = Part.makePolygon([V(at + d, -1.0, z) for d, z in pts] + [V(at + pts[0][0], -1.0, pts[0][1])])
    return Part.Face(wire).extrude(V(0, BIN_Y + 2.0, 0))

lines = [("y", i * PITCH - (PITCH - CELL) / 2) for i in range(1, NX)] + \
        [("x", j * PITCH - (PITCH - CELL) / 2) for j in range(1, NY)]
top = STACK_Z + KEY_TOP + 0.01
dividers = fuse_all([box(x0, y0, RIM_Z - 0.1, x1, y1, top) for x0, y0, x1, y1 in DIVIDERS])
opening = box(LIP_IN, LIP_IN, FLOOR_Z, BIN_X - LIP_IN, BIN_Y - LIP_IN, top)       # inside the lip, at the rim
keys = [key_prism(a, at).common(dividers).common(opening) for a, at in lines]
```

- Each key is the channel's prism cut to the divider's footprint, so it rises only where a channel crosses a
  divider, and stays inside the lip's opening. Its top is 0.15 under the lip's.
- Run on FreeCAD 1.1.4 (2026-12-02), on a 2 × 2 bin with a divider each way: an envelope stacked at `STACK_Z`
  overlaps neither the bin (0 mm³) nor its keys, and clears the keys by 0.21 mm, which is `KEY_CLEAR` square to the
  feet's 45° faces. The resistor bins it comes from were built and checked, not yet printed.
- **The check stacks a real envelope** at `STACK_Z` and looks at the space between the two bins over each divider:
  cut at both faces of the divider and in its middle, overlap the three sections, and ask whether a rod of the
  smallest part's size passes through (`freecad-build`'s `references/checks.md`, "Does a disc fit through?"). With
  keys none does; with `KEYS=0` a 2 mm rod passes over every divider, and the check must fail.
