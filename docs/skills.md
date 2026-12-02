# Skills

The plugin has 18 skills, in four stages. A skill is a page of instructions Claude Code loads when the work calls for
it: you don't need to name one. Each starts when its description matches what you ask, and you can start one by name
too, as `/fabrication:<skill>`.

Each skill is a `SKILL.md` of at most 200 lines, with longer material in its `references/` and starting code in its
`templates/`. Paths below are inside the skill's folder, under
[`plugins/fabrication/skills/`](../plugins/fabrication/skills/). Many numbers in them come from real prints on one
printer, a Bambu Lab X2D, and say so: on another printer, take them as starting points.

| Stage | Skills |
|---|---|
| [Design](#design) | `measure-from-photos`, `freecad-build`, `remix-a-model`, `design-for-fdm`, `fits-and-tolerances`, `mechanisms`, `boxes-and-enclosures`, `gridfinity`, `render-and-review` |
| [Slice](#slice) | `bambu-cli-slicing`, `keep-project-settings`, `ams-and-colour`, `materials-and-plates` |
| [Print](#print) | `print-a-plate`, `watch-a-print`, `fix-a-print` |
| [Run](#run) | `maker-project`, `fabrication-doctor` |

## Design

### `measure-from-photos`

Gets an object's dimensions without calipers: scales product photos by one known length, reads other people's open
models, takes numbers from spec drawings, and marks every number measured, scaled or estimated.

- **Starts when** someone has no calipers, asks to measure from a photo or a product page, wants "a holder for X", or
  gives only rough sizes ("about 5 inches").
- **Produces** named parameters with their source in a comment, a README table of the estimates, and the coupon
  that tests each one.
- **Uses** `templates/silhouette.py` (an object's outline in millimetres, from a photo on a light background; it
  needs Pillow), and `references/worked-examples.md`.

### `freecad-build`

Models a part as one parametric FreeCAD script, `build.py`, run headless by `freecadcmd`.

- **Starts when** someone asks to model, design or CAD a part, write or fix a `build.py`, export STL or STEP, add a
  geometry check, or when a FreeCAD build passes when it shouldn't.
- **Produces** `build.py` with every dimension a named parameter; STL and STEP per part in its print pose, each STEP
  with its export time pinned so a rebuild of an unchanged part changes nothing; `out/report.json` with every check,
  deleted when a build starts; meshes for the renders; exit 0 only when every check passes, 1 on a failed check, 2 on
  an error.
- **Uses** FreeCAD's `freecadcmd`; `templates/build.py` (a holder with a pocket, a notch, a chamfered foot, a fit
  coupon and 12 checks); `references/checks.md` (including a raster test of whether a disc fits through a gap, and
  checks proven to fail) and `references/traps.md`. The `freecad` server, when FreeCAD is open, for a quick look at
  the result.

### `remix-a-model`

Starts a design from someone else's 3MF or STL. It copies the download to a scratch folder, reads its licence, takes
its parts out, looks at them and measures them, then builds your own: from scratch, taking ideas and layout but no
geometry, for anything shared; or as an exact copy for a private remix, proven solid for solid, then changed.

- **Starts when** someone says "remix this", "make one like this", "modify this model", "make this bigger", "add a
  lid to this", hands over a `.3mf` or `.stl`, or links a model page.
- **Produces** the licence written into the project's README and every measured source credited in its NOTICE;
  measurements, STLs and renders of the source in scratch, never in the project; a `build.py` sized from standards
  and the real contents, or, for a private copy, one with the source's version and the changed one, a check that the
  copy matches the source, and region checks that what should stay did.
- **Uses** the plugin's `measure_model.py` (licence, parts, height maps, pockets, sections) and `quick_render.py`
  (quick Blender renders), `templates/probe_3mf.py` (distinct vertex values, for an exact copy), FreeCAD through
  `freecad-build`, `references/measuring.md` and `references/rebuild-and-prove.md`.

### `design-for-fdm`

Printability rules for FDM parts: overhangs, gussets, teardrop holes, short bridges, orientation, walls in whole line
widths, elephant's-foot chamfers, no supports, fitting the bed, and time and material from the slicer.

- **Starts when** a part is being designed or reviewed for printing, or someone asks "will this print", "does it need
  supports", "which way up", "make it lighter" or "how long will it take".
- **Produces** a part that prints without supports, with one flat face on the bed, walls in whole lines and chamfered
  bottom edges, and its time and grams from a slice.
- **Uses** `references/printability-checks.md` (an overhang finder and teardrop holes for the build), and the
  `bambu-cli-slicing` skill for the numbers.

### `fits-and-tolerances`

Chooses clearances for parts that mate (press, friction, slip, free, print-in-place), allows for holes printing
small, and tests every critical fit on a small coupon printed with the same settings before the big print.

- **Starts when** parts must fit together or around hardware, someone says "too tight", "too loose", "won't go in",
  "wobbles" or "what clearance", or before a print that takes hours.
- **Produces** starting clearances as named parameters, coupons cut from the real part and laid out on one test
  plate, written instructions for what to try with each, and the parameter each result changes.
- **Uses** `references/fit-table.md`, and the section checks in `freecad-build`.

### `mechanisms`

Printed parts that move or flex: clasps and latches, snap fits, pin and print-in-place hinges, detents, living hinges,
magnet catches.

- **Starts when** a lid should latch, clip, snap, hinge, click or fold, or a clasp is too stiff, too weak or won't stay
  shut.
- **Produces** exact motion checks in the build (the click, the stop, the swing, where it parks), force and strain
  estimates labelled as estimates, and a coupon of the whole mechanism with the parameter to turn for each feel.
- **Uses** `templates/clasp_math.py` (a clasp's travel, spring and strain, in plain Python), `references/lunchbox-clasp.md` and
  `references/snap-fits-and-hinges.md`.

### `boxes-and-enclosures`

Boxes, cases and enclosures: lids over a lip that sit on a step flush with the outside, friction fits, finger notches,
clasps or magnets, sized from the real contents.

- **Starts when** someone wants a box, case, lid, cover, tray, organizer or enclosure, or wants to close up an open
  tray.
- **Produces** dummies of the contents checked in every pose, a margins table, a lid whose gap is measured on a
  section, and a plan of the plates.
- **Uses** `references/lid-on-a-step.md`.

### `gridfinity`

Gridfinity bins and baseplates to the standard: the 42 mm pitch, the 7 mm height unit, and the foot and stacking-lip
profiles, with pockets shaped to the contents, optional magnet and screw holes, a snug stacking fit, and keys that
close compartments under a stacked bin.

- **Starts when** someone mentions Gridfinity, a bin, a baseplate or a "2x1" or "3U" holder, or wants a holder for a
  drawer.
- **Produces** a bin envelope checked against the standard's profile, pockets cut to the contents, stack heights
  from the lip's land, a stacking check that rod-tests the openings over every divider, and a coupon of whatever
  grips.
- **Uses** `references/profiles.md` and `references/bin-envelope.md`.

### `render-and-review`

Renders a design headless with Blender: a three-quarter view, an open or exploded view, and sections through a
mechanism, in plain materials and colours that people with red-green colour blindness can tell apart. Then looks at
every image before showing it.

- **Starts when** someone wants to see a design, asks for renders, pictures or a section view, or before a design
  goes to someone for approval.
- **Produces** `render/render.py` and its PNGs, each one checked for framing, washed-out colours, floating parts and
  artefacts, with a line on what each shows and what it can't prove.
- **Uses** Blender (`blender -b --python-exit-code 1 -P render/render.py`); the `blender` server to look up Blender's
  Python API and check a mesh before a long render; `references/render-recipe.md`. The `freecad` server's view for a
  quick look, and the `cadcraft` server for a dimensioned 2D drawing.

## Slice

### `bambu-cli-slicing`

Slices STLs with Bambu Studio's command-line slicer for print time and grams, or builds a one-plate project (`.3mf`)
to open and print.

- **Starts when** someone asks how long a print will take, how many grams, to slice something, to put parts on one
  plate, whether it fits the bed, or writes a `slice.sh`.
- **Produces** flattened presets with a `SOURCE.json` beside them, time and grams per plate from `result.json`, and a
  plate laid out and checked in the build.
- **Uses** Bambu Studio's binary as a slicer, and `bambu_presets.py`.

### `keep-project-settings`

Makes a 3MF exported by the command-line slicer keep its tuned settings when Bambu Studio opens it, instead of going
back to stock presets without a word.

- **Starts when** a slice was exported with `--export-3mf`, or someone says Bambu Studio dropped their settings, the
  brim is back to Auto, the temperatures reset, or the app's time doesn't match the CLI's.
- **Produces** the same 3MF with named project presets and the list of keys each one changes.
- **Uses** `project_presets.py` and `bambu_presets.py`.

### `ams-and-colour`

Gets each filament in a project onto the right AMS slot, by setting the project's colours to what is loaded and
checking the Send dialog's mapping.

- **Starts when** someone says "print it in white", "use the PETG", "which slot will it use" or "it picked the wrong
  spool", and before any send with an AMS.
- **Produces** project colours that match the loaded spools, and the slots and materials to expect in the send.
- **Uses** the `bambu-studio` server (`bambu_status` to see the AMS, `bambu_preview` for the mapping,
  `bambu_cancel`), and `bambu_presets.py` to set a colour.

### `materials-and-plates`

Picks and sets the build plate type, the bed and nozzle temperatures and the filament (PLA, PETG, TPU, ABS and ASA),
and says when to dry filament.

- **Starts when** someone asks what temperature, which plate, PLA or PETG, whether they can print TPU, or whether
  their filament is wet, and before slicing anything that isn't plain PLA on a known plate.
- **Produces** the plate and temperatures as preset overrides, and the plate to expect in the send.
- **Uses** `bambu_presets.py` (`--show` and `--set`), `bambu_snapshot` to look at the fitted plate, and
  `references/materials.md`.

## Print

### `print-a-plate`

Prints a plate through Bambu Studio with the `bambu-studio` server: open, slice, preview, read it back, the person's
go, send, confirm it started.

- **Starts when** someone says "print this", "send it to the printer", "start the print", or hands over a `.3mf` to
  print.
- **Produces** a started print, after a read-back of the whole job and the person's yes to this print and that the
  bed is clear. Then the printer's state, layer count and finish time.
- **Uses** the `bambu-studio` server: `bambu_doctor`, `bambu_instances`, `bambu_open`, `bambu_status`, `bambu_slice`,
  `bambu_preview`, `bambu_send`, `bambu_cancel` and `bambu_close`. [Printing safely](printing-safely.md) has the whole procedure.

### `watch-a-print`

Watches a running print's start and first layers through the printer's camera and status, and reports what good or
bad looks like, so the person can decide whether to stop it.

- **Starts when** a print has just started, or someone asks how the print is going, whether the first layer is OK, or
  whether it's stringing.
- **Produces** plain reports: what it sees, on which layer, and how sure it is. Stopping is always the person's call.
- **Uses** `bambu_status` and `bambu_snapshot`.

### `fix-a-print`

Diagnoses and fixes a failed or ugly print: a first layer that won't stick, stringing, warping, elephant's foot,
spaghetti, with concrete Bambu Studio settings and plate care.

- **Starts when** someone says it didn't stick, it's stringing, the corners lifted, the bottom flares out, it turned
  into spaghetti, or the print failed or was stopped.
- **Produces** one or two changes with a reason each, put into the tuned presets, a re-slice, a coupon to reprint,
  and a line in the project's README.
- **Uses** `references/symptoms.md`, `bambu_presets.py --set` and `project_presets.py`.

## Run

### `maker-project`

Starts a new project as a plain folder that rebuilds from code, coupons first, with every decision and measured
number written down.

- **Starts when** someone says "let's make a ...", "new print project", "design me a holder, box or bracket", "remix
  this model", or work on a part has no folder yet.
- **Produces** a folder with `build.py`, `slice.sh`, `render/`, `out/` (generated), `ref/` (sources), `local/`
  (private captures, never shared) and a `README.md` with its sections laid out.
- **Uses** `references/slice-sh.md`, and copies `bambu_presets.py` and `project_presets.py` into the project so
  `slice.sh` runs on its own.

### `fabrication-doctor`

Checks that the setup works: Bambu Studio and its permissions, the four servers, FreeCAD, Blender and its add-on, the
plugin's options, and MCP servers registered twice.

- **Starts when** someone says "check my setup", "why doesn't the printer tool work", "the freecad tools are
  missing", "set up the fabrication plugin", or when a fabrication tool fails to connect.
- **Produces** a table of check, result and fix, and the one thing to do first. Every check is read-only.
- **Uses** `bambu_doctor`, `bambu_studio_mcp_update.py`, `bambu_presets.py --list`, `freecadcmd`, `blender`,
  `cadcraft-cli --version`, `lsof` for the add-ons' ports, and the names (never the values) of the MCP servers in
  your own Claude Code config.

## How they hand off

The skills name each other where the work moves on: a measurement feeds a build, a build feeds renders and slices,
coupons come before the big print, a failed print goes to `fix-a-print` and back. [A first project](a-first-project.md)
follows one part through all of it.
