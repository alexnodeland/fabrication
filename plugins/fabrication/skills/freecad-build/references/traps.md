# freecadcmd and OCC traps, with evidence

Tested on FreeCAD 1.1.4 (`/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd`), 2026-12-01, unless a
project is named.

## The process

**An uncaught exception exits 0, and the file runs twice.** A script that raises prints one line on stderr:

```text
Exception while processing file: build.py [division by zero]
```

There is no traceback. The file then runs a second time (first as a module named `build`, then as `__main__`), raises
again, and the process exits 0. A build that writes files does it twice, and a pipeline that trusts the exit code
carries on. The fix is the template's ending:

```python
try:
    rc = main()
except Exception:
    traceback.print_exc()
    rc = 2
sys.stdout.flush()
sys.stderr.flush()
os._exit(rc)
```

Tested: a check forced to fail exits 1, an injected exception exits 2 with its traceback, and the file runs once.

**`sys.exit(n)` is not the safe form.** In the 1.1.4 test it did return `n`, but the script's buffered output was lost.
The pcie-box and xiangqi builds recorded it as swallowed. Flush, then `os._exit`.

**`__name__` is the file's stem**, not `"__main__"`, so `if __name__ == "__main__": main()` never calls `main()`.
The build does nothing and exits 0. `freecadcmd -c "exec(open('build.py').read())"` does run as `__main__`, which is
why the guard can look fine in one test and dead in another. Call `main()` at module level.

**The working directory is the caller's.** `__file__` is set, so use
`HERE = os.path.dirname(os.path.abspath(__file__))` for every path.

**Options:** environment variables reach the script cleanly (`ONLY=coupons freecadcmd build.py`). Words after the
script name do show up in `sys.argv`, but FreeCAD reads its own arguments too, so keep to environment variables.

**Output order:** the STEP writer prints progress straight to stdout while Python's own prints sit in a buffer, so
PASS lines come out mixed into the noise. `PYTHONUNBUFFERED=1` fixes the order. Filter the log with
`grep -E '^(PASS|FAIL)|checks passed'`.

**A segfault prints nothing** with stdout piped (xiangqi). `PYTHONUNBUFFERED=1` gets the earlier lines out;
`import faulthandler; faulthandler.enable()` names the line that crashed.

**`__pycache__/`** appears beside the script, because freecadcmd imports it. Never run a build inside a folder you
don't want written to (a skill's `templates/`): copy it out first.

## The geometry kernel (OCC)

- **Hang in a boolean:** fusing tangent pipe solids hung FreeCAD (lynx cable jig). Overlap solids properly or keep a
  gap; for parts that only render, use `Part.makeCompound`.
- **`makeOffset2D` segfaults** on glyph outlines (xiangqi). Check stroke width and gaps by rasterising instead.
- **`ShapeString` `Size` is the cap height**, not the em size (xiangqi).
- **Coincident faces:** OCC handles an exactly coplanar cut (a box cut flush through a box stayed valid on 1.1.4), but
  with derived numbers a face that should coincide can miss by 1e-9 and leave a paper-thin skin. Overshoot cutting
  tools by about 1 mm.
- **`removeSplitter()`** merges the coplanar faces a fuse leaves behind: two boxes side by side fuse to 10 faces, and
  to 6 after it. Without it, face counts grow with every boolean and later ones slow down.
- **`common()` of disjoint shapes is empty.** On 1.1.4 it is a non-null shape of volume 0; older versions return a
  null shape. Guard both: `c.Volume if not c.isNull() else 0.0`.
- **`rotate` and `translate` change the shape in place** (and return it); `mirror`, `translated` and `copy` return
  new shapes. Copy before posing, or a check later runs against the posed part.
- **`distToShape` returns 0** both for touching and for overlapping shapes. Use `common` to tell them apart.
- **A solid made from a mesh can come out inside-out** (negative volume). `if s.Volume < 0: s.reverse()`.
- **Huge STEP files:** the xiangqi board with every inlay as a separate solid was about 300 MB and took over
  30 minutes. Export each part on its own, or the structure without the inlays.
- **`makeFillet`** is fragile on shapes that came out of booleans. Fillet simple solids before combining, inside
  `try`.

## The STL

`mesh_of` (in the template) writes an STL through `MeshPart.meshFromShape` with an absolute chord error of 0.02 mm and
returns the mesh. Check that mesh, not the shape:

```python
m = mesh_of(posed, os.path.join(OUT, name + ".stl"))
ok = m.isSolid() and not m.hasNonManifolds() and m.countComponents() == 1
```

`countComponents()` is the number of separate bodies. A coupon plate written as one STL has one per piece.
On FreeCAD 1.1.4, `shape.exportStl()` tessellated a 5.1 mm hole slightly finer than `mesh_of` (912 vs 332 facets),
but it returns nothing to check. Chords sit inside a true circle, so a printed hole comes out up to the chord error
smaller: 0.002 mm at 0.02 deflection on that hole, far below a 0.05 mm fit step.
