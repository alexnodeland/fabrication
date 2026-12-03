# A slice.sh to start from

Copy `bambu_presets.py` and `project_presets.py` from the plugin's `scripts/` into the project folder first,
so the project slices on its own:

```sh
cp "${CLAUDE_PLUGIN_ROOT}/scripts/bambu_presets.py" "${CLAUDE_PLUGIN_ROOT}/scripts/project_presets.py" .
```

Then edit the names at the top (`PARTS`, the printer, process and filament, the overrides) and the project
preset names at the bottom. Every path is absolute, every slice runs in its own folder (the cwd trap), and a
failed slice stops the script.

```bash
#!/usr/bin/env bash
# Time and grams for every part, and the test plate as a project to open and print.
#   ./slice.sh                 # LAYER=0.20 ./slice.sh for the finer preset
# Presets are flattened from Bambu Studio's own profiles into out/presets/ (SOURCE.json says which version).
# The CLI writes result.json into its working directory, so each slice runs inside its own out/slice/<name>/.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
BS=/Applications/BambuStudio.app/Contents/MacOS/BambuStudio
LAYER="${LAYER:-0.24}"
PARTS=(base cover clasp) # out/<part>.stl, each sliced alone
MACHINE="Bambu Lab X2D 0.4 nozzle"
PROCESS="${LAYER}mm Standard @BBL X2D"
FILAMENT="Bambu PLA Basic @BBL X2D 0.4 nozzle"
P="$HERE/out/presets"

flatten() { # flatten <dir> [--set ...]
  local dir="$1"
  shift
  python3 -I "$HERE/bambu_presets.py" --machine "$MACHINE" --process "$PROCESS" --filament "$FILAMENT" \
    --out "$P/$dir" "$@" >/dev/null
}
flatten stock
# The plate that is fitted, and the colour loaded in the slot it should feed from (ams-and-colour).
TUNE=(--set process.curr_bed_type="Textured PEI Plate" --set filament.filament_colour=#FFFFFF)
flatten parts "${TUNE[@]}"
flatten plate "${TUNE[@]}" --set process.brim_type=outer_only --set process.brim_width=5

slice() { # slice <name> <presets dir> [slicer options and models...]
  local name="$1" pdir="$P/$2"
  shift 2
  local dir="$HERE/out/slice/$name"
  rm -rf "$dir"
  mkdir -p "$dir"
  (cd "$dir" && "$BS" --debug 1 --slice 0 \
    --load-settings "$pdir/machine.json;$pdir/process.json" --load-filaments "$pdir/filament.json" \
    --outputdir "$dir" "$@" >log.txt 2>&1) || true
  python3 -I - "$dir/result.json" "$name" <<'EOF'
import json, os, sys
path, name = sys.argv[1], sys.argv[2]
if not os.path.exists(path):
    sys.exit("%s: no result.json; see %s" % (name, os.path.join(os.path.dirname(path), "log.txt")))
r = json.load(open(path))
if r["return_code"] != 0:
    sys.exit("%s: %s" % (name, r["error_string"]))
for p in r["sliced_plates"]:
    g = sum(f["total_used_g"] for f in p["filaments"])
    print("%-16s plate %d  %5.2f h  %6.1f g" % (name, p["id"], p["total_predication"] / 3600, g))
if len(r["sliced_plates"]) > 1:
    print("%s: spilled onto %d plates" % (name, len(r["sliced_plates"])))
EOF
}

for part in "${PARTS[@]}"; do
  slice "$part" parts --arrange 1 "$HERE/out/$part.stl"
done

# The test plate: the coupons, laid out by build.py in bed coordinates, as one project to print.
slice test-plate plate --arrange 0 --export-3mf test-plate.3mf "$HERE"/out/test-plate/*.stl
T="$HERE/out/slice/test-plate/test-plate.3mf"
[ -f "$T" ] || {
  echo "test plate: no 3MF written" >&2
  exit 1
}
python3 -I "$HERE/project_presets.py" "$T" \
  --print "$P/stock/process.json" "$P/plate/process.json" \
  --filament "$P/stock/filament.json" "$P/plate/filament.json" \
  --print-name "Project ${LAYER}mm test plate"
cp "$T" "$HERE/out/test-plate.3mf"
```

The times printed are `total_predication`: the G-code's "total estimated time", start sequence included,
which is what the app's Send dialog shows. Add `--filament-name` only once the filament preset has a change
of its own (a colour alone is the project's, not the preset's).
