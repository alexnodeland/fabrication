---
name: gridfinity
description: "Design Gridfinity bins and baseplates to the standard (42 mm pitch, 7 mm height unit, the foot and stacking-lip profiles from kennetek/gridfinity-rebuilt-openscad), with pockets shaped to the contents, optional magnet and screw holes, and checks that the profiles and fits are right. Use when someone mentions Gridfinity, a bin, a baseplate, a 2x1 or 3U holder, or wants a tool or part holder for a drawer or gridded tray."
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

Those are checked by the gridfinity-x2d build. Baseplates, magnet and screw holes come from kennetek's source only
(below). All of it, with sources: `references/profiles.md`.

## Build a bin

1. Make the envelope: a loft of four inset outlines per foot, the body from 4.75 to the rim, and the lip ring with its
   inner profile cut by a loft. Code: `references/bin-envelope.md`.
2. **Stop the lip's knife edge at a 0.5 mm flat land** (`LIP_LAND`) so it prints; kennetek fillets it r 0.6 instead.
3. Cut the pockets from the envelope as tool solids, one function per pocket, shaped to the contents.
4. Keep the pockets inside the lip's opening: nothing may poke outside inset 2.6 at the rim (`LIP_IN`).
5. Watch the gap between feet: a pocket that crosses from one foot to the next keeps its floor above 4.75
   (gridfinity-x2d's sock pockets start at 6.0); inside one foot a pocket can go down to 1.2.
6. Add finger scoops where things must be lifted out: a capsule (a cylinder with spherical ends) cut beside the part.

## Magnets and screws (kennetek)

- **Magnet holes:** Ø6.5 × 2.4 deep for 6 × 2 mm magnets (the magnet plus two 0.2 layers). Press-fit versions: 8 crush
  ribs to Ø5.9, or Gridfinity Refined's Ø5.86 × 1.9.
- **Screw holes:** Ø3 for M3.
- **Where:** four per cell, 13 mm from the cell's centre each way (26 mm apart), 4.8 mm in from the foot's bottom
  outline.
- Leave them out unless asked: gridfinity-x2d's hotend bin is plain-based, per the brief.

## Baseplates (kennetek)

- The socket's profile is 0.7 / 1.8 / 2.15 (4.65 tall), going up and out to the 42 mm grid; the plate is at least 5 mm
  tall, so 0.35 mm of clearance sits under a bin's feet.
- Outside corner radius 4 (diameter 8); the socket's inner corner radius 1.15.
- A bin's foot sits 0.25 mm a side off the socket along the vertical segment.
- Variants: thin, weighted, skeletonized, screw-together (kennetek's default). Magnets optional.
- A full baseplate for a drawer usually exceeds the 256 mm bed: split it into tiles that fit, along grid lines.

## Checks (in the build)

- The envelope is valid, one solid, and its bounding box is exactly `BIN_X × BIN_Y × (RIM_Z + 4.4)`.
- **The lip profile, probed:** the inner outline's inset at rim + 0.35, + 1.5, + 2.4 and + 3.5 is 2.25, 1.9, 1.9 and
  0.9, within 0.02 mm.
- Each content dummy seats with zero interference and lifts straight out (in every orientation it can go in).
- Contents stay inside `LIP_IN`, and their tops stay under the lip's top. If they stand above the rim, another bin
  can't stack while this one is loaded: say so (the hotends stand at 23.0, 2 mm above the 21 mm rim).
- Walls to the outside at least 1.2 mm (to the skin below the rim); walls between pockets at least 1.6.
- Every STL one watertight body.

## Print

Flat on its feet, no supports: every cavity opens upward and the feet are 45° chamfers. PLA or PETG, 0.2 mm layers,
3 walls, 15 % infill (gridfinity-x2d's notes). Print a coupon of each pocket first: gridfinity-x2d cuts one hotend
pocket down to its axis height and one sock pocket 8 mm deep, and puts both on one plate (`fits-and-tolerances`).

## Sizing the pockets

The contents' sizes are usually the hard part: `measure-from-photos`. Keep clearances generous where looseness costs
nothing (gridfinity-x2d: 1.2 mm a side around a photo-scaled heatsink, 1.0 around soft silicone), and lay the contents
out the way they're used (labels up, head to tail, a scoop beside each).

Build mechanics: `freecad-build`. Renders of the loaded and empty bin: `render-and-review`.
