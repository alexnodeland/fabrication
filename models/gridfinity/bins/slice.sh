#!/usr/bin/env bash
# Time and grams for a bin, and a plate of COUNT of them as a Bambu Studio project to open and print.
#   ./slice.sh                          # 1x1x3U with magnet holes, one bin, black
#   BIN=gridfinity-bin-2x1x3u COUNT=2 COLOUR='#FFFFFF' ./slice.sh
#   BIN='gridfinity-bin-1x1x1u-mag gridfinity-bin-1x1x2u-mag' COUNT=2 NAME=gridfinity-bins-1u-2u-mag-x4 ./slice.sh
# BIN may name several bins: COUNT of each go on the one plate, and NAME names the project.
# Build the STL first (build.py). Presets are flattened from Bambu Studio's own profiles by bambu_presets.py
# (from the fabrication plugin); the tuning comes from a 2026-12-01 test plate: PLA 210 C (215
# first layer), retraction 0.8 mm, first layer 30 mm/s, the bed at 65 C throughout, textured PEI plate.
# Gridfinity's notes: 0.20 mm layers, 3 walls, 15 % infill. COLOUR picks the AMS slot (black is A1).
# The CLI writes result.json into its working directory, so each slice runs inside its own out/slice/<name>/.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
TOOLS="$HERE/../../../plugins/fabrication/scripts" # the plugin's preset flattener and project fixer
BS=/Applications/BambuStudio.app/Contents/MacOS/BambuStudio
BIN="${BIN:-gridfinity-bin-1x1x3u-mag}"
COUNT="${COUNT:-1}"
LAYER="${LAYER:-0.20}"
COLOUR="${COLOUR:-#000000}"
MACHINE="Bambu Lab X2D 0.4 nozzle"
PROCESS="${LAYER}mm Standard @BBL X2D"
FILAMENT="Bambu PLA Basic @BBL X2D 0.4 nozzle"
OUTDIR="${OUTDIR:-$HERE/out}" # where the STLs are and the project goes (trays/ uses this script too)
P="$HERE/out/presets"
MODELS=()
for b in $BIN; do
  STL="$OUTDIR/$b.stl"
  [ -f "$STL" ] || {
    echo "no $STL: run build.py first" >&2
    exit 1
  }
  for _ in $(seq "$COUNT"); do MODELS+=("$STL"); done
done

flatten() { # flatten <dir> [--set ...]
  local dir="$1"
  shift
  python3 -I "$TOOLS/bambu_presets.py" --machine "$MACHINE" --process "$PROCESS" --filament "$FILAMENT" \
    --out "$P/$dir" "$@" >/dev/null
}
flatten stock
flatten tuned \
  --set process.curr_bed_type="Textured PEI Plate" \
  --set process.initial_layer_speed=30 \
  --set process.initial_layer_infill_speed=60 \
  --set process.brim_type=no_brim \
  --set process.wall_loops=3 \
  --set filament.filament_colour="$COLOUR" \
  --set filament.nozzle_temperature=210 \
  --set filament.nozzle_temperature_initial_layer=215 \
  --set filament.textured_plate_temp=65 \
  --set filament.textured_plate_temp_initial_layer=65 \
  --set 'filament.filament_retraction_length=["0.8","0.8","0.8","3","3","3"]'

NAME="${NAME:-${BIN// /+}-x$COUNT}"
DIR="$OUTDIR/slice/$NAME"
rm -rf "$DIR"
mkdir -p "$DIR"
(cd "$DIR" && "$BS" --debug 1 --slice 0 \
  --load-settings "$P/tuned/machine.json;$P/tuned/process.json" --load-filaments "$P/tuned/filament.json" \
  --outputdir "$DIR" --arrange 1 --export-3mf "$NAME.3mf" "${MODELS[@]}" >log.txt 2>&1) || true
python3 -I - "$DIR/result.json" "$NAME" <<'EOF'
import json, os, sys
path, name = sys.argv[1], sys.argv[2]
if not os.path.exists(path):
    sys.exit("%s: no result.json; see %s" % (name, os.path.join(os.path.dirname(path), "log.txt")))
r = json.load(open(path))
if r["return_code"] != 0:
    sys.exit("%s: %s" % (name, r["error_string"]))
for p in r["sliced_plates"]:
    g = sum(f["total_used_g"] for f in p["filaments"])
    print("%-28s plate %d  %5.2f h  %6.1f g" % (name, p["id"], p["total_predication"] / 3600, g))
if len(r["sliced_plates"]) > 1:
    sys.exit("%s: spilled onto %d plates" % (name, len(r["sliced_plates"])))
EOF
T="$DIR/$NAME.3mf"
[ -f "$T" ] || {
  echo "$NAME: no 3MF written" >&2
  exit 1
}
# Keep the tuned settings when Bambu Studio opens the project (keep-project-settings).
python3 -I "$TOOLS/project_presets.py" "$T" \
  --print "$P/stock/process.json" "$P/tuned/process.json" \
  --filament "$P/stock/filament.json" "$P/tuned/filament.json" \
  --print-name "Gridfinity ${LAYER}mm (Textured PEI)" \
  --filament-name "Gridfinity PLA Basic (tuned)" >/dev/null
cp "$T" "$OUTDIR/$NAME.3mf"
echo "project: out/$NAME.3mf"
