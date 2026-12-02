# Trays

![The 6x5 tray with a 3U bin in a back socket and a 1U bin in the front one](render/tray.png)

## 6x5 project tray

A stackable organiser tray, 251.5 × 209.5 × 36.9 mm: a 6x5 Gridfinity bin, with feet under every cell. Its three
Gridfinity sockets take bins up to 3U **and still let the next tray stack on top**.

| File | What it is |
|------|------------|
| `build.py` | The tray, built headless by FreeCAD with its checks (`HOLLOW_FEET=0` for solid feet) |
| `out/gridfinity-tray-6x5.stl` / `.step` | The tray |
| `out/gridfinity-tray-6x5-x1.3mf` | It sliced for the X2D (PLA, Textured PEI): about 6h55, 215 g |
| `render/render.py` | The renders here (Blender): `tray.png`, `front.png`, `top.png`, `stack.png`, `underside.png` |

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
- down the right, three Gridfinity spots over two magnet trays;
- scoops where the bay and the front magnet tray meet the front;
- a front wall cut down and chamfered;
- a diamond lattice in the side and back walls;
- Gridfinity feet under every cell.

We measured that tray from its file and built this one from scratch; none of its geometry is used. Its licence
doesn't allow sharing a remix, and a remix wouldn't have helped anyway: its spots sit 11 mm under the next tray,
room for a 1U bin at most.

![Top view: the layout](render/top.png)

### What's different, and why

- **36.9 mm tall** (the MakerTray is 23.05), so a 3U bin (25.4 mm) stands in a socket under the next tray. The
  sockets sit in the right edge column, inset from the walls like the MakerTray's spots, so they can't line up with
  the feet of the tray above. A bin in one must end under that tray's bottom. With feet under every cell, a socket's
  floor can't go below the tray's floor, so the tray grows instead: sockets flush with the dividers, a bin's top
  0.55 mm under the next tray.
- **Real Gridfinity sockets**, kennetek's baseplate profile, with four magnets each, as the MakerTray's spots have.
- **Lighter**, 215 g against the MakerTray's 217, though 14 mm taller:
  - the lattice walls;
  - feet that are 1.2 mm shells, open underneath, except where magnets sit. Solid feet everywhere: `HOLLOW_FEET=0`.

![A second tray lifted above the first: the 3U bin stands under it](render/stack.png)

![Low at the front: the cut-down front wall, its chamfers and the scoops](render/front.png)

![From below: Gridfinity feet under every cell, hollow except where magnets sit](render/underside.png)

### The numbers

| What | Value | Why |
|------|-------|-----|
| Footprint | 6 x 5 cells, 251.5 × 209.5 mm | the MakerTray's; fits the X2D's 256 mm bed |
| Height | rim 32.5, lip top 36.9 | a 3U bin in a socket stays under the next tray |
| Feet | Gridfinity, under all 30 cells; it sits on a 6x5 baseplate | |
| Compartment floors | 6.5 mm | the MakerTray's (6.5 to 7.0); 1.75 mm over the gaps between feet |
| Dividers | 11.35 mm: compartments 4.85 deep | the MakerTray's are 4.7 to 5.2 deep |
| Sockets | top 11.35 (the dividers'), floor 6.7 | a 3U bin's top 32.1, the next tray's bottom 32.65 |
| Next tray's seat | the rim + 0.15 | its feet meet our lip's 0.5 mm top land (STANDARDS.md) |
| Front wall | 15.2 mm, 5 mm deep on top; sides chamfered down to it at 45 degrees | the MakerTray's is 8.7 over its floor |
| Scoops | a quarter round of 8.7 mm from the front wall's top to the floor | into the big bay and the front magnet tray |
| Lattice | 471 diamonds, 4.4 mm across, 6 mm apart, in 5 staggered rows (z 13.35 to 31.0); bars 1.13 mm | under the wall's step to the lip, 10 mm clear of corners and the front chamfer |
| Walls, dividers, frame | 2.0, 3.0, 3.0 mm | |
| Stacking fit | `LIP_FIT` 0.05 a side, along the sides and back | our standard snug lip; the front is cut away |
| Magnets (6 x 2) | 4 under the corner feet; 4 in each socket's floor, from above; 3 under each magnet tray, from below | 22 |

The back row keeps the MakerTray's 52:34 widths, in a main area 198.5 mm wide (the MakerTray's is 186.6). The slot
has three low ridges, 0.8 mm tall.

### Checks (`build.py`)

- One valid solid of the right size, which fits the bed.
- Gridfinity feet under all 30 cells.
- The stacking lip probed along the back.
- A 3U bin in each socket: on its floor, touching nothing, its top at least 0.5 under the next tray.
- **A second tray stacked on top:** resting on the lip, clear of every 3U bin.
- The front wall cut to its height, the side chamfers, and the scoops: solid under their curve, air above it.
- The lattice's bars at least 1 mm.
- Dividers and floors.
- Every magnet hole in a solid foot.
- A watertight STL.

### Printing

Flat on its feet, no supports, Textured PEI, PLA at our tuned settings (STANDARDS.md). Each hollow foot's ceiling is
a 39 mm bridge, which PLA spans. The lattice's diamonds overhang at 45 degrees. It is big and flat: clean the plate
well, and add a brim if its corners lift.

**Socket magnets** go in from above, so they face the bins' foot magnets: before pressing one in, hold it over a
bin's magnet and put in the face that pulls. **Magnet-tray magnets** go in from below: push each up its hole with a
screwdriver until it stops in the ribs, 1 mm under the tray's floor.

### Results

| Date | Result |
|------|--------|
| 2026-12-02 | v1: 4U, sockets one column in, an outer column of dishes, solid walls (260 g). Not printed |
| 2026-12-02 | v2, after a review: the right column, sunk sockets over a merged foot, scoops, the cut-down front, the lattice, hollow feet (212 g). Not printed |
| 2026-12-02 | v3, this one: Gridfinity feet under every cell, so taller (36.9 mm), sockets flush with the dividers with magnets (215 g). Printing from 17:37 in marble PLA (the project's colour `#E8E0D8` maps it to that spool), lip fit 0.05 |
