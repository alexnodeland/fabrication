---
name: design-for-fdm
description: "Printability rules for FDM parts: overhangs of at most 45 degrees, gussets under protrusions, teardrop horizontal holes, short bridges, orientation for strength and for the face on the bed, walls in whole line widths, elephant's-foot chamfers, no supports, fitting the 256 mm X2D bed, and time and material from the slicer. Use when designing or reviewing a part for printing, or when someone asks 'will this print', 'does it need supports', 'which way up', 'make it lighter' or 'how long will it take'."
---

# Design for FDM

Design every part to print as it comes off the build: no supports, the right face on the bed, strong where it bends.
The numbers below are for a 0.4 mm nozzle on a Bambu Lab X2D unless they say otherwise.

## Overhangs: 45° or steeper, or a gusset

- **No downward face flatter than 45° from vertical.** Chamfer the underside of a ledge, or add a 45° gusset under it.
- **Gussets under protrusions.** pcie-box's cover prints roof-down, so its hinge knuckles hang off a wall in print.
  Each has a 45° gusset on the side that faces the bed in print, and the cover needs no supports.
- **Turn the feature so it stands on the bed.** The pcie-box base's ears for the catch pin stand on the bed, and print
  unsupported.
- **Use hardware where a printed feature would face down.** pcie-box uses a 5 mm dowel pin as the clasp's catch: a
  printed hook would face down and print badly.
- **Thin lips need their own support:** kennetek's Gridfinity adds a 45° support under the stacking lip when the wall
  is thinner than the lip.
- Check it in the build: `overhangs()` in `references/printability-checks.md` lists every face past 45°.

## Holes

- **A hole along Z prints round.** Orient holes vertically where the fit matters (the pcie-box clasp prints on its
  side, so its hinge hole is vertical).
- **A horizontal hole prints small:** its crown is a flat overhang and sags. Either size it up for the droop (pcie-box:
  5.1 mm for a 5 mm press-fit dowel, the coupon decides) or make it a teardrop with a 45° roof
  (`teardrop_x()` in the reference). Rule of thumb: teardrop anything that isn't a precise fit.
- The X2D preset doesn't correct holes (`xy_hole_compensation` 0), so a hole prints as drawn, minus the error.

## Bridges

A flat ceiling over a gap prints as a bridge. Keep it short and anchored at both ends; past a short span the strands
sag. Sealing a pocket at a print pause is a bridge too (xiangqi seals magnets and steel discs this way, still
unprinted). When in doubt, put the span in the coupon.

**Never hollow a part from the plate side.** A pocket open to the bed leaves a ceiling over air and less of the
first layer on the plate. Real case, 2026-12-03: a 6x5 Gridfinity tray's feet were shells open underneath, to save
10 % of its filament. Each foot's ceiling was a 39 mm bridge that sagged into strings, and the plate held the feet
only by rings 1.2 mm wide. In the build, check that the part's bottom is whole on the plate (a 0.1 mm slab at z 0,
intersected with the solid, against the footprint) and that no flat face facing down above the plate is wider than
about 8 mm (rasterise each one and erode it until it's empty: the widest circle that fits). A 6.5 mm magnet hole's
ceiling prints fine.

## Orientation

1. **Strength:** layers are the weak direction. Let a part bend along its layers, never peel them apart. The pcie-box
   clasp prints on its side, so its bowed plate flexes within each layer.
2. **The bed face:** the biggest flat face goes down. The pcie-box cover prints roof-down; a check holds that it has
   exactly one face on the bed, covering at least 90 % of its footprint.
3. **The show face:** the face against the bed comes out flat and smooth. xiangqi's board prints face down, so its
   thickness slack sits on the hidden side.
4. **Pose in code:** build parts assembled, turn them with `print_pose` only at export (`freecad-build`).

## Walls, floors and fine detail

- **Walls in whole lines.** The X2D 0.24 mm Standard preset lays 0.42 mm outer and 0.45 mm inner lines. pcie-box:
  cover walls 1.2 (3 lines), lip 1.6 (4 lines). A wall between line counts leaves a gap or a zig-zag of gap fill.
- **Floors and roofs in whole layers:** 1.0 mm is 5 layers at 0.2; 1.2 mm is 6. The preset itself uses 4 top and 3
  bottom shell layers.
- **Fine features by nozzle** (xiangqi's rules, `RULES` in its glyph builder): 0.4 nozzle, strokes ≥ 0.5 mm and gaps
  ≥ 0.3; 0.2 nozzle, strokes ≥ 0.28 and gaps ≥ 0.18.
- **A bigger nozzle isn't always faster.** A 0.6 nozzle is slower on the pcie-box: its 1.2 mm walls don't fit 0.6 lines.

## Elephant's foot

The first layer squashes out. The preset compensates 0.15 mm (`elefant_foot_compensation`); a chamfer does the rest.

- Chamfer the bottom outside edge: 0.5 mm on the pcie-box base, 0.8 mm on every outer edge of the xiangqi case.
- Chamfer any edge on the bed that mates with another part, or the flare blocks the fit.
- Add lead-in chamfers where parts slide together (pcie-box: 0.5 mm on the lip's top and the cover's rim).
- A flared first layer on a finished print is a slicer and plate problem too: the `fix-a-print` skill.

## Lighter and faster

- Thin what carries no load: pcie-box cover walls and roof to 1.2, floor to 1.0.
- Web solid blocks: its tray rails became 3.2 mm webs with 45° flares (`RAIL_WEB`; stiffness goes with the web's
  width cubed), stopped at 140 mm, and lost their end wall.
- Coarser layers: 0.24 instead of 0.20 saved 0.7 h.
- Not by hollowing from the plate side: see Bridges. Lighten walls (a lattice through them) and tops instead.
- Together: 463 g and 8.4 h down to 345 g and 6.0 h. Know when to stop: a smaller box would have saved only 28 g more.

## Fit the bed, plan the plates

- The X2D bed is **256 × 256 mm** (its preset). Check every posed part's bounding box in the build.
- Count plates before printing and lead with that number. The pcie-box base and cover each fill the bed, so they
  can't share; the test pieces share one plate, laid out by the build.
- Print the coupons at the same layer height and settings as the parts, or they test something else.

## Time and material: from the slicer, never guessed

Solid volume × density is only an upper bound: infill is sparse (15 % grid in the preset), and walls dominate a thin
part. Slice the real STLs with the `bambu-cli-slicing` skill and read time and grams from its `result.json`. Quote those,
per part and per plate.

## Done when

- `overhangs()` is empty, or every face it lists is an accepted, commented bridge.
- Each part has one flat face on the bed and fits it.
- Walls are whole lines; bottom edges are chamfered.
- Time and grams come from a slice. Then `fits-and-tolerances` for the coupons.
