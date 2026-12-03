---
name: materials-and-plates
description: Pick and set the build plate type, bed and nozzle temperatures, and filament (PLA, PETG, TPU, ABS/ASA) for a Bambu Lab print, and decide when to dry filament. Use when someone asks "what temperature", "which plate", "PLA or PETG", "can I print TPU", "is my filament wet", or before slicing anything not in plain PLA on a known plate.
---

# Materials and plates

## The plate

Bambu Studio names five plate types. The process key `curr_bed_type` picks one, and each filament preset has a
bed temperature for each:

| `curr_bed_type` | What it is | Filament key |
|-----------------|------------|--------------|
| `Cool Plate` | Smooth, low-temperature PLA plate | `cool_plate_temp` |
| `Engineering Plate` | Smooth, for engineering filaments | `eng_plate_temp` |
| `High Temp Plate` | Smooth PEI | `hot_plate_temp` |
| `Textured PEI Plate` | Textured PEI, the usual default | `textured_plate_temp` |
| `Supertack Plate` | Very grippy, low temperature | `supertack_plate_temp` |

Each has an `_initial_layer` twin for the first layer.

**Slice for the plate that is actually fitted.** Ask the person, or look at the plate in a `bambu_snapshot`.

- The X2D's machine preset names no default plate. The CLI then uses the Cool Plate, and PLA gets a 35 °C
  bed. Set `--set process.curr_bed_type="Textured PEI Plate"` when flattening (`bambu-cli-slicing`).
- The Send dialog names the plate the job was sliced for. Check it, and pass `expect: {plate: "Textured"}`
  to `bambu_send` (`print-a-plate`).
- A bed value of 0 means Bambu doesn't support that filament on that plate: PETG, ABS and ASA on the Cool Plate.

## PLA on Textured PEI

- Stock: 55 °C, first layer too.
- After the 2026-12-01 PCIe test plate lost its first layer: 60 °C, with 65 °C for the first layer, on a
  freshly washed plate. That fixed it (`fix-a-print`).
- The Cool Plate defaults to 35 °C for PLA.

## The materials

Numbers are from Bambu's own X2D presets; the full tables are in `references/materials.md`. Read your printer's
with `bambu_presets.py --show filament "<preset>" <keys>`.

- **PLA** (nozzle 220 °C, Textured PEI 55 °C, fan 100 %). Easy, stiff, accurate. Softens from about 50 °C: not
  for a hot car or near a heater. The default for brackets, boxes, coupons and fit tests.
- **PETG** (HF: 245 °C, first layer 230; Basic: 250/245; bed 70 °C; fan 30-60 %). Tougher, less brittle,
  better with heat and outdoors. Strings more than PLA (`fix-a-print`). Not on the Cool Plate.
- **TPU** (230 °C, bed 35 °C, max flow 12 mm³/s for 95A HF). Flexible: gaskets, feet, bumpers. Slow. Bambu
  makes "TPU for AMS" to feed through the AMS; feed softer TPU from the external spool.
- **ABS and ASA** (270 °C, bed 90/100 °C, chamber 65 °C). Heat-resistant; ASA also takes sun. They warp, so
  close the door, keep the enclosure warm, and use a brim on long parts. They give off fumes: ventilate or
  filter. Not on the Cool Plate.
- **CF and GF blends** wear brass nozzles. Check the preset's `required_nozzle_HRC` against the fitted nozzle.

## Nozzle size

- 0.4 mm is the default.
- 0.2 mm for fine detail (small text, small pieces), at several times the time. Slice both to compare.
- 0.6 mm is faster on big, thick parts, but only if the walls fit its lines. The PCIe box's 1.2 mm walls
  don't, so it was slower on 0.6 than on 0.4.
- Filament, process and machine presets are per nozzle size. Keep all three matched: `bambu_presets.py` warns
  on a mismatch.

## Drying

Wet filament pops and hisses at the nozzle, strings, prints rough and weak, and PLA turns brittle on the spool.

- The presets' AMS drying settings: PLA 45 °C for 12 h; PETG, TPU, ABS and ASA 65 °C for 12 h.
- Dry PETG and TPU before any print that matters. Dry PLA when it strings or pops.
- The AMS lowers its drying temperature while a print runs. Dry before the print, or allow longer.
- Store spools sealed with desiccant. A spool left out for weeks in a humid room needs drying.

## Before slicing, settle

1. The plate fitted, by name.
2. The material and its preset, matching the slot it will feed from (`ams-and-colour`).
3. The nozzle size fitted.
4. Whether the spool is dry enough, and has enough for the job's grams.
