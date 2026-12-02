# Electronics

Gridfinity parts for an electronics bench. Each is built from scratch by a script here, sized from the parts it
holds and from [our standards](../STANDARDS.md): standard feet, the 6 x 2 mm magnets at the outer corners, and our
snug stacking lip (0.05 a side) on every bin.

| Script | Builds |
|--------|--------|
| `resistors.py` | Resistor bins, 4x2x3U (15 slots) and 3x2x3U (7 slots), with a blank label shelf |
| `breadboards.py` | A 1x5x3U holder for three full-size and three mini breadboards on edge |

```sh
make electronics                                            # from the repository's root: build and check them all
cd electronics && freecadcmd resistors.py                   # one script; its checks go to out/resistors.json
OUTDIR="$PWD/out" BIN=gridfinity-resistors-4x2x3u ../bins/slice.sh   # time, grams and a project
```

They share [`lib/gridfinity.py`](../lib/gridfinity.py): the envelope, our lip, the pocket, the magnet holes and the
checks every part runs.

## Resistor bins

Narrow slots that hold a few resistors of one value each, with a flat shelf at the back for a label. A bin stacked on
top closes every slot, so nothing falls out when the stack is carried or tipped.

| What | Value | Why |
|------|-------|-----|
| 4x2x3U | 15 slots, 9.89 mm wide, 68.6 long | the narrowest a pair of tweezers reaches into (8 mm or more) |
| 3x2x3U | 7 slots, 16.56 mm wide, 68.6 long | room for fingers |
| Slot length | 68.6 mm | a 1/4 W resistor lying flat with straight leads, 62.5 mm (estimated from datasheets) |
| Dividers | 1.2 mm, up to the rim (21.0) | a stacked bin's feet sit 0.15 over them |
| Label shelf | 12.5 mm deep at the back, its top 1 mm under the rim, blank | for 12 mm label tape; the label stays under a stacked bin's feet |

Printing (X2D, PLA, Textured PEI, CLI estimates): the 4x2 2h18, 89 g; the 3x2 1h37, 61 g.

## Breadboard holder

Three full-size (830-point) breadboards in long slots down the bin, and three minis (170-point) in short slots
across its back, all standing on edge.

| What | Value | Why |
|------|-------|-----|
| Size | 1x5x3U, 41.5 x 209.5 x 25.4 mm | the boards' length fits five cells |
| Long slots | 3, 11.30 wide, 166.1 long | a full-size board, 165.1 x 54.6 x 10 with its backing (estimated), 0.5 clear at each end |
| Short slots | 3, 11.53 wide, 36.3 long | a mini, 46.5 x 34.5 x 10 (estimated), stands on its short side |
| Slots laid out | in the opening at the rim | the narrowest place: under it the wall steps in to the lip at 45 degrees |
| Dividers | 1.2 mm, up to the rim | |

Loaded, the boards stand 60 mm (full-size) and 52 mm (minis) above the bed, so nothing stacks on the holder then.
Printing: 1h24, 53 g.

## Checks

Every script checks each part and exits non-zero if a check fails. An exception fails the build too. The checks:
- one valid solid of the exact size;
- our stacking lip, probed at four heights;
- the contents' stand-ins (resistors, boards) seated, touching nothing;
- slot widths and dividers;
- the label shelf flat and clear;
- each magnet gripped by all its ribs;
- a watertight STL.

## Where the ideas come from

We built these from scratch after models we liked; none of their files or geometry is used. See [NOTICE](../NOTICE).
- The resistor bins follow two MakerWorld models: GigaLatte's "Resistor Bin Gridfinity 4x2 3U" (narrow slots, a
  label shelf) and ondrejbek's "Gridfinity resistor bin" (seven wide slots).
- The breadboard holder follows deloera1414's "Gridfinity 5x1 Breadboard Organizer".

## Results

| Date | Part | Result |
|------|------|--------|
| 2026-12-02 | All | Designed; not printed yet |
