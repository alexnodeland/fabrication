# Trays

![The 6x5x4U tray with a 3U and a 1U bin in its sockets](render/tray.png)

## 6x5x4U project tray

A stackable organiser tray, 251.5 × 209.5 × 32.4 mm (a 6x5 Gridfinity bin, 4U), whose three Gridfinity sockets take
bins up to 3U **and still let the next tray stack on top**.

| File | What it is |
|------|------------|
| `build.py` | The tray, built headless by FreeCAD with its checks |
| `out/gridfinity-tray-6x5x4u.stl` / `.step` | The tray |
| `out/gridfinity-tray-6x5x4u-x1.3mf` | It sliced for the X2D (PLA, Textured PEI): about 6h15, 260 g |
| `render/render.py` | The renders here (Blender): `tray.png`, `stack.png`, `top.png` |

```sh
make trays                                               # from the repository's root: build and check
OUTDIR="$PWD/out" BIN=gridfinity-tray-6x5x4u ../bins/slice.sh   # from here: time, grams and a project
/Applications/Blender.app/Contents/MacOS/Blender -b -P render/render.py -- --preview
```

### Where it comes from

The layout follows the Rugged Ultimate MakerTray (MakerWorld 1356496): a back row of a large compartment, four small
ones and a medium one; a long slot for screwdrivers and pens; a big bay; Gridfinity spots and magnetic dishes down
the right. We measured that tray from its file and built this one from scratch; none of its geometry is used. Its
licence doesn't allow sharing a remix, and a remix wouldn't have helped anyway: its spots sit 11 mm under the next
tray, room for a 1U bin at most.

![Top view: the layout](render/top.png)

### What's different, and why

- **4U, 32.4 mm tall** (the MakerTray is 23.05). A 3U bin is 25.4 mm tall; for it to stand in a socket and still
  let a tray stack on top, the tray has to be about that tall above the socket's floor.
- **Real Gridfinity sockets on the tray's own grid**, kennetek's baseplate profile, so a bin seats exactly where a
  foot of the tray above will be. A 3U bin's top sits **0.3 mm under the tray's lip**: the tray above rests on the
  tray, and its foot over the socket hangs in the bin's lip without touching it.
- **The sockets are one column in from the right edge, in the middle three rows.** On the grid, a bin in an edge
  cell takes the whole cell, which leaves no room for the tray's wall; that is why the MakerTray's spots sit off its
  grid, and why they can't take tall bins under a stacked tray. The right edge column holds the dishes and a long
  tray instead.
- **Plain walls**, 2 mm, instead of the MakerTray's perforated rim.

![A second tray lifted above the first: the 3U bin stands under it](render/stack.png)

### The numbers

| What | Value | Why |
|------|-------|-----|
| Footprint | 6 x 5 cells, 251.5 × 209.5 mm | the MakerTray's; fits the X2D's 256 mm bed |
| Height | 4U: rim 28.0, lip top 32.4 | a 3U bin (25.4) stands in a socket under the next tray |
| Compartment floors | 6.5 mm | the MakerTray's (6.5 to 7.0); 1.75 mm over the gaps between feet |
| Dividers and deck | 11.35 mm: compartments 4.85 deep | the MakerTray's are 4.7 to 5.2 deep; the deck is the sockets' top |
| Socket floor (a bin's seat) | 6.7 mm | the lip top less a 3U bin (25.4) less 0.3 |
| Next tray's seat | 28.15 mm (rim + 0.15) | its feet meet our lip's 0.5 mm top land (STANDARDS.md) |
| Walls, dividers, frame | 2.0, 3.0, 3.0 mm | |
| Stacking fit | `LIP_FIT` 0.10 a side | our standard snug lip |
| Magnets (6 x 2) | 4 under the corner feet; 4 in each socket's floor, from above; 3 under each dish, from below | |

The 2x2 small compartments and the large and medium ones keep the MakerTray's 52:34 widths; the slot has two rounded
ridges, so screwdrivers and pens lie in three channels.

### Checks (`build.py`)

One valid solid of the right size that fits the bed; the stacking lip probed at four heights; a 3U bin seated in each
socket, on its floor, touching nothing, its top 0.3 under the lip; **a second tray stacked on top: resting on the lip,
clear of every 3U bin**; walls, floor and dividers; every magnet hole inside a foot; a watertight STL.

### Printing

Flat on its feet, no supports, Textured PEI, PLA at our tuned settings (STANDARDS.md). It is big and flat: clean the
plate well, and add a brim if its corners lift.

**Magnets in the sockets** go in from above, so they face the bins' foot magnets: before pressing one in, hold it
over a bin's magnet and put in the face that pulls. The dish magnets go in from below: push each up its hole with a
screwdriver until it stops in the ribs, 1 mm under the dish's floor.

A 3U bin with our snug lip may hold on to the foot of the tray above and lift with it; the socket magnets keep it
down.

### Results

| Date | Result |
|------|--------|
| 2026-12-02 | Designed and checked; not printed yet |
