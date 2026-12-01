# A lid on a step: the code

From the pcie-box build (FreeCAD 1.1.4). The box outline is a rounded rectangle `OUT_X × OUT_Y` with corner radius
`R_OUT`; every other outline is that one inset by d.

## Parameters

```python
LIP_T = 1.6       # the base's lip, which the cover slides over (4 lines)
COVER_T = 1.2     # cover walls (3 lines)
COVER_TOP = 1.2   # cover roof (6 layers at 0.2)
FLOOR = 1.0       # base floor (5 layers at 0.2)
FIT = 0.20        # gap per side between lip and cover: a friction fit in PLA; the rim coupons decide
STEP_Z = 20.0     # the cover's rim sits on a step at this height, flush with the base's outside
LIP_H = 12.0      # how far the lip reaches up inside the cover
LEAD = 0.5        # lead-in chamfer on the lip top and the cover rim
EDGE_CH = 0.5     # chamfer on the base's bottom edge (elephant's foot) and the cover's roof edge
R_OUT = 5.0       # outside corner radius

WALL = LIP_T + FIT + COVER_T      # base wall below the step
LIP_OFF = COVER_T + FIT           # the lip's outside, inset from the box's outside
LIP_TOP = STEP_Z + LIP_H
```

## Outlines, slabs and chamfer bands

```python
def rrect(d, z):
    """The box outline inset by d, at height z: a rounded rectangle whose radius shrinks with the inset."""
    x0, y0, x1, y1 = d, d, OUT_X - d, OUT_Y - d
    r = R_OUT - d
    assert r > 0.05, "inset deeper than the corner radius"
    def arc(cx, cy, a0, a1):
        return Part.ArcOfCircle(Part.Circle(V(cx, cy, z), V(0, 0, 1), r), a0, a1).toShape()
    def line(ax, ay, bx, by):
        return Part.LineSegment(V(ax, ay, z), V(bx, by, z)).toShape()
    h = math.pi / 2
    return Part.Wire([
        line(x0 + r, y0, x1 - r, y0), arc(x1 - r, y0 + r, -h, 0),
        line(x1, y0 + r, x1, y1 - r), arc(x1 - r, y1 - r, 0, h),
        line(x1 - r, y1, x0 + r, y1), arc(x0 + r, y1 - r, h, 2 * h),
        line(x0, y1 - r, x0, y0 + r), arc(x0 + r, y0 + r, 2 * h, 3 * h),
    ])

def prism(d, z0, z1):
    return Part.Face(rrect(d, z0)).extrude(V(0, 0, z1 - z0))

def band(d0, z0, d1, z1):
    """A ruled loft from inset d0 at z0 to inset d1 at z1: a chamfer band."""
    return Part.makeLoft([rrect(d0, z0), rrect(d1, z1)], True, True)
```

Every outline has the same topology (four lines, four arcs), which is what lets `makeLoft` join any two of them.

## The base's shell and the cover

```python
def build_shell():
    body = fuse_all([band(EDGE_CH, 0, 0, EDGE_CH), prism(0, EDGE_CH, STEP_Z)])
    lip = fuse_all([prism(LIP_OFF, STEP_Z - 0.5, LIP_TOP - LEAD),
                    band(LIP_OFF, LIP_TOP - LEAD, LIP_OFF + LEAD, LIP_TOP)])
    return body.fuse(lip).cut(prism(WALL, FLOOR, LIP_TOP + 1))

def build_cover():
    """In its assembled position, rim down on the step."""
    outer = fuse_all([prism(0, STEP_Z, TOP_Z - EDGE_CH), band(0, TOP_Z - EDGE_CH, EDGE_CH, TOP_Z)])
    cavity = fuse_all([prism(COVER_T - LEAD, STEP_Z - 1, STEP_Z),
                       band(COVER_T - LEAD, STEP_Z, COVER_T, STEP_Z + LEAD),
                       prism(COVER_T, STEP_Z + LEAD, ROOF_IN)])
    return outer.cut(cavity).removeSplitter()
```

`TOP_Z` and `ROOF_IN` come from the contents: the roof's underside is the tallest content plus `HEADROOM`.
The lip starts 0.5 mm below the step so it fuses into the wall instead of touching it.

## The checks

```python
bb_b = section_wires(base, STEP_Z - 1)[0].BoundBox
bb_c = section_wires(cover, STEP_Z + 1)[0].BoundBox
check("outsides flush", abs(bb_b.XLength - bb_c.XLength) < 1e-6 and abs(bb_b.YLength - bb_c.YLength) < 1e-6)
check("cover sits on the step without touching the base", interference(base, cover) < 1e-3)

zm = STEP_Z + LIP_H / 2
lip_out = section_wires(base, zm)[0].BoundBox
cov_in = section_wires(cover, zm)[1].BoundBox
gx, gy = (cov_in.XLength - lip_out.XLength) / 2, (cov_in.YLength - lip_out.YLength) / 2
check(f"lip-to-cover gap = FIT ({FIT}) on every side", abs(gx - FIT) < 1e-3 and abs(gy - FIT) < 1e-3)
```

`section_wires` is in `freecad-build`'s `references/checks.md`.

## The margins report

After the content checks, print and store the distance from the contents to each wall:

```python
margins = {
    "bracket end (screw tab to cover wall)": ...,
    "far end (board to lip)": ...,
    "sides (to lip)": ...,
    "roof (set by HEADROOM)": round(ROOF_IN - card_top, 2),
}
```

pcie-box's came out at 4.8 mm at the bracket end, about 10 mm at the far end for a 165 mm card, 2.35 mm at the sides
and 4.0 under the roof. A margin that's too big is filament; one that's too small is a box that doesn't close.
