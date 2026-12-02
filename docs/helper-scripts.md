# Helper scripts

The plugin carries three Python scripts the skills run, in
[`plugins/fabrication/scripts/`](../plugins/fabrication/scripts/). Each uses the standard library only, and runs with
`python3 -I`, which keeps out the working directory, `PYTHON*` environment variables and your user site-packages.
Inside Claude Code the skills call them as `"${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py"`. The `maker-project` skill copies the two preset scripts
into each project, so its `slice.sh` runs without the plugin.

| Script | What it does | Used by |
|---|---|---|
| [`bambu_presets.py`](#bambu_presetspy) | Flattens Bambu Studio's system presets into complete files for its command-line slicer | `bambu-cli-slicing`, `keep-project-settings`, `materials-and-plates`, `fix-a-print`, `maker-project`, `fabrication-doctor` |
| [`project_presets.py`](#project_presetspy) | Makes a 3MF exported by the command-line slicer keep its tuned settings in the app | `keep-project-settings`, `fix-a-print`, `maker-project` |
| [`bambu_studio_mcp_update.py`](#bambu_studio_mcp_updatepy) | Tells whether this session's `bambu-studio` server is behind the newest release | `fabrication-doctor` |

The same folder holds the four servers' launchers, `run-*.sh`; [Servers](servers.md) describes them.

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

A running MCP server keeps the version it started with. This script finds the `bambu-studio` server that this Claude
Code session started, and says whether it is older than the newest bambu-studio-mcp.

```sh
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/bambu_studio_mcp_update.py"            # current, or outdated
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/bambu_studio_mcp_update.py" --prepare  # and have npx fetch the new one
```

- **Run it from inside a Claude Code session**, through its shell: it looks only at the server that session's
  `claude` process started.
- **Outdated** means, for a server from npx: it started before the newest version on npm was published, or npx
  installed an older version for it. For a local build (the `bambu_studio_mcp_dir` option): the build changed after
  the server started.
- **`--prepare`** has npx fetch the new version first, so the restart starts it at once. Right after a release, npm can
  answer "no matching version" for a minute or so; it retries.
- **It never restarts the server.** Only you can: `/mcp` in Claude Code, `plugin:fabrication:bambu-studio`,
  Reconnect. Then run it again: it should say current.
- **Exits** 0 when current, 1 when outdated or on a failure, 2 when there's no server to look at.

## Tests

`tests/test_presets.py` and `tests/test_update.py` cover these scripts, and `tests/test_plugin_scripts.py` the
launchers and the print guard. `make test` runs them.
