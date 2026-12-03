# Gridfinity numbers, by source

## Checked by a local build (gridfinity-x2d `build.py`)

These ran through the build's own probes on FreeCAD 1.1.4, and they agree with kennetek's `standard.scad`.

| Name | Value | Note |
|------|-------|------|
| `PITCH` | 42.0 | grid pitch |
| `CELL` | 41.5 | a bin's top outline per cell: 0.5 mm gap to the next bin |
| `R_OUT` | 3.75 | the bin's outside corner radius (kennetek `BASE_TOP_RADIUS` 7.5 / 2) |
| `UNIT_H` | 7.0 | one height unit |
| bin footprint | `n × 42 - 0.5` | 2 × 1 is 83.5 × 41.5 |
| rim height | `NU × 7` from the feet's bottom | 3U is 21.0; the lip sits on top |
| foot height | 4.75 | to `FOOT_TOP` |
| lip height | 4.4 | 3U bin: 25.4 overall |

**The foot** (per cell, a loft of four inset outlines, inset from the cell's 41.5 outline, going up):

| z | Inset | Segment |
|---|-------|---------|
| 0 | 2.95 | bottom |
| 0.8 | 2.15 | 0.8 chamfer, 45° |
| 2.6 | 2.15 | 1.8 vertical |
| 4.75 | 0 | 2.15 chamfer, 45° |

So the foot's bottom outline is 35.6 square, corner radius 0.8 (`3.75 - 2.95`).

**The stacking lip** (inner profile, inset from the bin's outline, going up from the rim at `RIM_Z`):

| z above the rim | Inset | Segment |
|-----------------|-------|---------|
| 0 | 2.6 | `LIP_IN`: nothing in the bin may poke outside this line |
| 0.7 | 1.9 | 0.7 chamfer, 45° |
| 2.5 | 1.9 | 1.8 vertical |
| 3.9 | 0.5 | 1.9 chamfer stopped at a 0.5 mm flat land |
| 4.4 | 0.5 | the land, up to the top |

The spec's lip ends in a knife edge at inset 0, which doesn't print. gridfinity-x2d stops the last chamfer at a
0.5 mm land (`LIP_LAND`); kennetek fillets the tip with r 0.6 instead (`STACKING_LIP_FILLET_RADIUS`). **The land
raises the bin above:** its foot's upper 45° face meets the land's inner top edge before the lower faces touch, so
its feet sit at rim + 0.15 instead of the knife edge's rim − 0.35 (`STACK_Z = RIM_Z + 4.4 − 4.75 + LIP_LAND`).

**The stacking fit** is the gap each side between a stacked foot's straight band (inset 2.15) and the lip's (1.9 in
the table): 0.25 in the standard, loose. A snug fit moves only the lip's band in, to `2.15 − LIP_FIT`. Printed: 0.10
stacked snugly (2026-12-02); 0.05 was chosen next for a snugger feel, provisional until a pair is stacked. At 0 the
printed feet would bind.

**The probe the build runs** (inset of the inner outline at four heights, tolerance 0.02 mm). On the bare envelope a
slice works:

```python
probes = {RIM_Z + 0.35: 2.25, RIM_Z + 1.5: LIP_V, LIP_TOP - LIP_V - 0.1: LIP_V, RIM_Z + 3.5: 0.9}   # LIP_V = 2.15 - LIP_FIT
for z, want in probes.items():
    inner = min(env.slice(V(0, 0, 1), z), key=lambda w: w.BoundBox.XLength)
    errs.append(abs(inner.BoundBox.XMin - want))
check("stacking lip profile 0.7/1.8/1.9 (insets at 4 heights)", max(errs) < 0.02)
```

The third probe sits just under the top of the straight band, which ends at `LIP_TOP − LIP_V`: at the standard fit
that is rim + 2.4, at `LIP_FIT` 0.05 rim + 2.2, where a fixed rim + 2.4 would read the chamfer above (0.1 off, found by
running it).

On a finished part, probe the lip zone only: a slice across the whole part also cuts dividers, keys and pockets, and
the smallest outline may be one of those. The gridfinity repository's `lib/` uses a short line instead:

```python
line = Part.makeLine(V(-1, y_mid, RIM_Z + dz), V(LIP_IN + 1.0, y_mid, RIM_Z + dz))   # across the lip, nothing more
inner = max(p.X for p in line.common(part).Vertexes)                                  # the lip's inner face
```

## From kennetek/gridfinity-rebuilt-openscad (fetched 2026-12-01; only the magnet hole has been printed since)

`src/core/standard.scad`, `src/core/gridfinity-baseplate.scad`, `src/core/base.scad`:

| Constant | Value | What |
|----------|-------|------|
| `BASE_PROFILE` | 0.8 / 1.8 / 2.15 | the foot, as above |
| `BASE_HEIGHT` | 7 | the base including the 2.25 mm bridge that ties cells together |
| `STACKING_LIP_LINE` | 0.7 / 1.8 / 1.9 | the lip, as above |
| `STACKING_LIP_SUPPORT_HEIGHT` | 1.2, at 45° | a support under the lip when the wall is thinner than the lip's 2.6 depth |
| `d_wall` | 0.95 | minimum wall |
| `d_div` | 1.2 | divider between compartments |
| `MAGNET_HOLE_RADIUS` | 6.5 / 2 | for 6 × 2 mm magnets |
| `MAGNET_HOLE_DEPTH` | 2.4 | the magnet's 2 mm plus two 0.2 mm layers |
| `SCREW_HOLE_RADIUS` | 3 / 2 | M3 |
| `HOLE_DISTANCE_FROM_BOTTOM_EDGE` | 4.8 | from the foot's 35.6 mm bottom outline: holes 13 mm from the cell's centre, 26 mm apart |
| `MAGNET_HOLE_CRUSH_RIB_INNER_RADIUS` | 5.9 / 2, 8 ribs | press fit; 30 ribs don't print at 0.4, 5 or fewer aren't round. Printed and confirmed (2026-12-02): 6 × 2 magnets press in and hold |
| `REFINED_HOLE_RADIUS` | 5.86 / 2, 1.9 deep | Gridfinity Refined's press hole |
| `CHAMFER_ADDITIONAL_RADIUS` | 0.8 at 45° | chamfered hole mouths |
| `_BASEPLATE_PROFILE` | 0.7 / 1.8 / 2.15 | the baseplate's socket: 4.65 tall, 2.85 deep |
| `BASEPLATE_HEIGHT` | 5 | minimum; the 0.35 above the profile is clearance under the bin's foot |
| `BASEPLATE_OUTER_DIAMETER` | 8 | outside corner radius 4; the socket's inner radius is 4 - 2.85 = 1.15 |
| baseplate `d_screw` | 3.35 | screw-together baseplates |
| `_tab_depth`, `_tab_support_angle` | 15.85, 36° | label tabs |

A bin's height in kennetek (`gridz_define` 0) is `gridz × 7` from the bottom, excluding the lip; with z-snap on, it
rounds up to a multiple of 7.

**The fit in a baseplate:** the bin's foot is 0.8 / 1.8 / 2.15 inside a 41.5 outline; the socket is 0.7 / 1.8 / 2.15
inside the 42 grid. Along the vertical segment that leaves 0.25 mm a side, and the foot's 0.8 bottom chamfer clears the
socket's 0.7.
