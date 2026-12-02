---
name: maker-project
description: Start a new 3D-printing or fabrication project as a plain folder - build.py, render/, out/, ref/, local/, README.md and slice.sh - with coupons first and every decision and measured number written down. Use when someone says "let's make a ...", "new print project", "design me a holder/box/bracket", "remix this model", or work on a part has no folder yet.
---

# Start a maker project

One folder per thing being made. Plain files, rebuilt from code: anyone can delete `out/` and get it back.

## The folder

```text
<name>/
  build.py        the model, from code: parameters at the top, checks at the end (freecad-build)
  slice.sh        time and grams per part, and the test plate as a project to print (bambu-cli-slicing)
  bambu_presets.py, project_presets.py   copied from the plugin, so slice.sh runs on its own
  render/         render.py and the PNGs it makes (render-and-review)
  out/            generated: STL and STEP per part, test-plate/, slice/, presets/, report.json
  ref/            sources: datasheets, measured photos, links to the models it follows
  local/          private captures: photos of the printer, the bed, people's things
  README.md
```

- `out/` is generated. Never edit it by hand.
- `ref/` keeps where things came from. A downloaded model never goes in the project: it stays in its own scratch
  folder, and what's made from it is shared only as its licence allows (`remix-a-model`).
- `local/` is never published or shared. Camera snapshots of the printer go here.
- A git repository is optional. Without one, the README is the record.

## Steps

1. **Write down the brief:** what it holds or does, the sizes that matter, and where each number came from.
   Measure what you can (`measure-from-photos`); for a remix, the source and its license (`remix-a-model`).
2. **Start `build.py`** with named parameters at the top (`freecad-build`). Each measured number gets a
   comment: who measured it, how, and how it was read ("about 5 in; taken from the gold fingers, the worst
   case"). Each guess says it is a guess.
3. **Design the coupons first:** the small pieces that decide the fit. Slot widths in steps, a short length of
   the rim, one clasp with its pins, a hole and peg ladder (`fits-and-tolerances`). Build them from the same
   functions as the real part, so they test the real geometry.
4. **Lay the coupons out on one test plate** in bed coordinates, with a build check that they fit and don't
   touch (`bambu-cli-slicing`, plate layout).
5. **Write `slice.sh`** from `references/slice-sh.md`, run it, and put the numbers in the README.
6. **Print the test plate** (`print-a-plate`), get the person's report on each coupon, tune the parameters,
   rebuild, and only then print the real parts.

## Coupons first

A test plate protects the big prints. The PCIe box's test plate took 1.5 h and 58 g and protected 6 hours and
345 g of box. It carried the slot coupon (three widths, marked with 1, 2 and 3 pips), U-shaped halves of the
rim fit, and one clasp with its pin mounts.

Lead with the plate count when you plan. People expect few plates: one person asked why seven when they expected two.
Say "three plates: the test plate, then the base, then the cover", with time and grams for each.

## README sections

1. **What:** one paragraph, the outside size, and what it is made from.
2. **Files:** a table of every file and what it is. Bold the one to print next.
3. **Print:** a table of part, time and grams from the slicer, with the preset, layer height and plate it was
   sliced for. Say whether times are model or total (`bambu-cli-slicing`). Then the plates, in order.
4. **Fit notes:** for each coupon, what to try with it, what "right" feels like, and which parameter to
   change in which direction ("tight: `FIT = 0.25`; sloppy: `FIT = 0.15`").
5. **Checks:** what `build.py` proves on every build, with its numbers, and what it doesn't (estimates,
   unmeasured guesses).
6. **Change it:** the commands to rebuild, render and slice, and how long each takes.
7. **License:** of the source and of this folder. A personal-use source means personal use only.

## Record decisions and numbers

- Each decision the person makes goes in the README the moment it is made, with its date: "<name>, 2026-12-01:
  lift-off cover with swing clasps".
- Each measured number goes into `build.py` as a parameter, and into the README's table with its source.
- Results from coupons: what was printed, what fit, and the parameter change it led to.
- Slicer numbers are re-run, not typed: `slice.sh` prints them, and the table is copied from its output.
- A failed print gets a line too: what happened, at which layer, and the fix (`fix-a-print`).
