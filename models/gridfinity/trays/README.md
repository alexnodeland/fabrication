# Trays

![The 6x5 tray with a 3U bin in a back socket and a 1U bin in the front one](render/tray.webp)

## 6x5 project tray

A stackable organiser tray, 251.5 × 209.5 × 36.9 mm: a 6x5 Gridfinity bin, with feet under every cell. Its three
Gridfinity sockets take bins up to 3U **and still let the next tray stack on top**.

| File | What it is |
|------|------------|
| `build.py` | The tray, built headless by FreeCAD with its checks (`HOLLOW_FEET=1` builds v3's hollow feet, only to see the printing checks fail) |
| `out/gridfinity-tray-6x5.stl` / `.step` | The tray |
| `out/gridfinity-tray-6x5-x1.3mf` | It sliced for the X2D (PLA, Textured PEI): about 7h53, 236 g |
| `render/render.py` | The renders here (Blender): `tray.webp`, `front.webp`, `side.webp`, `magnets.webp`, `top.webp`, `stack.webp`, `underside.webp` |

```sh
make trays                                                    # from the repository's root: build and check
OUTDIR="$PWD/out" BIN=gridfinity-tray-6x5 ../bins/slice.sh    # from here: time, grams and a project
/Applications/Blender.app/Contents/MacOS/Blender -b -P render/render.py -- --preview
```

### Where it comes from

The layout follows the Rugged Ultimate MakerTray (MakerWorld 1356496):

- a back row: a large compartment, four small ones and a medium one;
- a long slot with low ridges for screwdrivers and pens;
- a big bay;
- down the right, three Gridfinity spots over two magnet trays, each marked with a magnet;
- scoops where the bay and the front magnet tray meet the front;
- a front wall cut down and chamfered;
- a diamond lattice through the side and back walls, from the dividers to just under the top, along the front
  chamfer;
- Gridfinity feet under every cell.

We measured that tray from its file and built this one from scratch; none of its geometry is used. Its licence
doesn't allow sharing a remix, and a remix wouldn't have helped anyway: its spots sit 11 mm under the next tray,
room for a 1U bin at most.

![Top view: the layout](render/top.webp)

### What's different, and why

- **36.9 mm tall** (the MakerTray is 23.05), so a 3U bin (25.4 mm) stands in a socket under the next tray. The
  sockets sit in the right edge column, inset from the walls like the MakerTray's spots, so they can't line up with
  the feet of the tray above. A bin in one must end under that tray's bottom. With feet under every cell, a socket's
  floor can't go below the tray's floor, so the tray grows instead: sockets flush with the dividers, a bin's top
  0.55 mm under the next tray.
- **Real Gridfinity sockets**, kennetek's baseplate profile, with four magnets each, as the MakerTray's spots have.
- **Solid feet.** v3's feet were shells open underneath, to save filament, and they printed badly: each foot's
  ceiling was a 39 mm bridge that sagged into strings, and only thin rings held the first layer to the plate. The
  build now checks both (Results).

![A second tray lifted above the first: the 3U bin stands under it](render/stack.webp)

![Low at the front: the cut-down front wall, its chamfers and the scoops](render/front.webp)

![The left wall from outside: the lattice from the dividers to just under the top, and along the front chamfer](render/side.webp)

![The magnet trays: a horseshoe sunk in each floor](render/magnets.webp)

![From below: solid Gridfinity feet under every cell, and the magnet holes](render/underside.webp)

### The numbers

| What | Value | Why |
|------|-------|-----|
| Footprint | 6 x 5 cells, 251.5 × 209.5 mm | the MakerTray's; fits the X2D's 256 mm bed |
| Height | rim 32.5, lip top 36.9 | a 3U bin in a socket stays under the next tray |
| Feet | Gridfinity, under all 30 cells, solid; it sits on a 6x5 baseplate | hollow feet strung (v3) |
| Compartment floors | 6.5 mm | the MakerTray's (6.5 to 7.0); 1.75 mm over the gaps between feet |
| Dividers | 11.35 mm: compartments 4.85 deep | the MakerTray's are 4.7 to 5.2 deep |
| Sockets | top 11.35 (the dividers'), floor 6.7 | a 3U bin's top 32.1, the next tray's bottom 32.65 |
| Next tray's seat | the rim + 0.15 | its feet meet our lip's 0.5 mm top land (STANDARDS.md) |
| Front wall | 15.2 mm, 5 mm deep on top; sides chamfered down to it at 45 degrees | the MakerTray's is 8.7 over its floor |
| Scoops | a quarter round of 8.7 mm from the front wall's top to the floor | into the big bay and the front magnet tray |
| Lattice | 826 holes: diamonds 4.4 mm across, 6 mm apart, rows 3 mm apart and staggered, clipped to a window from z 12.65 to 33.65 (3.25 under the top), 2.0 from the front chamfer, 6.0 from the walls' ends; bars 1.13 mm | the MakerTray's window, measured: 3.25 under its top, 1.5 to 2 from its chamfer, 7.75 and 10 from its ends. The lip's top 3.25 stays solid: a stacked tray rests there. The diamonds' sides lie along the chamfer, so whole diamonds line it |
| Walls, dividers, frame | 2.0, 3.0, 3.0 mm | |
| Stacking fit | `LIP_FIT` 0.05 a side, along the sides and back | our standard snug lip; the front is cut away |
| Magnets (6 x 2) | 4 under the corner feet; 4 in each socket's floor, from above; 3 under each magnet tray, from below | 22 |
| Magnet marks | a horseshoe, 14 x 16.3 mm, 0.6 deep, in each magnet tray's floor | shows which trays hold; 0.4 of floor stays over the magnets it crosses (the MakerTray's: about 0.3) |

The back row keeps the MakerTray's 52:34 widths, in a main area 198.5 mm wide (the MakerTray's is 186.6). The slot
has three low ridges, 0.8 mm tall.

### Checks (`build.py`)

- One valid solid of the right size, which fits the bed.
- Gridfinity feet under all 30 cells.
- The stacking lip probed along the back.
- A 3U bin in each socket: on its floor, touching nothing, its top at least 0.5 under the next tray.
- **A second tray stacked on top:** resting on the lip, clear of every 3U bin.
- The front wall cut to its height, the side chamfers, and the scoops: solid under their curve, air above it.
- The lattice measured on a section through each wall: its reach to the top, the front chamfer and the walls'
  ends, the lip above it whole, the bars at least 1 mm.
- Every foot's whole bottom on the plate, apart from the magnet holes.
- No flat face printed over air wider than 8 mm (a magnet hole's ceiling is 5.9). With v3's hollow feet both
  this and the plate check fail: a third of the feet's bottoms on the plate, and 39 mm bridges.
- A horseshoe in each magnet tray's floor, at least 0.4 of floor over every magnet.
- Dividers and floors.
- Every magnet hole in a solid foot.
- A watertight STL.

### Printing

Flat on its feet, no supports, Textured PEI, PLA at our tuned settings (STANDARDS.md). Nothing flat prints over air
wider than a magnet hole's ceiling. The lattice's diamonds overhang at 45 degrees; the rows the window cuts in half
have flat tops, 4.4 mm bridges at most. It is big and flat, and at 251.5 mm on a 256 mm bed there's no room for a
brim: wash the plate with dish soap first, hold it by its edges, and look for old plastic on it.

**Socket magnets** go in from above, so they face the bins' foot magnets: before pressing one in, hold it over a
bin's magnet and put in the face that pulls. **Magnet-tray magnets** go in from below: push each up its hole with a
screwdriver until it stops in the ribs, 1 mm under the tray's floor.

### Results

| Date | Result |
|------|--------|
| 2026-12-02 | v1: 4U, sockets one column in, an outer column of dishes, solid walls (260 g). Not printed |
| 2026-12-02 | v2, after a review: the right column, sunk sockets over a merged foot, scoops, the cut-down front, the lattice, hollow feet (212 g). Not printed |
| 2026-12-02 | v3: Gridfinity feet under every cell, so taller (36.9 mm), sockets flush with the dividers with magnets, hollow feet (215 g). Printed overnight in marble PLA (the project's colour `#E8E0D8` maps it to that spool), lip fit 0.05 |
| 2026-12-03 | v3 printed: the MakerTray, on standard feet, stacks on our 0.05 lip; two of ours not tried yet. The hollow feet's ceilings sagged into strings, and the plate held them only by thin rings. One foot's corner, on the edge by the bed's side, lost its first layers; the other 29 came out clean, on settings already tuned (STANDARDS.md). The cause isn't known; next time we wash the plate first and look for old plastic on it. The lattice stopped 5.9 under the top and 10 short of the chamfer: the MakerTray's runs to 3.25 and along it. Its magnet trays are marked with a magnet; ours weren't |
| 2026-12-03 | v4, this one: solid feet, the lattice clipped to a window like the MakerTray's (3.25 under the top, along the front chamfer, 6 from the ends), a horseshoe in each magnet tray (236 g, 7h53). Not printed yet |
