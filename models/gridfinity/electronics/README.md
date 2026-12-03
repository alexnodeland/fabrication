# Electronics

![The electronics parts, loaded: resistor bins, breadboards, jumper wires and a pin board](render/electronics.webp)

Gridfinity parts for an electronics bench. Each is built from scratch by a script here, sized from the parts it
holds and from [our standards](../STANDARDS.md): standard feet, the 6 x 2 mm magnets at the outer corners, and our
snug stacking lip (0.05 a side) on every bin.

| Script | Builds |
|--------|--------|
| `resistors.py` | Resistor bins, 4x2x3U (15 slots) and 3x2x3U (7 slots), with a blank label shelf |
| `breadboards.py` | A 1x5x3U holder for two full-size and two mini breadboards on edge, with spare slots |
| `wires.py` | Jumper wire holders for 10, 15 and 20 cm wires (3x2, 4x2, 5x2), and a coupon for their grip |
| `pinboard.py` | A 2x2x4U pin board that stores through-hole parts by their leads, and a coupon for its slot width |

```sh
make electronics                                            # from the repository's root: build and check them all
cd electronics && freecadcmd resistors.py                   # one script; its checks go to out/resistors.json
OUTDIR="$PWD/out" BIN=gridfinity-resistors-4x2x3u ../bins/slice.sh   # time, grams and a project
```

`render/render.py` renders them all (Blender): grey parts, blue contents.

They share [`lib/gridfinity.py`](../lib/gridfinity.py): the envelope, our lip, the pocket, the magnet holes and the
checks every part runs.

## Resistor bins

![The 4x2 and 3x2 resistor bins, a few resistors in the narrow slots](render/resistors.webp)

Narrow slots that hold a few resistors of one value each, with a flat shelf at the back for a label. A bin of the
same size stacked on top closes every slot, so no resistor crosses to another slot when the stack is carried or
tipped. A stacked bin's underside isn't flat: between its feet run channels along every grid line, 6.4 mm wide and
4.75 deep, and on a bin two cells deep one crosses every divider. So where a channel crosses a divider or the
shelf's front edge, a small key rises into it.

| What | Value | Why |
|------|-------|-----|
| 4x2x3U | 15 slots, 9.89 mm wide, 68.6 long | the narrowest a pair of tweezers reaches into (8 mm or more) |
| 3x2x3U | 7 slots, 16.56 mm wide, 68.6 long | room for fingers |
| Slot length | 68.6 mm | a 1/4 W resistor lying flat with straight leads, 62.5 mm (estimated from datasheets) |
| Dividers | 1.2 mm, up to the rim (21.0) | a stacked bin's feet sit 0.15 over them |
| Keys | the channels between a stacked bin's feet, less 0.3 a side, up to 4.1 over its bottom | close the channels; narrow going up at 45 degrees, so they print |
| Stacked | no opening over a divider or the shelf's edge passes a 2 mm rod (a body is 2.5) | checked with a stacked bin; without keys a 2 mm rod passes over every divider |
| Label shelf | 12.5 mm deep at the back, its top 1 mm under the rim, blank | for 12 mm label tape; the label stays under a stacked bin's feet |

Printing (X2D, PLA, Textured PEI, CLI estimates): the 4x2 2h20, 90 g; the 3x2 1h38, 62 g.

## Breadboard holder

![Two full-size breadboards and two minis standing in the holder](render/breadboards.webp)

Two full-size (830-point) breadboards in long slots down the bin, and two minis (170-point) in short slots across
its back, all standing on edge. Ours are just under half an inch thick, so three don't fit across one cell; the room
left over in each section is a narrow spare slot, for tweezers or a bundle of jumpers.

| What | Value | Why |
|------|-------|-----|
| Size | 1x5x3U, 41.5 x 209.5 x 25.4 mm | the boards' length fits five cells |
| Long slots | 2, 13.5 wide, 166.1 long | a full-size board: 6.5 in (165.1) long and 12.5 thick with its backing (measured with a ruler), 54.6 tall (estimated); 1.0 of play, 0.5 clear at each end |
| Short slots | 2, 13.5 wide, 36.3 long | a mini, 46.5 x 34.5 (estimated), as thick as the full-size; it stands on its short side |
| Spare slots | 6.9 wide between the long ones, 7.6 at the back | what the boards leave over |
| Slots laid out | in the opening at the rim | the narrowest place: under it the wall steps in to the lip at 45 degrees |
| Dividers | 1.2 mm, up to the rim | |

Loaded, the boards stand 60 mm (full-size) and 52 mm (minis) above the bed, so nothing stacks on the holder then.
Printing: 1h24, 53 g.

## Jumper wire holders

![The 10 cm holder, jumpers in every third gap](render/wires.webp)

Holders for breadboard jumper wires ("Dupont" wires, a 2.54 mm housing at each end) in 10, 15 and 20 cm lengths.
Each wire lies straight across the holder, sorted by colour, one colour to a gap. Combs of straight upright fins
hold each wire near both ends; a detent near the top of each fin narrows its gap to a pinch, so a wire pushed past it
stays put, even upside down. Each holder takes the whole wire; the plugs reach the ends, or a little past them, so
keep the cell beyond each end clear of anything taller than the holder's plate.

**Print the coupon first** (`gridfinity-wires-coupon`, 1.2 g, 11 min): it settles the pinch.

| What | Value | Why |
|------|-------|-----|
| Holders | 10 cm: 3x2, 15 cm: 4x2, 20 cm: 5x2; 19.7 mm tall | the wire inside; the plug tips at the ends (10 cm), 4.0 and 8.0 past them (15, 20 cm) |
| Wire | 1.2 mm insulation (designed for 1.0 to 1.4), housings 2.6 x 2.6 | estimated: 26-28 AWG jumpers |
| Length | the wire alone; each plug adds 12.7, pins included | measured with a ruler: a 20 cm jumper is 225.4 tip to tip |
| Gaps | 27 per comb, 1.8 wide, 3.0 pitch; 5 wires each | one colour of a 40-wire ribbon (10 colours x 4) and a spare; the pitch at least a housing's width |
| Pinch | 0.9 (provisional) | under the thinnest wire, at least 60 % of the thickest |
| Fins | 1.2 thick, a 45 degree detent, 0.8 at the tip | prints without supports |
| Combs | 6 mm inside the housings; plain middle combs at most 60 mm apart (1, 2 and 3 of them) | room for a gap's housings to fan out |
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

Printing: the 3x2 1h30, 42 g; the 4x2 1h56, 56 g; the 5x2 2h23, 69 g.

## Pin board

![The pin board, a DIP-14 across an IC channel and three resistors on the plate](render/pinboard.webp)

A 2x2x4U plate for through-hole parts: resistors, diodes, LEDs, capacitors, transistors, pin headers and DIP ICs
stand in it by their leads, pushed into slots on the 2.54 mm breadboard lattice. Its feet are standard, so it sits on
any baseplate. It has **no stacking lip**: its top is a pin field, and nothing stacks on it. The STL and STEP are
**upside down, as it prints**.

**Print the coupon first** (`gridfinity-pinboard-coupon`, 5.8 g, 20 min): it settles the slot width.

| What | Value | Why |
|------|-------|-----|
| Footprint | 2 x 2 cells, 83.5 x 83.5 mm | |
| Height | 4U: 28 mm, no lip | 25.6 under the plate: uncut leads (17-28 mm, estimated) go in to their parts' bodies; at 2U they stood proud |
| Plate | 2.4 mm, flat | 12 layers of 0.2; the depth a slot grips over |
| Lattice | 2.54 mm, one over the whole board, centred | the breadboard standard |
| Slots | 100 strips of 5 holes (500 holes), along y | a breadboard's strips; 5 left out beside each magnet column |
| IC channels | 7.62 mm between every pair of strips in line, the ribs between cells too | the 0.3 in DIP standard: a DIP-28 over each rib, a DIP-20 in each cell; 0.6 in DIPs fit |
| `SLOT_W` | 0.55 mm, **provisional** | just under 1/4 W resistor leads (0.5-0.6 round), over DIP legs (0.46 x 0.25): estimated. LEDs about 0.5 square, headers 0.64 square |
| Lead-in | 0.3 mm at 45 degrees round each mouth | the mouths are on the bed: it guides leads and counters elephant's foot |
| Under the plate | hollow, open at the bottom, walls 1.2 (2.9 between cells) | room for leads 25.6 mm long below the plate; on a baseplate or a desk a longer lead stops there, 28 mm from the top. Beside the ribs, a lead stops on a foot's inside, 21 mm or more down |
| Magnets | 4, at the outer corners, each in a solid column up to the plate | no slot within 0.5 of one |

The coupon has the board's slots at 0.5, 0.6, 0.7 and 0.8 mm, marked by 1 to 4 notches in its front edge; each group
is 4 columns of two strips across an IC channel. Try a 1/4 W resistor, an LED, a header strip and a DIP-8 in each
group, then set `SLOT_W` to the one that holds them lightly (`SLOT_W=0.65 freecadcmd pinboard.py`) and write it
here. The webs between slots are too stiff to flex, so any grip comes from the printed gap: if one width can't suit
both DIP legs and header posts, the board may need two widths.

Printing: **upside down, the plate on the bed**, as exported. The slots print as clean gaps from the first layer,
the magnet holes open upward, and nothing overhangs past 45 degrees. The board 1h40, 48 g.

## Coupons first

Both grips are provisional until their coupons are tried. `out/gridfinity-electronics-coupons.3mf` (24 min, 7 g) has the pin
board's and the wire holder's coupons on one plate.

## Checks

Every script checks each part and exits non-zero if a check fails. An exception fails the build too. The checks:

- one valid solid of the exact size;
- our stacking lip, probed at four heights;
- the contents' stand-ins (resistors, boards, wires and their housings) seated, touching nothing;
- a resistor bin with a bin of its size stacked on it: no opening over a divider passes a 2 mm rod (`KEYS=0` builds
  it without keys, and this check then fails);
- the wire holders' gaps, fins and pinch, probed on the solid; no overhang over 45 degrees on the exported mesh;
- the pin board's lattice, slot widths and IC channels probed; a lead through every slot touching nothing below the
  plate; DIP ICs seated on their shoulders; walls measured through the solid;
- slot widths and dividers;
- the label shelf flat and clear;
- each magnet gripped by all its ribs;
- a watertight STL.

## Where the ideas come from

We built these from scratch after models we liked, measured from their files for their ideas and layouts; none of
their geometry is used. See [NOTICE](../NOTICE).

- The resistor bins follow two MakerWorld models: GigaLatte's "Resistor Bin Gridfinity 4x2 3U" (narrow slots, a
  label shelf) and ondrejbek's "Gridfinity resistor bin" (seven wide slots).
- The breadboard holder follows deloera1414's "Gridfinity 5x1 Breadboard Organizer".
- The wire holders follow Anti Veeranna's "Gridfinity wire holder for breadboard wires": combs that hold jumpers by
  their ends. Its licence doesn't allow sharing a remix, so only the idea is used: our grip is a detent on straight
  fins, our sizes come from the wires.
- The pin board follows the idea of Min.R's "Gridfinity Electronic Component Holder / Storage": a Gridfinity plate
  that holds parts by their leads. Its licence doesn't allow sharing a remix, so only the idea is used: our layout
  comes from the breadboard standard, our slot width from a coupon.

## Results

| Date | Part | Result |
|------|------|--------|
| 2026-12-02 | All | Designed; not printed yet |
