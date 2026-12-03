# Our standards

What every part in this repository follows, so parts from different days fit, stack, grip and print the same way. A
change here is a decision: date it, and say why. Each model's build holds the numbers; this page says what they are
for. The first sections hold for everything we make; each collection then has its own, starting with
[Gridfinity](#gridfinity).

## Printing

Flat on the part's base, no supports, Textured PEI, PLA at our tuned settings (210 °C, 215 the first layer, the bed
at 65 °C), 0.20 mm layers, 3 walls, 15 % infill. `models/gridfinity/bins/slice.sh` puts several parts on one plate
(`BIN` with several names, `COUNT` of each).

- **Nothing steeper than 45 degrees overhangs**, and nothing needs supports: every cavity opens upward.
- **Nothing hollowed from the plate side** (2026-12-03). The 6x5 tray's v3 had feet as shells open underneath, to save
  filament: each foot's ceiling was a 39 mm bridge that sagged into strings, and only thin rings held the first layer
  to the plate. Feet are solid, and a build checks that every foot's bottom is whole on the plate and that nothing
  flat wider than 8 mm prints over air (a magnet hole's ceiling, 5.9 between its ribs, is the widest we print).

## Magnets

- **6 x 2 mm, pressed in** after printing (2026-12-02). Each hole is 6.5 mm with 8 round crush ribs that bring it to
  5.9 mm, 2.4 deep.
- **All the same way up.** Keep the magnets in one stack and always take the next from the same end, face up the
  same way: then every part pulls the same way on a magnetic base.
- Too tight or too loose: change `RIB_IN_D` (5.9 now; 5.95 to 6.0 looser, 5.8 tighter) and say so here.
- **The press fit is right** (2026-12-02): the first 3x1x3U pair's magnets pressed in and hold.

## Gridfinity

### The grid

- **Gridfinity's own envelope, unchanged:** 42 mm grid, bins 0.5 mm smaller than their cells (41.5 for one), 7 mm
  height units, kennetek's feet and stacking lip. The **feet never change**, so every bin fits any standard
  baseplate and stacks on any standard bin. The [X2D parts](models/gridfinity/x2d/) came first (their hotend and sock
  holders keep plain bottoms); [bins](models/gridfinity/bins/) follow everything below, and new X2D parts should too.
- **Names (bins):** `gridfinity-bin-<NX>x<NY>x<NU>u`, then `-mag` with magnet holes, then `-fit<gap>` when the lip's
  stacking fit isn't the standard 0.25 (`gridfinity-bin-3x1x3u-mag-fit0.05`).
- **Magnets: four per bin, at its outer corners**, whatever its size (2026-12-02), pressed in from below at
  kennetek's places (13 mm each way from a cell's centre): plenty of hold, a third of the magnets on a 3x1.

### Sizes we use

| Size | Height | Holds | For |
|------|--------|-------|-----|
| 1x1x1U | 11.4 mm | a 5.6 mm deep tray | flat small parts |
| 1x1x2U | 18.4 mm | 12.4 mL | small parts |
| 1x1x3U | 25.4 mm | 23 mL | small parts, the first bins |
| 3x1x3U | 25.4 mm | 73 mL | longer things |
| 4x2x3U | 25.4 mm | 15 resistor slots | electronics/: resistors, a blank label shelf |
| 3x2x3U | 25.4 mm | 7 resistor slots | electronics/ |
| 1x5x3U | 25.4 mm | 4 breadboards on edge | electronics/ |
| 3x2, 4x2, 5x2 | 19.7 mm | jumper wires, 10 / 15 / 20 cm | electronics/: combs on a plate, no lip |
| 2x2x4U | 28.0 mm | 500 lead holes | electronics/: a pin board, no lip, printed upside down |
| 6x5 tray | 36.9 mm | an organiser | trays/: feet under every cell; three sockets that take 3U bins and still stack |

Every size can be built (`NX`, `NY`, `NU`); add a row when we start using one.

### The pocket

One open pocket: 1.2 mm walls, the floor at 5.75 mm (above the gap between feet), and a 45 degree step in to the lip's
opening, so nothing overhangs. A 1U bin is too short for the whole step, so its pocket starts part way along it.

### Stacking

- **Every bin has the stacking lip**, stopped at a 0.5 mm flat so it prints (2026-12-02). A foot stacked in it
  meets that flat's inner edge before the lower chamfers touch, so stacked parts sit 0.5 mm higher than on a
  standard knife-edge lip: their bottom 0.15 above the rim, not 0.35 under it. Stack heights use that
  (models/gridfinity/trays/build.py's `STACK_Z`).
- **Stacked bins grip each other by friction** (2026-12-02), rather than magnets on top or a click bump. Only the
  lip's straight band moves in; the feet stay standard. The gap between a stacked bin's feet and the lip, each side,
  is `LIP_FIT`: the standard is 0.25, loose; **ours is 0.05** (2026-12-02), chosen without a coupon because a bin
  that comes out loose still stacks: printing the bin wastes nothing. The first 3x1x3U pair, at 0.10, stacked snugly
  but could be snugger (2026-12-02), so we went to 0.05. **Provisional** until a pair at 0.05 is stacked; at 0 the
  printed feet would bind. The first lip printed at 0.05, the 6x5 tray's, takes the MakerTray's standard feet
  (2026-12-03).

## Still to settle

- The snugger stacking fit (`LIP_FIT` 0.05): the next bins with the lip are its test.
