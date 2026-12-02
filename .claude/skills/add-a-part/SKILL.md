---
name: add-a-part
description: Add a part to this Gridfinity repository - a new bin size or variant in bins/, a tray in trays/, or a new X2D part in x2d/ - with its build, its checks, the standards, the docs and the right files committed. Use when someone asks for a new bin, size, holder or X2D part here, or to change one that exists.
---

# Add a part

Every part here is built by a project's `build.py`, checked there, and follows [STANDARDS.md](../../../STANDARDS.md).
The fabrication plugin's `gridfinity`, `freecad-build`, `fits-and-tolerances` and `bambu-cli-slicing` skills hold
the general know-how; this is what this repository adds.

## A bin: a size or a variant of the plain bin

1. Build it from `bins/build.py`, parameters in the environment: `NX`, `NY`, `NU`, `MAGNETS`, `LIP_FIT`
   (`cd bins && NX=2 NY=1 NU=3 LIP_FIT=0.10 freecadcmd build.py`). Read `out/report.json`: freecadcmd may not print
   when its output goes to a file. Every check must pass.
2. A new feature of the bin goes into `bins/build.py` with a check that proves it, and a dated line in
   STANDARDS.md if it changes what every bin does.
3. Slice it for a time and grams: `cd bins && BIN=<name> COUNT=<n> ./slice.sh`.
4. Add it to `make check` if it's a size we use, and a row to STANDARDS.md's sizes.

## An X2D part

1. Model it in `x2d/` like the hotend and sock holders: the standard envelope unchanged, pockets shaped to the
   contents, stand-in models of the contents in `out/ref/` to check the fit, a coupon of each critical pocket.
2. Mark every dimension as measured, scaled from a photo, or estimated, in the README, with where it came from.
3. Its checks: one valid solid of the right size, the lip profile, walls, the contents seating with no
   interference, a watertight STL. The build exits non-zero if any fails.
4. A section in `x2d/README.md`, and a line in the repository README's table if it changes what `x2d/` holds.

## A tray

`trays/build.py` is the model: a big Gridfinity bin (feet, lip) with an organiser inside. Anything in it that
must take a bin under a stacked tray sits on the tray's grid, never in an edge cell, and its height comes from
`STACK_Z` (our lip's land, STANDARDS.md). Check it the way that build does: stand-in bins seated, a second tray
stacked, both by boolean overlap.

## Before committing

- `make check` is green.
- `bins/out` is an allowlist in `.gitignore`: add the new part's `.stl`, `.step` and any printed plate's `.3mf`
  there. Slicer logs, flattened Bambu presets and old experiments stay out.
- `make scrub` is green, and nothing names a printer, a person, an account or a home folder: check `.3mf` and STEP
  headers too (`unzip -p file.3mf | grep -a ...`). Write "we", not a name.
- Conventional Commit subject; no attribution trailers.
