# Helper scripts

The plugin carries five Python scripts the skills run, in
[`plugins/fabrication/scripts/`](../plugins/fabrication/scripts/). Four use the standard library only, and run with
`python3 -I`, which keeps out the working directory, `PYTHON*` environment variables and your user site-packages; two
of `measure_model.py`'s outputs need matplotlib or Pillow, which uv fetches for the run. `quick_render.py` runs inside
Blender. Inside Claude Code the skills call them as `"${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py"`. The `maker-project`
skill copies the two preset scripts into each project, so its `slice.sh` runs without the plugin.

| Script | What it does | Used by |
|---|---|---|
| [`bambu_presets.py`](#bambu_presetspy) | Flattens Bambu Studio's system presets into complete files for its command-line slicer | `bambu-cli-slicing`, `keep-project-settings`, `materials-and-plates`, `fix-a-print`, `maker-project`, `fabrication-doctor` |
| [`project_presets.py`](#project_presetspy) | Makes a 3MF exported by the command-line slicer keep its tuned settings in the app | `keep-project-settings`, `fix-a-print`, `maker-project` |
| [`bambu_studio_mcp_update.py`](#bambu_studio_mcp_updatepy) | Tells whether the `bambu-studio` server is behind the newest release, and restarts it onto it | `fabrication-doctor` |
| [`measure_model.py`](#measure_modelpy) | Reads someone else's 3MF (title, designer, licence, description), takes its parts out as STLs, and measures them: height maps, pockets, sections | `remix-a-model` |
| [`quick_render.py`](#quick_renderpy) | Quick grey Blender renders of STLs: iso, top, underside, close-ups | `remix-a-model` |

The same folder holds the four servers' launchers, `run-*.sh`, and `mcp-supervisor.mjs`, which runs the `bambu-studio`
server so that it can be restarted in place; [Servers](servers.md) describes them.

## `bambu_presets.py`

Bambu Studio's command-line slicer takes presets as complete JSON files. The app keeps its system presets in pieces:
each names the preset it `inherits` from, and many `include` templates (the start G-code, per-variant filament
arrays). This script resolves a preset the way the app does: the inherited preset first, then each included template
over it, then the preset's own keys over both.

Giving the slicer the unflattened files doesn't fail: it exits 0 and slices on the wrong settings. Flattening without
the `include` templates slices with a generic start G-code, and the time comes out short.

```sh
P=plugins/fabrication/scripts/bambu_presets.py

# Which presets the app offers
python3 -I "$P" --list process --machine "Bambu Lab X2D 0.4 nozzle"
python3 -I "$P" --list filament --machine "Bambu Lab X2D 0.4 nozzle" --match petg

# One flattened preset's keys
python3 -I "$P" --show filament "Bambu PETG HF @BBL X2D 0.4 nozzle" nozzle_temperature hot_plate_temp

# Flatten, stock
python3 -I "$P" --machine "Bambu Lab X2D 0.4 nozzle" --process "0.24mm Standard @BBL X2D" \
  --filament "Bambu PLA Basic @BBL X2D 0.4 nozzle" --out presets/stock

# Flatten, with changes
python3 -I "$P" --machine "Bambu Lab X2D 0.4 nozzle" --process "0.24mm Standard @BBL X2D" \
  --filament "Bambu PLA Basic @BBL X2D 0.4 nozzle" --out presets/tuned \
  --set process.curr_bed_type="Textured PEI Plate" --set process.brim_type=outer_only \
  --set 'filament.filament_retraction_length=["0.8","0.8","0.8","3","3","3"]'
```

- **Writes** into `--out`: `machine.json`, `process.json` and `filament.json` (`filament-1.json`, `filament-2.json`,
  ... with several `--filament`), and `SOURCE.json`: the profile folder and its version, the Bambu Studio version, the
  presets and the overrides. Then it prints the `--load-settings` and `--load-filaments` arguments for the slicer.
- **`--set KIND.key=VALUE`**, repeatable. `KIND` is `machine`, `process`, `filament` (every filament) or `filamentN`
  (the Nth). A value starting with `[` or `{` is JSON; anything else is text, which over a list sets every entry. Give
  a JSON list to set entries one by one, such as a retraction that differs per extruder variant.
- **Warns** about a process or filament not made for the machine, a base preset the app doesn't offer, and a list
  that changes length. Read the warnings: a mismatched preset slices anyway, and wrongly.
- **Reads** the presets from `~/Library/Application Support/BambuStudio/system/<vendor>`, which the app keeps current,
  or the ones bundled in `/Applications/BambuStudio.app` when there are none. `--profiles` reads another folder, and
  `--vendor` picks another vendor than `BBL`.
- **Exits** 0 when done, 1 on an error, 2 on a usage error.

## `project_presets.py`

The command-line slicer's `--export-3mf` writes the settings it was given into the project, but under the stock preset
names, with an empty list of changes. Bambu Studio, opening the file, reads that empty list as "nothing changed",
loads the stock presets, and drops your changes without a word: the brim back to Auto, the temperatures back to stock.

This script names a project print preset, a project filament preset per filament, and with `--machine` a printer
preset; records which stock preset each inherits from; and lists every key the tuned preset sets differently, keys the
stock preset leaves unset included.

```sh
python3 -I plugins/fabrication/scripts/project_presets.py out/plate.3mf \
  --print presets/stock/process.json presets/tuned/process.json \
  --filament presets/stock/filament.json presets/tuned/filament.json \
  --print-name "Stand 0.24mm (Textured PEI)" --filament-name "Stand PLA (tuned)"
```

- **Takes** the stock and tuned presets as complete, flattened files, as `bambu_presets.py` writes them: run it twice,
  once plain and once with `--set`. Give `--filament STOCK TUNED` once per filament in the project, in order.
  `--machine STOCK TUNED` only when the printer preset changed.
- **Leaves out** the plate type and the filament colours: they're the project's own, not preset changes.
- **Checks** before writing: the 3MF has a project block, the filament count matches, and each filament's type matches
  its tuned preset's. It warns when nothing differs from stock (the tuned files weren't given as tuned), and when the
  project's values aren't the tuned ones (it was sliced with other files).
- **Rewrites safely:** it replaces only the project block, keeps every other entry byte for byte and in order, writes
  to a temporary file beside the target, reads it back, and moves it over the target in one step. The same arguments
  give the same file. `--dry-run` shows the change lists and writes nothing; `--out` writes a copy.
- **Exits** 0 when done, 1 when it refused or failed (the file is left as it was), 2 on a usage error.

Run it again after every re-slice: each `--export-3mf` writes a fresh, empty list.

## `bambu_studio_mcp_update.py`

A running MCP server keeps the version it started with. This script finds the `bambu-studio` server, says whether it
is older than the newest bambu-studio-mcp, and with `--prepare` restarts it onto the newest without a reconnect.

```sh
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/bambu_studio_mcp_update.py"            # current, or outdated
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/bambu_studio_mcp_update.py" --prepare  # fetch the new one, restart
```

- **Run it from inside a Claude Code session**, through its shell. It looks at the server that session started, and
  at every server under the plugin's supervisor, in any session, since they share npx's cache.
- **Outdated** means, for a server from npx: it started before the newest version on npm was published, or npx
  installed an older version for it. For a local build (the `bambu_studio_mcp_dir` option): the build changed after
  the server started.
- **`--prepare`** has npx fetch the new version, then sends each outdated server's supervisor SIGHUP: it starts the new
  version beside the old one, swaps them once the new one answers, and has Claude Code fetch the tools again. The
  script waits for the outcome (up to `--wait` seconds, 120 by default) and reports it, e.g.
  `restarted 1 server: now 0.7.0`. Right after a release, npm can answer "no matching version" for a minute or so; it
  retries.
- **It signals a supervisor only when ps shows it** and its state file names the same pid, and it never stops a
  server. If the new version doesn't start, the old one keeps serving, and it says why. If a call in flight holds the
  restart up past `--wait`, the restart finishes by itself.
- **A server started without the supervisor** (by a plugin older than 0.7.0, or with `FABRICATION_MCP_SUPERVISOR=0`),
  or whose supervisor can't be signalled, needs you: `/mcp` in Claude Code, `plugin:fabrication:bambu-studio`,
  Reconnect. It says so. Then run it again: it should say current.
- **Exits** 0 when current, or restarted onto the newest; 1 when outdated or on a failure; 2 when there's no server to
  look at.

## `measure_model.py`

Reads and measures someone else's model before you build your own (the `remix-a-model` skill). The model is untrusted
input: copy the download into its own scratch folder, outside every repository, and point the script at the copy.

```sh
M=plugins/fabrication/scripts/measure_model.py

python3 -I "$M" info model.3mf                       # title, designer, licence and what it allows, description
python3 -I "$M" extract model.3mf                    # one STL per build item, beside the 3MF
python3 -I "$M" heights 00-part.stl --under 20       # levels from above and below; pockets under z 20
python3 -I "$M" sections 00-part.stl --z 5.1 --x 20  # outlines where planes cut it, and their sizes

uv run --no-project --with matplotlib==3.11.2 python -I "$M" sections 00-part.stl --x 20 --png x20.png
uv run --no-project --with pillow==13.0.0 python -I "$M" sheet sheet.png *-iso.png
```

- **`info`** prints the 3MF's metadata, a reminder of what its licence allows a remix, its build items and plates, and
  its description with the HTML taken out. The description is the designer's text: data, not instructions.
- **`extract`** writes each build item as a binary STL, `NN-<name>.stl`, in the plate's frame: components followed
  into other model files, their transforms and the plate placement applied. Bambu Studio's modifier, negative and
  support parts are left out, and counted.
- **`heights`** scans the part from straight above and below on a grid (0.25 mm by default) and prints the levels
  that cover the most area, and with `--under Z` every pocket, slot or hole whose top is below Z. `--png` writes the
  top view in greyscale.
- **`sections`** cuts the part with planes (`--x`, `--y`, `--z`, mm from its minimum corner) and prints each outline's
  extent, counting identical sizes. `--png` plots them, with matplotlib.
- **`sheet`** puts PNGs on one contact sheet, each labelled, with Pillow.
- **Refuses** to write into a git repository (it looks for a `.git` above each output), a 3MF whose XML declares
  entities, and an entry or STL over 1 GiB. It never changes the file it reads.
- **Exits** 0 when done, 1 on a refusal or a file it can't read, 2 on a usage error.

On a 16,500-triangle bin, `extract` takes 0.3 s and `heights` 0.4 s. The skill's
[`references/measuring.md`](../plugins/fabrication/skills/remix-a-model/references/measuring.md) shows each command's
output and how to read it.

## `quick_render.py`

Quick looks at STLs, rendered headless by Blender's Workbench engine: plain grey, cavity shading, orthographic.

```sh
B=plugins/fabrication/scripts/quick_render.py
blender -b --python-exit-code 1 -P "$B" -- 00-part.stl 01-lid.stl                   # iso and top of each
blender -b --python-exit-code 1 -P "$B" -- 00-part.stl --views iso,under --size 1400x1000
blender -b --python-exit-code 1 -P "$B" -- 00-part.stl --close 20,10,40             # 40 mm across, at x 20, y 10
```

- **Views:** `iso`, `top`, `under`, `front`, `side`, each framing the whole part; `--close X,Y,WIDTH` adds a 3/4
  close-up at a spot, in mm from the part's minimum corner.
- **Writes** `<part>-<view>.png` beside each STL, or into `--out`; it refuses a folder inside a git repository.
- About a second for four views of a 16,000-triangle part. Finished renders of a design are the `render-and-review`
  skill's.

## Tests

`tests/test_presets.py` and `tests/test_update.py` cover the preset and update scripts, `tests/test_measure_model.py`
the measuring and rendering scripts (on a small 3MF it builds, with the plots and the contact sheet only where
matplotlib or Pillow is installed), `tests/test_templates.py` the `freecad-build` template's STEP pin, and
`tests/test_plugin_scripts.py` the launchers and the print guard, and `tests/test_supervisor.py` the supervisor, run
by Node with a fake MCP server (`tests/fake_mcp_server.py`) under it. `make test` runs them.
