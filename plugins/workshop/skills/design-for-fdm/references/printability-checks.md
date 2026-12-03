# Printability checks in the build

Both ran under freecadcmd 1.1.4 on 2026-12-01.

## Overhangs steeper than 45°

Run it on the **posed** shape (after `print_pose`). It samples each face's normal on an 8 × 8 grid, so the angle it
reports is the worst sample, not the exact worst.

```python
def overhangs(posed, max_deg=45.0, n=8):
    """Faces off the bed that face down more steeply than max_deg from vertical: each needs a gusset, a chamfer,
    a bridge or support. Returns [(face index, worst sampled angle from vertical, area mm2)]."""
    lim = -math.sin(math.radians(max_deg)) - 1e-3
    out = []
    for k, f in enumerate(posed.Faces):
        bb = f.BoundBox
        if bb.ZLength < 1e-6 and bb.ZMax < 1e-6:
            continue  # on the bed
        u0, u1, v0, v1 = f.ParameterRange
        worst = 1.0
        for i in range(n):
            for j in range(n):
                u, v = u0 + (u1 - u0) * (i + 0.5) / n, v0 + (v1 - v0) * (j + 0.5) / n
                if f.isInside(f.valueAt(u, v), 1e-4, True):
                    worst = min(worst, f.normalAt(u, v).z)
        if worst < lim:
            out.append((k, round(math.degrees(math.asin(-worst)), 1), round(f.Area, 1)))
    return out

bad = overhangs(print_pose(cover, flip=True))
check("cover: no overhang past 45 degrees off the bed", not bad, f"{bad}")
```

What it found on test shapes:

| Shape | Result |
|-------|--------|
| A block with a 1 mm 45° chamfer round its foot | nothing (45° passes) |
| A slab on a column (a T) | the slab's underside, 90° |
| A Ø6 horizontal hole | the hole's top, 67.5° sampled |
| The same hole as a teardrop | nothing |

A flat ceiling over a gap is a bridge, and it shows here as 90°. Decide each one: a short bridge with both ends
anchored is fine; anything else gets a gusset, a chamfer or a split. Allow the ones you accept by face index or
height, with a comment saying why.

`normalAt` respects a face's orientation: on a hole's inner face the normal points into the hole, so the top of the
hole reads as facing down, which is right.

## A teardrop hole along X

A round hole with its crown replaced by two 45° flanks meeting in a point. The point stands r·√2 above the axis.

```python
def teardrop_x(x0, length, y, z, r):
    """Cutting tool: a horizontal hole along X whose top prints without support."""
    s = r / math.sqrt(2)
    tip = V(x0, y, z + r * math.sqrt(2))
    a, b = V(x0, y - s, z + s), V(x0, y + s, z + s)
    tri = Part.Face(Part.makePolygon([a, tip, b, a])).extrude(V(length, 0, 0))
    return Part.makeCylinder(r, length, V(x0, y, z), V(1, 0, 0)).fuse(tri).removeSplitter()
```

A pin pressed into a teardrop still bears on the round lower part. For a precise pin fit, a round hole sized up for
the droop (pcie-box: 5.1 for a 5 mm dowel) is the tested alternative.

## Every check in one place

| Check | How | Where |
|-------|-----|-------|
| Fits the bed | posed bounding box ≤ 256 × 256 × 256 | `freecad-build` |
| Flat face on the bed | exactly one face at z = 0, area near the footprint | `freecad-build` |
| No overhang past 45° | `overhangs()` above | here |
| Walls at least N lines | distance from cavity tool to skin ≥ N × 0.42 | `freecad-build` |
| One watertight body per STL | `mesh_of` + `isSolid`, `hasNonManifolds`, `countComponents` | `freecad-build` |
| Time and grams | the slicer's `result.json` | `bambu-cli-slicing` |
