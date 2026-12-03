# Gridfinity bins

Plain, open Gridfinity bins of any size, with optional magnet holes: one pocket, standard feet and stacking lip.
Started 2026-12-02 to use up the end of a black PLA spool: 1x1x3U bins with magnets, printed one at a time until the
spool runs out.

| File | What it is |
|------|------------|
| `build.py` | The bin, built headless by FreeCAD with its checks. `NX`, `NY`, `NU` set the size (default 1x1x3U); `MAGNETS=0` leaves the holes out; `LIP_FIT` the stacking fit (ours, 0.05, by default; Gridfinity's standard is 0.25); `COUPON=1 MARK=n` a lip ring to test it |
| `slice.sh` | Time and grams, and a plate of `COUNT` bins as a Bambu Studio project that keeps its settings |
| `out/gridfinity-bin-1x1x3u-mag-fit0.05.stl` / `.step` | The 1x1x3U bin with magnet holes, at our fit |
| `out/gridfinity-bin-1x1x3u-mag-fit0.05-x1.3mf` | One of them, sliced for the X2D in black PLA (A1) |
| `out/gridfinity-bin-1x1x1u-mag-fit0.05.stl`, `-1x1x2u-mag-fit0.05.stl` | The 1U and 2U magnet bins |
| `out/gridfinity-bin-1x1x1u-mag-fit0.05-x1.3mf` / `-1x1x2u-mag-fit0.05-x1.3mf` | One 1U bin (19 min, 7.4 g) or one 2U bin (22 min, 9.0 g) on its own |
| `out/gridfinity-bins-1u-2u-mag-x4.3mf` | Two of each on one plate, black PLA (A1): 1h5m, 32.8 g |
| `out/gridfinity-bin-3x1x3u-mag-fit0.05-x2.3mf` | Two 3x1x3U bins with our snug lip (0.05 a side): 1h26m, 53.5 g |
| `out/gridfinity-bin-3x1x3u-mag-fit0.10-x2.3mf` | The pair we printed first, at 0.10 a side, black PLA (A1): 1h26m, 53.4 g |
| `out/gridfinity-lip-coupon-fit*.stl` | Lip rings to test the stacking fit (1, 2, 3 notches = 0.15, 0.10, 0.05); not printed: we printed bins instead |
| [`../STANDARDS.md`](../STANDARDS.md) | **Our standards**: sizes, magnets, stacking, printing; what every bin follows |
| `../../../plugins/workshop/scripts/` | `slice.sh` runs the plugin's preset flattener and project fixer from there |

```sh
/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build.py   # writes out/ and out/report.json
./slice.sh                                                             # COUNT=2, COLOUR='#FFFFFF', BIN=... to change
NU=1 /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build.py   # another height
BIN='gridfinity-bin-1x1x1u-mag-fit0.05 gridfinity-bin-1x1x2u-mag-fit0.05' COUNT=2 NAME=gridfinity-bins-1u-2u-mag-fit0.05-x4 ./slice.sh
```

freecadcmd may not print the checks when its output goes to a file: read `out/report.json`.

## The bin

- **Envelope:** the Gridfinity standard, from the [X2D parts'](../x2d/) checked code (kennetek's numbers): 41.5 mm a cell,
  feet 0.8/1.8/2.15, the stacking lip 0.7/1.8/1.9 stopped at a 0.5 mm flat so it prints. 1x1x3U is
  41.5 x 41.5 x 25.4 mm.
- **Pocket:** 1.2 mm walls, the floor at 5.75 mm (above the gap between feet, for bins wider than one cell), and a
  45 degree step in to the lip's opening under the rim, so nothing overhangs. A 1x1x3U bin holds 23 mL, a 2U
  12.4 mL. A 1U bin (11.4 mm tall) is too short for the whole step: its pocket starts 1.35 mm in from the outside,
  part way along it, so it is a shallow tray about 5.6 mm deep to the top of the lip.
- **Magnets:** 6 x 2 mm, pressed in from below after printing. Four per cell, 26 mm apart
  (kennetek's positions). Each hole is 6.5 mm across and 2.4 deep with 8 round crush ribs that bring it to 5.9 mm,
  and a 0.5 mm lead-in at the mouth. The magnet sits 0.4 mm up inside the foot, with 3.35 mm of plastic between it
  and the pocket floor.

## Checks (`build.py`)

One valid solid of the right size; the lip profile probed at four heights; the pocket leaves the lip whole; walls
1.2 mm all round; the floor above the feet's gap and the 45 degree step; a 6.0 magnet presses on all 8 ribs and a 5.8
probe clears them; 5.9 mm across the ribs; each hole's mouth at least 1.0 mm from the foot's edge; a watertight STL.

## Printing

Flat on its feet, no supports, Textured PEI. Our tuned PLA settings (210 °C, 215 the first layer,
retraction 0.8 mm, first layer 30 mm/s, the bed at 65 °C), 0.20 mm layers, 3 walls, 15 % infill.
One 1x1x3U magnet bin: 10.5 g, 25 min.

## Results

| Date | Bin | Result |
|------|-----|--------|
| 2026-12-02 | 1x1x3U magnets #1, black | printed, 25 min, 10.49 g. The magnet fit is still to report |
| 2026-12-02 | 1x1x3U magnets #2, black | printed, 25 min |
| 2026-12-03 | All bins at our 0.05 fit | the 1x1 bins' files, built at Gridfinity's 0.25 until now, are rebuilt at 0.05 like the 3x1. The ones printed at 0.25 still stack, just looser |
| 2026-12-02 | 2x 1x1x1U + 2x 1x1x2U magnets, black, one plate | printed, 1h5m, 32.8 g |
| 2026-12-02 | 2x 3x1x3U magnets (corners), snug lip 0.10 | stacked snugly, but could be snugger: our fit is now 0.05. The magnets pressed in and hold |

**The magnet fit is the thing to check on the first bin.** Press a magnet in with a flat tool. Too tight (cracks the
foot, or won't go in): lower `RIB_R`'s reach by raising `RIB_IN_D` to 5.95-6.0. Too loose (falls out upside down):
lower `RIB_IN_D` to 5.8. Rebuild and reslice before the next bin.
