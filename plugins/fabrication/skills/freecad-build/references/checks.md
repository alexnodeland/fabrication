# Check recipes

Lifted from the pcie-box and gridfinity-x2d builds, which ran on FreeCAD 1.1.4. `V = App.Vector`; `check`,
`interference`, `box` and `print_pose` are the template's.

## Interference and clearance

```python
def interference(a, b):
    c = a.common(b)
    return c.Volume if not c.isNull() else 0.0

check("six cards seat with zero interference", worst < 1e-3, f"{worst:.4f} mm3")
d = Part.makeCompound(cards).distToShape(cover)[0]
check("cards clear the cover by >= 1.5 everywhere", d >= 1.5, f"{d:.2f} mm")
```

Use 1e-3 mm³ as zero. `distToShape` is 0 for touching and for overlapping: test overlap with `common` first. Exclude
the face an item rests on (cut the part above the floor first), or the clearance reads 0.

## A fit gap per side, measured on a section

The pcie-box lid: the gap between the base's lip and the cover's rim is `FIT` on all four sides.

```python
def section_wires(shape, z):
    return sorted(shape.slice(V(0, 0, 1), z), key=lambda w: -w.BoundBox.XLength * w.BoundBox.YLength)

zm = STEP_Z + LIP_H / 2
lip_out = section_wires(base, zm)[0].BoundBox      # the lip's outer outline
cov_in = section_wires(cover, zm)[1].BoundBox      # the cover's inner outline
gx = (cov_in.XLength - lip_out.XLength) / 2
gy = (cov_in.YLength - lip_out.YLength) / 2
check(f"lip-to-cover gap = FIT ({FIT}) on every side", abs(gx - FIT) < 1e-3 and abs(gy - FIT) < 1e-3)
```

The same section trick checks flush outsides (the base just under the step against the cover just over it) and
profile insets at chosen heights (the gridfinity lip, `gridfinity/references/profiles.md`).

## Lifts straight out

```python
def lift_clear(solid, body, to_z, step=1.0):
    worst, z = 0.0, 0.0
    while z <= to_z:
        worst = max(worst, interference(solid.translated(V(0, 0, z)), body))
        z += step
    return worst
```

## Swings clear about a hinge

```python
axis = V(x, y_hinge, z_hinge)                      # a point on the hinge axis
def swung(shape, deg):
    t = shape.copy()
    t.rotate(axis, V(1, 0, 0), deg)
    return t

worst = max(interference(swung(clasp, sign * d), other) for d in range(0, 181, 2) for other in (base, pin))
```

Find the opening direction first (rotate a few degrees and see which way the part moves). Cut the neighbours down to
the region near the hinge (`base.common(box(...))`) to keep a 90-step sweep to seconds. A stop is a check too:
half a degree past shut must interfere (`mechanisms`).

## Minimum wall

Measure from the cavity's cutting tool to the outer skin, not between the finished part's own faces: a wall of zero
thickness has no faces to measure.

```python
skin = Part.Compound([f for f in outer_body.Faces if abs(f.normalAt(0, 0).z) < 1e-6])   # the side skin
wall = skin.distToShape(cavity_tool)[0]
check("side walls >= 1.2", wall >= 1.2, f"{wall:.2f} mm")
```

gridfinity-x2d does the same against the skin below the rim (`min_wall`), for every pocket tool.

## Does a disc fit through? Raster and erode

The gridfinity resistor bins check that no opening over a divider, between a bin and the one stacked on it, passes a
2 mm rod. `makeOffset2D` gave nonsense for that; a raster did not. Take the opening as a flat face standing across the
divider, scan it into a grid, erode the grid by the disc, and see whether anything is left. FreeCAD bundles numpy.

```python
import numpy as np

def disc_fits(face, d, step=0.1):
    """Whether a disc of diameter d fits inside a flat face lying in a plane x = const."""
    bb = face.BoundBox
    ys = np.arange(bb.YMin + step / 2, bb.YMax, step)
    zs = np.arange(bb.ZMin + step / 2, bb.ZMax, step)
    grid = np.zeros((len(zs), len(ys)), bool)
    for i, z in enumerate(zs):                     # one row of the grid per scan line
        line = Part.makeLine(V(bb.XMin, bb.YMin - 1, z), V(bb.XMin, bb.YMax + 1, z))
        for e in line.common(face).Edges:
            lo, hi = sorted(v.Point.y for v in e.Vertexes)
            grid[i] |= (ys >= lo) & (ys <= hi)
    r = int(round(d / 2 / step))
    pad = np.pad(grid, r)                          # outside the face is never free
    eroded = np.ones_like(grid)
    for di in range(-r, r + 1):
        for dj in range(-r, r + 1):
            if di * di + dj * dj <= r * r:
                eroded &= pad[r + di:r + di + grid.shape[0], r + dj:r + dj + grid.shape[1]]
    return bool(eroded.any())
```

Tested on FreeCAD 1.1.4: in a 10 × 4 mm rectangle a 3 mm disc fits and a 4.2 mm one doesn't; in an L of a 1 mm strip
and a 2 mm leg, 1.5 fits and 2.2 doesn't. It is exact to about a cell (`step`), erring on "doesn't fit".

## A check that can fail

Prove each important check bites: put the feature behind an environment flag, build without it, and watch the check
fail. From the gridfinity resistor bins:

```python
KEYS = os.environ.get("KEYS", "1") == "1"         # KEYS=0 builds without them: the stacking check must then fail
...
check("a bin stacked on it closes every slot: no opening passes a 2 mm rod"
      + ("" if KEYS else " (built without keys: this must fail)"), widest < ROD, f"widest rod {widest:.1f} mm")
```

`KEYS=0 freecadcmd resistors.py` then fails that check (a 2 mm rod passes over every divider) and exits 1. Write the
flag and what it showed into the README, so the next person can repeat it.

## Printable

```python
posed = print_pose(cover, flip=True)               # roof down
bb = posed.BoundBox
check("cover fits a 256 mm bed", max(bb.XLength, bb.YLength) <= 256 and bb.ZLength <= 256)
roof = [f for f in posed.Faces if f.BoundBox.ZLength < 1e-6 and f.BoundBox.ZMax < 1e-6]
check("cover prints roof-down: one flat face on the bed", len(roof) == 1 and roof[0].Area > 0.9 * OUT_X * OUT_Y)
```

## Pieces on one plate

```python
placed = {...}                                     # name -> shape moved into bed coordinates
allb = Part.makeCompound(list(placed.values())).BoundBox
names = list(placed)
gap = min(placed[a].distToShape(placed[b])[0] for i, a in enumerate(names) for b in names[i + 1:])
check("every test piece on one plate, at least 5 mm apart",
      allb.XMin >= 0 and allb.YMin >= 0 and allb.XMax <= 256 and allb.YMax <= 256 and gap >= 5.0)
```

## The report

```python
REPORT["dims"] = {"outside_mm": [...], "params": {k: v for k, v in globals().items()
                                                   if k.isupper() and isinstance(v, (int, float))}}
json.dump(REPORT, open(os.path.join(OUT, "report.json"), "w"), indent=2)
```

Renders and slicers read the parameters from the report, not from their own copies: the xiangqi board renders once
used a stale board thickness (7.4 mm, long since 8.0) until they read `out/board/report.json`.
