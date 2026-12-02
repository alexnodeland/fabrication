# Trays

![The 6x5x4U tray with a 3U bin in a back socket and a 1U bin in the front one](render/tray.png)

## 6x5x4U project tray

A stackable organiser tray, 251.5 × 209.5 × 32.4 mm (a 6x5 Gridfinity bin, 4U), whose three Gridfinity sockets take
bins up to 3U **and still let the next tray stack on top**.

| File | What it is |
|------|------------|
| `build.py` | The tray, built headless by FreeCAD with its checks (`HOLLOW_FEET=0` for solid feet) |
| `out/gridfinity-tray-6x5x4u.stl` / `.step` | The tray |
| `out/gridfinity-tray-6x5x4u-x1.3mf` | It sliced for the X2D (PLA, Textured PEI): about 6h05, 212 g |
| `render/render.py` | The renders here (Blender): `tray.png`, `front.png`, `top.png`, `stack.png`, `underside.png` |

```sh
make trays                                                      # from the repository's root: build and check
OUTDIR="$PWD/out" BIN=gridfinity-tray-6x5x4u ../bins/slice.sh   # from here: time, grams and a project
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
- a diamond lattice in the side and back walls.

We measured that tray from its file and built this one from scratch; none of its geometry is used. Its licence
doesn't allow sharing a remix, and a remix wouldn't have helped anyway: its spots sit 11 mm under the next tray,
room for a 1U bin at most.

![Top view: the layout](render/top.png)

### What's different, and why

- **4U, 32.4 mm tall** (the MakerTray is 23.05), so a 3U bin (25.4 mm) can stand in a socket.
- **The sockets are sunk.** They sit in the right edge column like the MakerTray's spots, inset from the walls, so
  they can't line up with the feet of the tray above. So a 3U bin must end under that tray's bottom. Its seat (the
  socket's floor, kennetek's baseplate profile) is 2.25 mm above the tray's bottom, and its top 0.5 mm under the
  next tray.
- **One merged foot under the sockets.** A floor that low straddles the gaps between feet. So columns 5 and 6, rows 2
  to 5 from the front, share one solid foot, flat underneath, with the Gridfinity profile round its outside. It
  stacks like any foot, but that corner won't drop into a baseplate's sockets.
- **No magnets in the sockets.** A 2.25 mm floor has no room for them, and no back-right corner magnet either. Bins
  sit in the sockets by their own profile.
- **Lighter**, 212 g against the MakerTray's 217 though 9 mm taller:
  - the lattice walls;
  - feet that are 1.2 mm shells, open underneath. Solid feet weigh 22 g more (`HOLLOW_FEET=0`).

![A second tray lifted above the first: the 3U bin stands under it](render/stack.png)

![Low at the front: the cut-down front wall, its chamfers and the scoops](render/front.png)

![From below: the hollow feet, and the merged foot under the sockets](render/underside.png)

### The numbers

| What | Value | Why |
|------|-------|-----|
| Footprint | 6 x 5 cells, 251.5 × 209.5 mm | the MakerTray's; fits the X2D's 256 mm bed |
| Height | 4U: rim 28.0, lip top 32.4 | a 3U bin stands in a socket under the next tray |
| Compartment floors | 6.5 mm | the MakerTray's (6.5 to 7.0); 1.75 mm over the hollow feet |
| Dividers | 11.35 mm: compartments 4.85 deep | the MakerTray's are 4.7 to 5.2 deep |
| Sockets | floor 2.25, top 6.9, in a well 42 × 126 mm | a 3U bin's top 0.5 under the next tray (seated at 28.15) |
| Next tray's seat | 28.15 mm (rim + 0.15) | its feet meet our lip's 0.5 mm top land (STANDARDS.md) |
| Front wall | 15.2 mm, 5 mm deep on top; sides chamfered down to it at 45 degrees | the MakerTray's is 8.7 over its floor |
| Scoops | a quarter round of 8.7 mm from the front wall's top to the floor | into the big bay and the front magnet tray |
| Lattice | 285 diamonds, 4.4 mm across, 6 mm apart, in 3 staggered rows (z 13.35 to 26.5); bars 1.13 mm | under the wall's step to the lip, 10 mm clear of corners and the front chamfer |
| Walls, dividers, frame | 2.0, 3.0, 3.0 mm | |
| Stacking fit | `LIP_FIT` 0.10 a side, along the sides and back | our standard snug lip; the front is cut away |
| Magnets (6 x 2) | 3 under the corner feet; 3 under each magnet tray, from below, 1 mm under its floor | |

The back row keeps the MakerTray's 52:34 widths, in a main area 198.5 mm wide (the MakerTray's is 186.6). The slot
has three low ridges, 0.8 mm tall.

### Checks (`build.py`)

- One valid solid of the right size, which fits the bed.
- The stacking lip probed along the back.
- A 3U bin in each sunk socket: on its floor, touching nothing, its top 0.5 under the next tray.
- **A second tray stacked on top:** resting on the lip, clear of every 3U bin.
- The front wall cut to its height, the side chamfers, and the scoops: solid under their curve, air above it.
- The lattice's bars at least 1 mm.
- Dividers, floors, and every magnet hole in solid plastic.
- A watertight STL.

### Printing

Flat on its feet, no supports, Textured PEI, PLA at our tuned settings (STANDARDS.md). Each hollow foot's ceiling is
a 39 mm bridge, which PLA spans. The lattice's diamonds overhang at 45 degrees. It is big and flat: clean the plate
well, and add a brim if its corners lift.

The magnet-tray magnets go in from below: push each up its hole with a screwdriver until it stops in the ribs, 1 mm
under the tray's floor.

### Results

| Date | Result |
|------|--------|
| 2026-12-02 | First version: sockets one column in, an outer column of dishes, solid walls (260 g). Not printed |
| 2026-12-02 | This version, after a review: the right column, sunk sockets, scoops, the cut-down front, the lattice, hollow feet (212 g). Not printed yet |
