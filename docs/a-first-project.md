# A first project

This walkthrough follows one small part from an idea to a printed piece, through every stage of the plugin: a desk
stand that holds a 22 mm rod upright, the block with a hole in the README's picture. The part, its numbers and the
printer's replies are invented for the example. The commands and the order of the steps are the skills' own.

You talk; Claude does the work and stops to ask you at the points marked **you**. You never need to name a skill: the
headings say which one the request starts.

## 1. Start the project: `maker-project`

> Let's make a stand that holds a 22 mm rod upright on a desk.

Claude starts a folder for it:

```text
rod-stand/
  build.py        the model, from code: parameters at the top, checks at the end
  slice.sh        time and grams per part, and the test plate as a project to print
  bambu_presets.py, project_presets.py   copied from the plugin, so slice.sh runs on its own
  render/         render.py and the PNGs it makes
  out/            generated: STL and STEP per part, the test plate, slices, presets, report.json
  ref/            sources: datasheets, photos, links to models it follows (a download stays in scratch)
  local/          private captures, such as photos of your printer: never published
  README.md
```

It writes the brief into the README: what the stand holds, the sizes that matter, and where each number came from.
Every decision you make goes in with its date.

## 2. Get the numbers: `measure-from-photos`

You don't have calipers, and the rod's product page says "22 mm". That's a spec, not a measurement, so it goes into
`build.py` as a named parameter that says where it came from:

```python
ROD_D = 22.0  # spec: the product page's "22 mm"; not measured. The fit coupon settles it.
```

With calipers, it would say "measured". A number scaled from a photo says "scaled", with its scale; a guess says
"estimate", and why.

## 3. Model it: `freecad-build`, `design-for-fdm`, `fits-and-tolerances`

Claude starts `build.py` from the skill's template: named parameters at the top, one function per part, checks at the
end. The stand is a 70 × 50 × 34 mm block with a vertical hole for the rod.

- **Printability** (`design-for-fdm`): the hole runs vertically, so it prints round; the block sits on its biggest
  face, needs no supports, and has a chamfer on its bottom edge against elephant's foot.
- **The fit** (`fits-and-tolerances`): a slip fit starts at 0.2 mm a side, so the hole is `ROD_D + 2 * FIT`. That's
  a starting value, not an answer: the coupon decides.
- **Checks** that run on every build: one valid solid, the gap per side measured on a section, flat on the bed,
  inside the bed, and the STL one watertight body.

Claude runs it headless and reads the exit code, because a failed check must fail the build:

```sh
PYTHONUNBUFFERED=1 /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build.py; echo "exit $?"
```

```text
PASS  valid, one solid
PASS  fit gap per side 0.200
PASS  flat on the bed: 1 face at z = 0
PASS  fits the bed
PASS  stand.stl watertight, one body
exit 0
```

`out/` now holds `stand.stl`, `stand.step` and `report.json`, and can be deleted and rebuilt at any time.

## 4. Coupons first: `fits-and-tolerances`

Before a print that takes a while, the fit gets a test of its own. Claude adds a coupon to the build: three short
rings cut from the real part's geometry, with the gap at 0.15, 0.20 and 0.25 mm a side, marked with one, two and
three pips, because nobody can read a number off a print. The build lays them out on one test plate and checks that
they fit the bed and don't touch.

The README says what to try: slide the rod into each ring, and which parameter each result changes ("tight in
every ring: `FIT = 0.3`").

## 5. Look at it: `render-and-review`

```sh
blender -b --python-exit-code 1 -P render/render.py -- --preview
```

A fast preview first, then the full renders: the stand from three-quarters above with the rod in it, and a section
through the hole that shows the gap. Claude opens each PNG and checks it before showing you: framing, colours that
read apart, nothing floating, no artefacts. Then it says what each picture shows, and what no picture can prove (the
fit is the coupon's job).

**You** look, and say whether to go on.

## 6. Slice: `bambu-cli-slicing`, `keep-project-settings`, `materials-and-plates`, `ams-and-colour`

Claude flattens the presets for your printer, nozzle and filament with `bambu_presets.py`, once stock and once with
the changes this print needs: the plate you have fitted, a brim for the small coupons, the colour of the spool that's
loaded. Then `slice.sh` slices each part with Bambu Studio's command-line slicer and reads its `result.json`:

```text
test-plate   0.55 h total, 11.8 g
stand        1.90 h total, 41.0 g
```

Those numbers go into the README's print table, copied from the output, never typed. The test plate is also exported
as a project, and `project_presets.py` makes sure Bambu Studio keeps the tuned settings when it opens it.

## 7. Print the coupons: `print-a-plate`

Claude opens the test plate in Bambu Studio, checks that the printer is idle, slices in the app, and previews the Send
dialog. Then it reads the job back:

> Textured PEI plate, 33 min, 11.8 g, white PLA from A1 on the main nozzle. No warnings. Is the bed clear, and shall
> I send it?

**You** check the bed and say yes. Claude Code then shows its own prompt with the same job; **you** approve it. The
send reads the dialog again, compares it with what you agreed to, clicks Send once, and confirms the printer has
started. [Printing safely](printing-safely.md) has every check on the way.

## 8. Watch the first layers: `watch-a-print`

Claude reads the status every minute or two through the start sequence, then takes a snapshot about every minute
until layer 2, and one look each at layers 2, 3 and 4:

> Layer 1 of 140: lines flat and touching, the brim complete and down all the way round. All three rings where the
> plate put them.

If something looked wrong, it would say what, where and how sure it is. Stopping a print is always **your** call, on
the printer or in Bambu Studio.

## 9. Tune and print the part

**You** try the rod in each ring: tight in the one-pip ring, a clean slide in the two-pip ring, loose in the
three-pip ring. So `FIT` stays at 0.20, and its comment records why:

```python
FIT = 0.20  # coupon: the rod slid in with a light push (two pips)
```

Had it changed, Claude would change that one number, rebuild (the checks run again), re-slice, and reprint only the
coupon. Then the stand itself: a new print, so a new read-back, a new go from **you**, and a new approval.

## 10. When a print fails: `fix-a-print`

Say a corner of the stand lifts on layer 3, and **you** stop the print. Claude names the symptom and the layer, then
changes one or two things for reasons it can say: wash the plate, a little more bed heat for the first layer, a brim.
Each change goes into the tuned presets, the slice runs again, a coupon checks the fix before the big part does, and
the README gets a line: what happened, at which layer, and what changed.

## What's left in the folder

- `build.py`, which rebuilds every part and checks it;
- `render/`, the pictures and the script that makes them;
- `slice.sh`, which reruns every time and gram;
- a README that says what was made, from which numbers, what each coupon showed, and how to change it.

Delete `out/`, rerun the build and the slices, and you get the same parts back.
