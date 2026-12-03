# Symptoms, causes and settings

Preset keys are Bambu Studio's, as `bambu_presets.py --set` takes them (`process.` or `filament.`). Change
one or two at a time, and reprint a coupon.

| Symptom | Likely causes, most likely first | Settings and actions |
|---------|----------------------------------|----------------------|
| First layer doesn't stick, lines drag | Oily plate; bed too cool; first layer too fast; wrong plate type in the slice | Wash the plate with dish soap; `filament.textured_plate_temp(_initial_layer)` +5-10 °C; `process.initial_layer_speed` 30; `process.curr_bed_type` = the fitted plate |
| Small parts pop off mid-print | Too little contact area; oily plate | `process.brim_type=outer_only`, `process.brim_width=5`; wash the plate |
| Strings between parts | Wet filament; nozzle too hot; short retraction; many islands | Dry; `filament.nozzle_temperature` -10 °C; `filament.filament_retraction_length` 0.4 → 0.8 (JSON list); fewer, closer parts |
| Blobs and zits on walls | Seam placement; wet filament | `process.seam_position` (aligned or back); dry |
| Corners lift (warping) | Shrinkage of long, flat parts; drafts; cool bed; ABS/ASA without a warm chamber | Brim; round corners in the design; bed +5 °C; close the door |
| Bottom edge flares (elephant's foot) | First layer squashed; hot bed | `process.elefant_foot_compensation` 0.15 → 0.25; bottom chamfer in the design |
| Gaps, thin or missing lines | Clog; tangled or empty spool; wet filament; flow above the filament's limit | Look at the spool path; dry; slow down; check `filament_max_volumetric_speed` |
| Rough, scraped top surface | Over-extrusion; too little top cooling | `filament.filament_flow_ratio` -0.02; check the fan |
| Sagging overhangs and bridges | Overhang past ~45-50°; too little cooling | Support (`process.enable_support=1`), or redesign the overhang (`design-for-fdm`) |
| Spaghetti | Something came loose earlier | Find the first failure (adhesion, a curled corner, a knocked part) and fix that |
| Layer shift | A collision with a curled edge; a loose belt | Fix the curl; ask the person to check the printer |
| Holes too small, pegs too big | Normal FDM shrink and squash | Design clearance in (`fits-and-tolerances`), from a coupon |

## Plate care (Textured PEI)

- Wash with dish soap and warm water when parts stop sticking, then rinse and dry with clean paper.
- Handle it by its edges. Fingerprints on the print area are the most common adhesion failure.
- IPA is for dust between washes; it moves oil around rather than lifting it.
- Let the plate cool before taking PLA parts off: they release by themselves. Flex the plate gently.
