# Rebuild and prove: the code

All of this ran under freecadcmd 1.1.4 against the pcie-box source 3MF on 2026-12-01.

## The source as a solid, read straight from the 3MF

Copy `probe_3mf.py` beside `build.py` and import it; freecadcmd's Python has the standard library it needs. The build
then proves the copy on every run, from the original file. That file stays in its scratch folder, outside the project:
the build takes its path from the environment (`REF_3MF=/path/to/scratch/model.3mf freecadcmd build.py`).

```python
import sys
sys.path.insert(0, HERE)
import probe_3mf

REF_3MF = os.environ["REF_3MF"]                    # the download's copy, in its scratch folder


def source_solid(path3mf, object_id=None):
    """The source model's mesh as a solid, shifted so its bounding-box minimum is 0,0,0 (the probe's frame)."""
    pkg = probe_3mf.Package(path3mf)
    build = pkg.root("3D/3dmodel.model").find(probe_3mf.CORE + "build")
    oid = object_id or build.find(probe_3mf.CORE + "item").get("objectid")
    tris = [t for _, ts in pkg.parts("3D/3dmodel.model", oid) for t in ts]
    lo = [min(p[i] for t in tris for p in t) for i in range(3)]
    m = Mesh.Mesh([[V(*(p[i] - lo[i] for i in range(3))) for p in t] for t in tris])
    sh = Part.Shape()
    sh.makeShapeFromMesh(m.Topology, 0.01)        # 0.01 mm sewing tolerance
    s = Part.Solid(Part.Shell(sh.Faces))
    if s.Volume < 0:                               # a mesh can come out inside-out
        s.reverse()
    return s.removeSplitter(), m
```

On the pcie-box tray: a valid solid of 193,466.2 mm³, 141.0 × 163.0 × 25.498 mm, `m.isSolid()` true.
`removeSplitter()` turns hundreds of triangles into the model's real faces (89 here), which keeps the booleans fast.

From an STL instead: `m = Mesh.Mesh(path)`, then the same `makeShapeFromMesh` lines.

## The proof

```python
ref, ref_mesh = source_solid(REF_3MF)
check("source mesh is a closed solid", ref_mesh.isSolid() and ref.isValid(), f"{ref.Volume:.0f} mm3")
rebuilt = source_version()                        # the rebuild with the source's own numbers, not your changes
extra, missing = rebuilt.cut(ref), ref.cut(rebuilt)
extra = extra.Volume if not extra.isNull() else 0.0
missing = missing.Volume if not missing.isNull() else 0.0
bb, rbb = rebuilt.BoundBox, ref.BoundBox
check("rebuilt = source (symmetric difference < 0.1 % of its volume)",
      extra + missing < 0.001 * ref.Volume,
      f"{rebuilt.Volume:.0f} vs {ref.Volume:.0f} mm3; extra {extra:.2f}, missing {missing:.2f}; "
      f"bbox {bb.XLength:.3f} x {bb.YLength:.3f} x {bb.ZLength:.3f} vs "
      f"{rbb.XLength:.3f} x {rbb.YLength:.3f} x {rbb.ZLength:.3f}")
```

Reading a failure: `extra` large means the rebuild has material the source doesn't (a wall too thick, a slot too
narrow); `missing` large, the reverse. Export both as STLs and look at where they are: they name the wrong feature.
A few mm³ spread thinly is the source's own slivers.

## A region stayed identical

```python
zone = box(0, Y0, Z0, X1, Y1, Z1)                  # around the part that must not change
a, b = changed.common(zone), original.common(zone)
dv = a.cut(b).Volume + b.cut(a).Volume
check("the grip zone is the source's, solid for solid", dv < 0.5, f"{dv:.3f} mm3 over {b.Volume:.0f} mm3")
```

## Sections of a curved mesh

```python
for z in (-4.0, -2.0, 0.0, 2.0, 4.0):
    polys = mesh.crossSections([(V(0, 0, z), V(0, 0, 1))], 1e-4)[0]
    for poly in polys:
        r = [math.hypot(p.x, p.y) for p in poly]
        print(f"z {z:+.2f}: r {min(r):.3f}..{max(r):.3f} ({len(poly)} points)")
```

For a turned part centred on the Z axis, min and max radius per height give its profile; a slot or recess shows as
a second, smaller polyline. Sample densely near edges and fillets: xiangqi probed a piece at 20 heights, bunched at
the top and bottom.
