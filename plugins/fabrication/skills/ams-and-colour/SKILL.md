---
name: ams-and-colour
description: Get each project filament onto the right AMS slot on a Bambu Lab printer, by setting the project's filament colours to what is loaded and checking the Send dialog's mapping. Use when someone says "print it in white", "use the PETG", "which slot will it use", "it picked the wrong spool", or before any send with an AMS.
---

# AMS slots and colours

## How Bambu Studio picks a slot

When it opens the Send print job dialog, Bambu Studio maps each filament in the project to an AMS slot by
type and colour: the slot of the same type whose colour is nearest the project's. It does not know what you
meant. The project's colour is all it has.

Real case, 2026-12-01: a CLI-sliced project carried Bambu green, `#00AE42`, and the app mapped it to the
marble PLA in A3. With the project colour set to white, `#FFFFFF`, it picked the white PLA in A2.

## Steps

1. **Find out what is loaded.** Call `bambu_status` and look at its screenshot: the Device tab's AMS panel
   shows each slot's material and colour swatch. The parsed status has no AMS fields, so read the picture,
   and ask the person when a swatch is ambiguous (white and natural, two greys). Never rely on a remembered
   layout: spools move.
2. **Decide the slot for each filament,** and say it: "white PLA from A2".
3. **Set the project's colour to the loaded colour.** Use the same hex for the same colour every time:
   `#FFFFFF` for white, `#000000` for black. When two loaded colours are close, pick a hex clearly nearer the
   one you want, and check the result in step 6.
   - CLI projects: `--set filament.filament_colour=#FFFFFF` when flattening (`bambu-cli-slicing`), or
     `filament2.filament_colour=...` for one filament of several. `filament_colour` is a list.
   - Projects opened in the app: the person clicks the filament's colour swatch in Prepare.
4. **Match the type too.** A PLA preset for a PLA slot, PETG for PETG. If no slot holds the project's type,
   don't send: look at what the dialog mapped it to, and load the right spool or change the project.
5. **Several colours:** one project filament per colour, each with its own colour. With the CLI, give each
   object its filament with `--load-filament-ids "1,2"`.
6. **Check the mapping in the Send dialog before every send.** `bambu_preview` returns `dialog.filaments`,
   one per filament: `{nozzle: "main" | "auxiliary", material: "PLA", slot: "A2"}`. Read it back to the
   person in words: "PLA from A2 on the main nozzle".
7. **Lock it in.** Pass what you expect to `bambu_send`: `expect: {slots: ["A2"], materials: ["PLA"]}`.
   Send refuses when the dialog shows anything else (`print-a-plate`).

## When the mapping is wrong

The tool never clicks the mapping. Either:

- close the dialog (`bambu_cancel`), fix the project colour, re-slice, and preview again; or
- ask the person to change the slot in the dialog by hand, then run `bambu_preview` again. A send against the
  old preview refuses, because the dialog changed.

## Traps

- **A remembered AMS is stale.** On 2026-12-01 the X2D's AMS held PLA in A1 to A3 and PETG in A4. Read it
  again before each print.
- **Two slots of the same colour and type:** the app picks one. Say which you expect and put it in `expect`.
- **Ext** in the dialog is the external spool holder, not the AMS.
- **Two nozzles (X2D, H2D):** the dialog lists filaments under "Main Nozzle" and "Auxiliary Nozzle". On the X2D
  the auxiliary nozzle can't reach x < 20.5 mm, so a part placed there can't use its filament.
- **Auto-refill** on the Device tab may switch to another slot of the same filament when a spool runs out.
  Check the spool has enough for the job's grams.
- **Default colours.** A filament preset has no colour of its own, so the CLI writes a default. Always set one.
