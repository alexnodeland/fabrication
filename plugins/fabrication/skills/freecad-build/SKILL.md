---
name: freecad-build
description: "Model a 3D-printable part as one parametric FreeCAD script (build.py) run headless by freecadcmd: named parameters, solids from primitives, booleans and lofts, checks written to out/report.json, STL and STEP out, a non-zero exit on any failure. Use when asked to model, design or CAD a part, write or fix a build.py, export STL or STEP, add a geometry check, or when a FreeCAD build silently passes."
---

# FreeCAD build: one script, headless, checked

Every part is rebuilt from code by one `build.py`, run by `freecadcmd`. Nothing is drawn by hand, so changing a fit is
one number and a rerun. The build checks itself and fails loudly.

Start from `templates/build.py`: a holder with a pocket, a finger notch, a chamfered foot, a fit coupon and 12 checks.
It runs in about 2 s on FreeCAD 1.1.4. Copy it into the project folder (laid out by the `maker-project` skill) and
replace the example.

## Run it

```sh
PYTHONUNBUFFERED=1 /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build.py; echo "exit $?"
```

- Exit 0: every check passed. 1: a check failed. 2: an exception (the traceback is on stderr).
- **Read `out/report.json` for the result**, not the log: freecadcmd's stdout doesn't reliably reach a file or a pipe.
  The build deletes the report when it starts, so a run that dies early leaves no old report to be read as its own.
- `PYTHONUNBUFFERED=1` keeps the PASS/FAIL lines in order with the STEP writer's noise, and gets output out before a
  segfault. It doesn't save lines from a `sys.exit`: flush stdout first.
- Pass options as environment variables (`ONLY=coupons freecadcmd build.py`), not arguments.
- The run writes `__pycache__/` beside the script (freecadcmd imports it) and `out/`. Gitignore both.

## What goes in build.py, top to bottom

1. A docstring: what it builds and the run command.
2. **Parameters.** Every dimension is a named UPPERCASE constant, grouped: the contents (each with where its number came
   from: datasheet, calipers, photo-scaled, estimate), fit, print, bed. Derived values follow, computed, never typed.
3. Helpers: `box`, `fuse_all`, rounded outlines (`rrect`), extrudes and chamfer bands (ruled lofts), `print_pose`,
   `mesh_of`.
4. One function per part, built in its **assembled** position. Dummies of the contents (the item, cards, pins) are
   solids in the same frame, for the checks and the renders.
5. Coupons: small cuts of the real parts (`part.common(box(...))`) or rebuilt slices with the same parameters.
6. `check(name, ok, detail)`: appends to `REPORT` and prints PASS or FAIL.
7. `main()`: delete the last `out/report.json`, build, check, pose for printing, export, write the report (checks,
   dims, every UPPERCASE number), return 1 on any failure.
8. The ending: `try: rc = main()` / `except: traceback.print_exc(); rc = 2`, flush both streams, `os._exit(rc)`.

## Modeling

- **Solids from primitives:** `Part.makeBox`, `makeCylinder`, `makeCone`, `Part.Face(wire).extrude(...)`, and ruled
  lofts (`Part.makeLoft([w0, w1], True, True)`) for chamfers, tapers and draft. Combine with `fuse`, `cut`, `common`.
- **`removeSplitter()` after every fuse** and cut. Without it, seam faces pile up (two boxes side by side fuse to 10
  faces, 6 after it) and later booleans slow down.
- **Cutting tools overshoot** the faces they cut by about 1 mm. An exactly coplanar cut is fine, but derived numbers
  can miss by 1e-9 and leave a paper-thin skin.
- **Symmetric features:** build one, then `shape.mirror(center, normal)` or rotate a copy. `shape.rotate` and
  `translate` change the shape in place: `copy()` first, or use `translated()`.
- **Rounded outlines:** an inset outline's corner radius is `R - inset`. Assert it stays above 0.05.
- Keep `makeFillet` to simple solids, inside a `try`, and never in the path of a later boolean.

## Checks every build runs

Each is a few lines; `references/checks.md` has the code.

| Check | How |
|-------|-----|
| Valid, one solid | `s.isValid() and len(s.Solids) == 1` |
| Interference | `a.common(b).Volume < 1e-3` mm³ (guard `isNull()`) |
| Clearance | `a.distToShape(b)[0] >= gap` (0 means touching or overlapping) |
| Fit gap per side | sections with `shape.slice(V(0,0,1), z)`, compare wire bounding boxes |
| Lifts out, swings clear | translate or rotate in steps, interference at each step |
| Minimum wall | distance from the cavity tool to the outer skin faces |
| Fits the bed | posed bounding box ≤ 256 × 256 mm (Bambu Lab X2D) |
| Flat on the bed | exactly one face at z = 0, and its area |
| STL watertight, one body | `m.isSolid() and not m.hasNonManifolds() and m.countComponents() == n` |

When you fix a bug, add the check that would have caught it.

**Prove a check can fail.** A check that has never failed may test nothing. Put the feature behind an environment
flag, build without it, and watch the check fail: the gridfinity resistor bins' `KEYS=0` builds them without the keys
that close a stacked bin's foot channels, and their stacking check then fails. Say so in the check's name.

## Shared code for a family of parts

Parts built from one envelope (a family of bins) share a module, `lib/<name>.py`: the envelope, the numbers every part
follows, the checks they all run, a report and the crash guard. `lib/` sits beside the project folders, not in them,
so each build puts it on `sys.path` from `HERE` (which falls back to the working directory when freecadcmd runs code
without a `__file__`):

```python
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import gridfinity as gf
```

The module's report deletes its stale JSON when it's made, and its `run(main)` turns an exception into exit 1
(`references/traps.md`).

## Export

- **STEP:** `posed.exportStep(path)`, in print pose, then `pin_step(path)`. A STEP header carries the export time, so
  every rebuild changes the file and git shows a diff for an unchanged part. The template's `pin_step` rewrites that
  timestamp to a fixed one; two rebuilds of the template are then byte-identical, STEP and STL (FreeCAD 1.1.4).
- **STL: `mesh_of(shape, path)`**, which is `MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02,
  AngularDeflection=0.15, Relative=False)`, then `m.write(path)`. It returns the mesh it wrote, so the watertight check
  tests the file itself, and the chord error is one you chose. `shape.exportStl` returns nothing to check.
- **`print_pose(shape, flip, on_side)`:** rotate a copy to its print orientation (a cover roof-down, a clasp on its
  side), then move its bounding-box minimum to the origin. Export only posed shapes; keep the assembled ones for checks.
- Write the render meshes (assembled parts, dummies, section cuts) into `out/ref/`.
- **Several pieces on one plate:** place them in bed coordinates, check they stay inside the bed and at least 5 mm apart,
  and write one STL per piece (pcie-box's `out/test-plate/`), so the slicer keeps the layout.

## Traps

Each was hit in a real project. Evidence and more in `references/traps.md`.

- **freecadcmd exits 0 on a Python exception.** It prints one line with no traceback, runs the file a second time, and
  exits 0, so `make` carries on as if every check passed. End with the try/except and `os._exit(rc)` after flushing.
  Check the exit code every run.
- **`sys.exit(1)` exits 1 but loses stdout.** The lines printed before it never reach a file or a pipe, even with
  `PYTHONUNBUFFERED=1`. Flush stdout before any exit.
- **`if __name__ == "__main__":` never runs** under `freecadcmd build.py`: the module is named after the file.
- **The working directory is the caller's.** Build paths from `os.path.dirname(os.path.abspath(__file__))`.
- **A segfault prints nothing** when stdout is piped. Use `PYTHONUNBUFFERED=1`; add `faulthandler.enable()` when
  hunting one.
- **Booleans can hang** on tangent solids (lynx: fusing tangent pipes). Overlap or separate them; for render-only
  parts, use `Part.makeCompound` instead of a fuse.
- **`makeOffset2D` can't be trusted:** it segfaults on glyph outlines (xiangqi) and gave nonsense for whether a disc
  fits in a face (gridfinity). Rasterise the face and erode it with numpy, which FreeCAD bundles
  (`references/checks.md`).
- **`Base.Vector` is lowercase,** `.x`, `.y`, `.z`; a `Vertex` is uppercase, `.X`, `.Y`, `.Z` (its `.Point` is a
  Vector). `V(1, 2, 3).X` raises AttributeError.
- **A STEP of hundreds of inlay solids** was about 300 MB and took over 30 minutes (xiangqi). Export per part.

## The `freecad` MCP server

`freecad` (freecad-mcp 0.1.27) drives a running FreeCAD GUI: `execute_code`, `create_object`, `get_objects`,
`get_view`. It needs FreeCAD open with its add-on's RPC server running, and it often fails to connect (the
`fabrication-doctor` skill checks it). Use it for quick
looks and interactive probing: load `out/*.step` with `Part.show(Part.read(path))`, then `get_view` for a screenshot.
Anything that must be reproducible goes in `build.py`. Never `exec` a build.py inside the GUI: its `os._exit` closes
FreeCAD.

## Where it fits

1. Numbers in: `measure-from-photos`, or `remix-a-model` from someone's 3MF or STL.
2. Shape it: `design-for-fdm`, `fits-and-tolerances`, `mechanisms`, `boxes-and-enclosures`, `gridfinity`.
3. Look at it: `render-and-review`.
4. Coupons first, then the parts: slice with the `bambu-cli-slicing` skill (and the `keep-project-settings` skill for
   an exported 3MF), print with the `print-a-plate` skill.
5. Tune the named parameters from what the coupons say, and rerun.
