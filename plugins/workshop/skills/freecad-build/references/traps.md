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
carries on: `make` goes on to the next target as if every check passed (the gridfinity builds, 2026-12-02). The fix is
the template's ending:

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

**`sys.exit(n)` returns `n`, and loses stdout.** Retested 2026-12-02, with stdout going to a file:

| Ending | Exit | The lines printed before it |
|--------|------|-----------------------------|
| none: the exception escapes | 0 | printed twice (the file ran twice) |
| `print("FAIL ...")`, then `sys.exit(1)` | 1 | lost, with or without `PYTHONUNBUFFERED=1` |
| the same with `sys.stdout.flush()` before `sys.exit(1)` | 1 | kept |
| the template's flush and `os._exit(2)` after an exception | 2 | kept |

The pcie-box and xiangqi builds had recorded the output as swallowed. Flush before any exit. A shared module whose
report ends the run with `sys.exit(1)` (the gridfinity repository's `lib/`) guards each build's `main` like this,
flush included:

```python
def run(main):
    """freecadcmd exits 0 on an uncaught exception, which would let `make` go on: here an exception exits 1."""
    try:
        main()
    except SystemExit:
        raise                                       # the report's own sys.exit(1) on a failed check
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        sys.exit(1)
```

Tested the same day: an unguarded raise exits 0, a guarded one exits 1.

**Read the report, not the log.** Because stdout can lose lines, the build's result is `out/report.json`. Delete it
when the build starts (the template's `main()` does), or a build that dies before writing it leaves the last run's
report to be read as this one's. The gridfinity `lib/` deletes its report when the report object is made.

**`__name__` is the file's stem**, not `"__main__"`, so `if __name__ == "__main__": main()` never calls `main()`.
The build does nothing and exits 0. `freecadcmd -c "exec(open('build.py').read())"` does run as `__main__`, which is
why the guard can look fine in one test and dead in another. Call `main()` at module level.

**The working directory is the caller's.** `__file__` is set, so use
`HERE = os.path.dirname(os.path.abspath(__file__))` for every path. The template falls back to `os.getcwd()` when
there is no `__file__`, as under `freecadcmd -c "exec(...)"`. A shared module in a sibling `lib/` goes on
`sys.path` from `HERE`: `sys.path.insert(0, os.path.join(HERE, "..", "lib"))`.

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
- **`makeOffset2D` segfaults** on glyph outlines (xiangqi), and gave nonsense when asked whether a 2 mm rod passes
  through the gap over a divider (gridfinity resistor bins, 2026-12-02). Check widths and gaps by rasterising and
  eroding with numpy instead (`checks.md`).
- **`Base.Vector` is lowercase, a `Vertex` uppercase:** `v.x` on a Vector, `vertex.X` (or `vertex.Point.x`) on a
  Vertex. `App.Vector(1, 2, 3).X` raises AttributeError (1.1.4).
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

## The STEP header

A STEP file's header names the time it was written:

```text
FILE_NAME('Open CASCADE Shape Model','2026-12-02T18:20:31',('FreeCAD'),(
```

So every rebuild changes every STEP, and git shows a diff for parts that didn't change. The template's `pin_step(path)`,
called after each `exportStep`, rewrites that timestamp to `2000-01-01T00:00:00` and touches nothing else. Without it,
two rebuilds of the template a few seconds apart wrote different STEPs; with it, both runs wrote byte-identical STEP
and STL files (FreeCAD 1.1.4, 2026-12-02). A project with many builds can pin a whole folder after `make` instead, as
the gridfinity repository's `scripts/pin_step.py` does.
