---
name: fix-a-print
description: Diagnose and fix a failed or ugly FDM print - first layer not sticking, stringing, warping, elephant's foot, spaghetti - with concrete Bambu Studio settings and plate care. Use when someone says "it didn't stick", "it's stringing", "the corners lifted", "the bottom flares out", "it turned into spaghetti", "the print failed", or after a print was stopped.
---

# Fix a print

## How to go about it

1. Name the symptom from a snapshot or the person's words, and which layer it started on.
2. Change one or two things, each for a reason you can say. Not ten at once.
3. Put each change in the tuned presets (`bambu_presets.py --set`), re-slice, and run `project_presets.py`
   so the app keeps it (`bambu-cli-slicing`, `keep-project-settings`).
4. Reprint a coupon or the test plate, not the big part.
5. Write what changed and what happened in the project README (`maker-project`).

The full symptom table, with the preset keys, is in `references/symptoms.md`.

## First layer doesn't stick

1. **Wash the plate.** Textured PEI: dish soap and warm water, rinse well, dry with a clean paper towel. Hold
   it by the edges from then on: skin oil on the surface is the usual cause. Wiping with IPA between washes
   is fine for dust, but it spreads oil around rather than removing it. When parts stop sticking, wash.
2. **Bed temperature.** PLA on Textured PEI: 55 °C stock. Our tuned setting is 65 °C throughout
   (`textured_plate_temp`, `textured_plate_temp_initial_layer`); the 2026-12-01 test plate that first fixed adhesion
   ran 60 °C with 65 for the first layer (below).
3. **Slow the first layer.** `initial_layer_speed` 50 → 30 mm/s, `initial_layer_infill_speed` 105 → 60.
4. **Brim.** `brim_type=outer_only`, `brim_width=5`, for small footprints, tall parts and coupons. Keep the
   brim off the bed edge (`bambu-cli-slicing`, plate layout).
5. **Check the plate type** in the slice matches the plate fitted (`materials-and-plates`). The wrong plate
   type changes the bed temperature.
6. **Check the plate itself:** seated flat on its pins, no old plastic left on it, not scratched through.

## Stringing

1. **Dry the filament.** Wet filament strings whatever else you change (`materials-and-plates`).
2. **Lower the nozzle temperature.** PLA 220 → 210 °C, first layer 215 (`nozzle_temperature`,
   `nozzle_temperature_initial_layer`). Stay inside the preset's range (190-240 for Bambu PLA Basic).
3. **More retraction.** 0.4 → 0.8 mm on the direct-drive variants. It is a per-variant list, so set it as
   JSON: `--set 'filament.filament_retraction_length=["0.8","0.8","0.8","3","3","3"]'`.
4. **Fewer separate islands.** Every gap the nozzle crosses on every layer can string. Put fewer, larger
   parts on a plate, close together in one group, or print small parts on their own plate.

## Warping (corners lift)

- Brim, and round the part's sharp outside corners in the design (`design-for-fdm`).
- Bed a little hotter; keep drafts off it. Close the door, and for ABS and ASA keep the chamber warm.
- Long, flat, thin parts warp most: thicken, rib, or split them.

## Elephant's foot (the bottom layers flare out)

- The first layer is squashed and wider. A hotter bed and first layer make it worse.
- `elefant_foot_compensation` (0.15 mm in the X2D process) shrinks the first layer; raise it to 0.2-0.25
  for parts that must fit.
- Better: chamfer the bottom edge 0.4-0.6 mm in the design, where a fit depends on it (`fits-and-tolerances`).

## Spaghetti

Something came loose and the printer is extruding into air. It is the result, not the cause.

- The person stops it (`watch-a-print`). Then find what came loose, and when: a first layer that didn't
  stick, a corner that curled into the nozzle, a tall thin part knocked over, an overhang with no support.
- Fix that cause, then reprint. A reprint with nothing changed fails the same way.

## Real case: the PCIe box test plate, 2026-12-01

It stringed between the parts and lost its first layer, so it was stopped a few layers in. A washed plate
plus these changes fixed it:

```sh
--set process.curr_bed_type="Textured PEI Plate" \
--set process.initial_layer_speed=30 --set process.initial_layer_infill_speed=60 \
--set process.brim_type=outer_only --set process.brim_width=5 \
--set filament.nozzle_temperature=210 --set filament.nozzle_temperature_initial_layer=215 \
--set filament.textured_plate_temp=60 --set filament.textured_plate_temp_initial_layer=65 \
--set 'filament.filament_retraction_length=["0.8","0.8","0.8","3","3","3"]'
```

The plate went from 1.4 h and 57 g to 1.5 h and 58 g: the brim and the slower first layer.
