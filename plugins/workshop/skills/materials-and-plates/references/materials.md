# Material numbers from Bambu's own presets

Read from the X2D 0.4 nozzle system presets, flattened with `bambu_presets.py` (profiles version 02.09.00.89,
Bambu Studio 02.09.02.62, 2026-12-01). Other printers' presets differ a little; read yours:

```sh
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/bambu_presets.py" --show filament "Bambu PETG HF @BBL X2D 0.4 nozzle" \
  nozzle_temperature nozzle_temperature_initial_layer textured_plate_temp hot_plate_temp cool_plate_temp
```

## Temperatures (°C)

| Preset | Nozzle | First layer | Range | Cool | Textured PEI | Engineering | High Temp | Supertack | Chamber |
|--------|--------|-------------|-------|------|--------------|-------------|-----------|-----------|---------|
| Bambu PLA Basic | 220 | 220 | 190-240 | 35 | 55 | 55 | 55 | 40 | - |
| Bambu PLA Matte | 220 | 220 | 190-240 | 35 | 55 | 55 | 55 | 40 | - |
| Bambu PETG HF | 245 | 230 | 230-270 | 0 | 70 | 70 | 70 | 60 | - |
| Bambu PETG Basic | 250 | 245 | 230-270 | 0 | 70 | 70 | 70 | 60 | - |
| Bambu TPU 95A HF | 230 | 230 | 200-250 | 30 | 35 | 35 | 35 | 0 | - |
| Bambu TPU for AMS | 230 | 230 | 220-240 | 30 | 35 | 35 | 35 | 0 | - |
| Bambu ABS | 270 | 260 | 240-280 | 0 | 90 | 90 | 90 | 0 | 65 |
| Bambu ASA | 270 | 270 | 240-280 | 0 | 100 | 100 | 100 | 0 | 65 |

- The bed columns are the filament keys `cool_plate_temp`, `textured_plate_temp`, `eng_plate_temp`,
  `hot_plate_temp`, `supertack_plate_temp` (each with an `_initial_layer` twin). The slicer uses the one for
  the process's `curr_bed_type`.
- **0 means Bambu doesn't support the filament on that plate.** Don't print it there.
- Chamber is `chamber_temperatures`; 0 or "-" means no chamber heating asked for.

## Cooling, flow, retraction

| Preset | Part fan (min-max %) | No fan, first layers | Max flow (mm³/s) | Retraction (mm, direct drive) | Density (g/cm³) |
|--------|----------------------|----------------------|------------------|-------------------------------|-----------------|
| Bambu PLA Basic | 100-100 | 1 | 21 | 0.4 | 1.26 |
| Bambu PLA Matte | 100-100 | 1 | 22 | 0.4 | 1.32 |
| Bambu PETG HF | 30-60 | 3 | 21 | 0.4 | 1.28 |
| Bambu PETG Basic | 30-60 | 3 | 15 | 0.4 | 1.25 |
| Bambu TPU 95A HF | 100-100 | 1 | 12 | 0.8 | 1.22 |
| Bambu TPU for AMS | 20-40 | 1 | 18 | 0.2 | 1.26 |
| Bambu ABS | 10-60 | 3 | 16 | 0.4 | 1.04 |
| Bambu ASA | 10-35 | 3 | 18 | 0.4 | 1.05 |

Retraction is `filament_retraction_length`, whose six entries are the extruder variants (direct drive
standard, high flow, E3D high flow, then the Bowden three). "nil" means the printer's own value.

## Drying (the presets' `filament_dev_*` keys)

| Preset | AMS drying | In-printer drying (bed temp, hours) | Softening | Heat distortion |
|--------|------------|-------------------------------------|-----------|-----------------|
| PLA Basic, PLA Matte | 45 °C, 12 h | 70 °C, 12 h | 50 °C | 45 °C |
| PETG HF, PETG Basic | 65 °C, 12 h | 80 °C, 12 h | 60 °C | 75 °C |
| TPU 95A HF, TPU for AMS | 65 °C, 12 h | 90 °C, 16 h | 50 °C | 45 °C |
| ABS, ASA | 65 °C, 12 h | 90 °C, 12 h | 80 / 85 °C | 90 / 100 °C |

The column meanings are read from the key names (`filament_dev_ams_drying_temperature`,
`filament_dev_chamber_drying_bed_temperature`, `filament_dev_drying_softening_temperature`,
`filament_dev_ams_drying_heat_distortion_temperature`); Bambu doesn't document them in the presets.
