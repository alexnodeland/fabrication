---
name: gridfinity
description: "Design Gridfinity bins, trays and baseplates to the standard (42 mm pitch, 7 mm height unit, the foot and stacking-lip profiles from kennetek/gridfinity-rebuilt-openscad), with pockets shaped to the contents, a snug stacking fit, press-fit magnets, keys that close compartments under a stacked bin, and checks that the profiles and fits are right. Use when someone mentions Gridfinity, a bin, a baseplate, a 2x1 or 3U holder, stacking bins, or wants a tool or part holder for a drawer or gridded tray."
---

# Gridfinity bins and baseplates

A Gridfinity bin is a standard envelope (feet, body, stacking lip) with pockets cut into it. Get the envelope exactly
to the standard and check it, then shape the pockets to the contents.

## The standard numbers

| What | Value |
|------|-------|
| Grid pitch | 42 mm |
| Bin outline | `n × 42 − 0.5` (a 0.5 mm gap between bins): 1 cell 41.5, 2 × 1 is 83.5 × 41.5 |
| Outside corner radius | 3.75 |
| Height unit | 7 mm. An `NU`-unit bin's rim is `NU × 7` above the feet's bottom (3U: 21.0); the lip sits on top |
| Foot, per cell, going up | 0.8 chamfer at 45°, 1.8 vertical, 2.15 chamfer at 45°: 4.75 tall, bottom outline 35.6 |
| Stacking lip, going up from the rim | 0.7 chamfer (inset 2.6 to 1.9), 1.8 vertical, 1.9 chamfer: 4.4 tall |
| A 2 × 1 × 3U bin overall | 83.5 × 41.5 × 25.4 |

Those are checked by the gridfinity-x2d build. Baseplates and screw holes come from kennetek's source only (below);
the magnet hole has been printed and confirmed. All of it, with sources: `references/profiles.md`.

## Build a bin

1. Make the envelope: a loft of four inset outlines per foot, the body from 4.75 to the rim, and the lip ring with its
   inner profile cut by a loft. Code: `references/bin-envelope.md`.
2. **Stop the lip's knife edge at a 0.5 mm flat land** (`LIP_LAND`) so it prints; kennetek fillets it r 0.6 instead.
   The land raises whatever stacks on it: a stacked part's feet meet the land's inner edge first and sit at
   **rim + 0.15**, not rim − 0.35 as on a knife edge. Every stack height uses
   `STACK_Z = RIM_Z + 4.4 − 4.75 + LIP_LAND`.
3. **Choose the stacking fit** (`LIP_FIT`): the gap, each side, between a stacked bin's feet and the lip's straight
   band. The standard's 0.25 is loose. For a snug stack, move only the band in, to inset `2.15 − LIP_FIT`; **the feet
   never change**, so every bin still fits any baseplate. 0.10 stacked snugly in print; 0.05 was chosen next for a
   snugger feel and is provisional until a pair is stacked.
4. Cut the pockets from the envelope as tool solids, one function per pocket, shaped to the contents.
5. **Keep the pockets inside the lip's opening:** nothing may poke outside inset 2.6 at the rim (`LIP_IN`). Just
   under the rim, the pocket's wall steps in at 45° to that opening, so the rim is the narrowest place: lay out slots
   for tall contents (boards standing on edge) in the opening at the rim, not at the floor.
6. Watch the gap between feet: a pocket that crosses from one foot to the next keeps its floor above 4.75
   (gridfinity-x2d's sock pockets start at 6.0); inside one foot a pocket can go down to 1.2.
7. Add finger scoops where things must be lifted out: a capsule (a cylinder with spherical ends) cut beside the part.

## Compartments under a stacked bin leak: keys

A stacked bin's underside isn't flat. Between its feet run channels along every grid line, **6.4 mm wide and 4.75
deep**, so a divider that reaches the rim doesn't close two compartments under a stacked bin: on a bin two cells
deep, a channel crosses every divider, and small parts cross over when the stack is carried or tipped.

- **Key each divider into the channel:** where a channel crosses a divider (or a shelf's edge), raise the divider
  into it, 0.3 clear of the stacked bin's feet (horizontally; 0.21 square to their 45° faces), narrowing at 45° as the
  feet do, so it prints without support.
- **Prove it with a stack:** put a real envelope of the same size at `STACK_Z` and check that no opening over a
  divider passes a rod thinner than the smallest part (2 mm for resistors, whose bodies are 2.5). Build without the
  keys (`KEYS=0`) and watch that check fail. Code: `references/bin-envelope.md`.
- Keyed resistor bins were built and checked in FreeCAD on 2026-12-02, not yet printed: print one stacked pair before
  trusting the clearance.

## Magnets and screws

- **Magnet holes:** Ø6.5 × 2.4 deep for 6 × 2 mm magnets (the magnet plus two 0.2 layers), with **8 crush ribs to
  Ø5.9** for a press fit. Confirmed on printed bins (2026-12-02): the magnets press in from below and hold. Too tight
  or loose: change the ribs' inner diameter (5.95 to 6.0 looser, 5.8 tighter). Gridfinity Refined's Ø5.86 × 1.9 is
  the other press fit.
- **Screw holes:** Ø3 for M3 (kennetek).
- **Where:** 13 mm from a cell's centre each way (26 mm apart), 4.8 mm in from the foot's bottom outline. Four per
  cell is kennetek's; four per bin, at its outer corners, holds plenty and saves magnets on long bins.
- Press every magnet in the same way up (take them from one end of one stack), so every bin pulls the same way on a
  magnetic baseplate.
- Leave them out unless asked: gridfinity-x2d's hotend bin is plain-based, per the brief.

## Baseplates (kennetek)

- The socket's profile is 0.7 / 1.8 / 2.15 (4.65 tall), going up and out to the 42 mm grid; the plate is at least 5 mm
  tall, so 0.35 mm of clearance sits under a bin's feet.
- Outside corner radius 4 (diameter 8); the socket's inner corner radius 1.15.
- A bin's foot sits 0.25 mm a side off the socket along the vertical segment.
- Variants: thin, weighted, skeletonized, screw-together (kennetek's default). Magnets optional.
- A full baseplate for a drawer usually exceeds the 256 mm bed: split it into tiles that fit, along grid lines.

## Big parts, and parts printed upside down

- **Keep the feet solid.** Hollow feet (each a 1.2 mm shell, open below) saved about 10 % of a 6x5 tray's filament,
  and printed badly (2026-12-03): each foot's ceiling was a 39 mm bridge that sagged into strings, and only thin
  rings held the first layer to the plate. Never hollow a part from the plate side (`design-for-fdm`, Bridges).
- **Feet under every cell** (a fully Gridfinity underside) mean nothing can sink below the floor: a tray whose sockets
  had to take 3U bins and still let the next tray stack grew taller (36.9 mm) instead.
- **A part printed upside down:** a pin board prints plate-down, so its slots print as clean gaps from the first
  layer. Its magnet bosses must then be full columns from the foot to the plate: a boss that stops part way is a
  ceiling over air. (Designed and sliced that way on 2026-12-02; not yet printed.)

## Checks (in the build)

- The envelope is valid, one solid, and its bounding box is exactly `BIN_X × BIN_Y × (RIM_Z + 4.4)`.
- **The lip profile, probed:** the inner outline's inset is 2.25 at rim + 0.35; `2.15 − LIP_FIT` at rim + 1.5 and
  just under the straight band's top, at rim + `4.3 − (2.15 − LIP_FIT)` (2.4 at the standard fit, 2.2 at 0.05); and
  0.9 at rim + 3.5; within 0.02 mm. A fixed probe at + 2.4 misses the band at a snug fit. **Probe the lip zone
  only:** a short line from just outside the wall to `LIP_IN + 1`, at mid-length. A slice across the whole finished
  part hits dividers, keys and pockets.
- **Stacked:** a bin of the same size at `STACK_Z` touches nothing but the lip; with dividers, the rod test above.
- Each content dummy seats with zero interference and lifts straight out (in every orientation it can go in).
- Contents stay inside `LIP_IN`, and their tops stay under the lip's top. If they stand above the rim, another bin
  can't stack while this one is loaded: say so (the hotends stand at 23.0, 2 mm above the 21 mm rim).
- Walls to the outside at least 1.2 mm (to the skin below the rim); walls between pockets at least 1.6.
- Each magnet gripped by all its ribs, with at least 2 mm of floor over it.
- Every STL one watertight body.

## Print

Flat on its feet, no supports: every cavity opens upward and the feet are 45° chamfers. PLA or PETG, 0.2 mm layers,
3 walls, 15 % infill (gridfinity-x2d's notes). Print a coupon of each pocket first: gridfinity-x2d cuts one hotend
pocket down to its axis height and one sock pocket 8 mm deep, and puts both on one plate (`fits-and-tolerances`).

## Sizing the pockets: contents first

- Size from the contents, measured with a ruler where you can (`measure-from-photos` where you can't), and mark
  every number measured or estimated, in the build and the README. Breadboards measured 12.5 mm thick with their
  backing; a jumper's plugs measured 12.7 mm each.
- **Coupon only what grips:** a pinch, a press fit, a slot that holds leads. A bin that is merely roomy needs none:
  if it comes out loose, it still works.
- Keep clearances generous where looseness costs nothing (gridfinity-x2d: 1.2 mm a side around a photo-scaled
  heatsink, 1.0 around soft silicone), and lay the contents out the way they're used (labels up, head to tail, a
  scoop beside each).

Build mechanics: `freecad-build`. Renders of the loaded and empty bin: `render-and-review`.
