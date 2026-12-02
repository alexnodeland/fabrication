# Electronics

Gridfinity parts for an electronics bench. Each is built from scratch by a script here, sized from the parts it
holds and from [our standards](../STANDARDS.md): standard feet, the 6 x 2 mm magnets at the outer corners, and our
snug stacking lip (0.05 a side) on every bin.

| Script | Builds |
|--------|--------|
| `resistors.py` | Resistor bins, 4x2x3U (15 slots) and 3x2x3U (7 slots), with a blank label shelf |
| `breadboards.py` | A 1x5x3U holder for three full-size and three mini breadboards on edge |
| `wires.py` | Jumper wire holders for 10, 15 and 20 cm wires (3x2, 4x2, 5x2), and a coupon for their grip |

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

## Jumper wire holders

Holders for breadboard jumper wires ("Dupont" wires, a 2.54 mm housing at each end) in 10, 15 and 20 cm lengths.
Each wire lies straight across the holder, sorted by colour, one colour to a gap. Combs of straight upright fins
hold each wire near both ends; a detent near the top of each fin narrows its gap to a pinch, so a wire pushed past it
stays put, even upside down. Each holder takes the whole wire, housings included, so any bin can stand beside it.

**Print the coupon first** (`gridfinity-wires-coupon`, 1.2 g, 11 min): it settles the pinch.

| What | Value | Why |
|------|-------|-----|
| Holders | 10 cm: 3x2, 15 cm: 4x2, 20 cm: 5x2; 19.7 mm tall | the whole wire inside, the housings' tips 12.75 / 8.75 / 4.75 in from the ends |
| Wire | 1.2 mm insulation (designed for 1.0 to 1.4), housings 2.6 x 2.6 x 14 | estimated: 26-28 AWG jumpers |
| Length | housing tip to housing tip | assumed |
| Gaps | 27 per comb, 1.8 wide, 3.0 pitch; 5 wires each | one colour of a 40-wire ribbon (10 colours x 4) and a spare; the pitch at least a housing's width |
| Pinch | 0.9 (provisional) | under the thinnest wire, at least 60 % of the thickest |
| Fins | 1.2 thick, a 45 degree detent, 0.8 at the tip | prints without supports |
| Combs | 6 mm inside the housings; plain middle combs at most 60 mm apart | room for a gap's housings to fan out |
| Gap bottoms | z 10.25 | a gap's fanned housings clear the plate |
| Base | standard feet, a plate, 4 corner magnets, no lip | the combs stand above any rim |

The coupon is one comb of the holders' fins with six gaps: plain, 0.7, 0.8, 0.9, 1.0, plain. Dots in line with each
gap mark its pinch: 1 dot = 0.7, 2 = 0.8, 3 = 0.9, 4 = 1.0. With the thinnest and the thickest wire we have:
1. Push each into each gap: which go in by fingertip, which need force.
2. Stack five in the gap we like.
3. Turn it upside down and shake: what stays?
4. Push in and pull out about 20 times, then look at the fin roots for cracks (they bend across the layers).

Then set `PINCH` to the winner; if the roots crack, a taller `HOLD_H` softens the fins. The grip forces and the
fins' strain in `out/wires.json` are model estimates, not measurements.

Printing: the 3x2 1h19, 39 g; the 4x2 1h46, 53 g; the 5x2 2h12, 66 g.

## Checks

Every script checks each part and exits non-zero if a check fails. An exception fails the build too. The checks:
- one valid solid of the exact size;
- our stacking lip, probed at four heights;
- the contents' stand-ins (resistors, boards, wires and their housings) seated, touching nothing;
- the wire holders' gaps, fins and pinch, probed on the solid; no overhang over 45 degrees on the exported mesh;
- slot widths and dividers;
- the label shelf flat and clear;
- each magnet gripped by all its ribs;
- a watertight STL.

## Where the ideas come from

We built these from scratch after models we liked; none of their files or geometry is used. See [NOTICE](../NOTICE).
- The resistor bins follow two MakerWorld models: GigaLatte's "Resistor Bin Gridfinity 4x2 3U" (narrow slots, a
  label shelf) and ondrejbek's "Gridfinity resistor bin" (seven wide slots).
- The breadboard holder follows deloera1414's "Gridfinity 5x1 Breadboard Organizer".
- The wire holders follow Anti Veeranna's "Gridfinity wire holder for breadboard wires": combs that hold jumpers by
  their ends. Its licence doesn't allow sharing a remix, so only the idea is used: our grip is a detent on straight
  fins, our sizes come from the wires.

## Results

| Date | Part | Result |
|------|------|--------|
| 2026-12-02 | All | Designed; not printed yet |
