"""Flatten Bambu Studio system presets into complete JSON files for its command-line slicer.

    python3 -I bambu_presets.py --machine "Bambu Lab X2D 0.4 nozzle" \\
        --process "0.24mm Standard @BBL X2D" \\
        --filament "Bambu PLA Basic @BBL X2D 0.4 nozzle" --out presets/stock

    python3 -I bambu_presets.py --machine ... --process ... --filament ... --out presets/tuned \\
        --set process.curr_bed_type="Textured PEI Plate" --set process.brim_type=outer_only \\
        --set filament.nozzle_temperature=210 \\
        --set 'filament.filament_retraction_length=["0.8","0.8","0.8","3","3","3"]'

    python3 -I bambu_presets.py --list filament --machine "Bambu Lab X2D 0.4 nozzle" --match petg
    python3 -I bambu_presets.py --show filament "Bambu PETG HF @BBL X2D 0.4 nozzle" nozzle_temperature hot_plate_temp

Bambu Studio's command-line slicer takes presets as complete files. Its system presets are stored as pieces:
each names the preset it `inherits` from, and many `include` templates (the X2D's start G-code, the 6-entry
per-extruder-variant arrays of its filaments). This resolves a preset as the app does: the inherited preset
first, then each included template over it, then the preset's own keys over both. That order was checked on
2026-12-01 against a project saved by Bambu Studio 02.09.02.62 (its filament arrays come from the template,
its own values win over the template's, and the machine's start G-code comes from its template).

Handing the slicer the unflattened system files instead does not fail: it exits 0 with return_code 0 and slices
on wrong settings (0.20 mm layers for a 0.24 mm process, a generic start G-code). Flattening without `include`
slices with a generic start G-code too: on an X2D, 577 characters instead of its 14,908-character start sequence,
and the time short by about 5 minutes. Flattened with `include`, the CLI matched the app on the 2026-12-01 PCIe
test plate: 1h26m49s and 56.50 g against the app's 1h26min48s and 56.50 g.

Writes into --out: machine.json, process.json and filament.json (filament-1.json, filament-2.json, ... for
several --filament), and SOURCE.json: the profile folder, its version, the Bambu Studio version, the presets and
the overrides. Then prints the --load-settings / --load-filaments arguments for the slicer.

Profiles: ~/Library/Application Support/BambuStudio/system/<vendor> (kept up to date by the app), or the ones
bundled in /Applications/BambuStudio.app when there are none; --profiles picks another folder.

--set KIND.key=VALUE, repeatable. KIND is machine, process, filament (every filament) or filamentN (the Nth).
  VALUE starting with [ or { is JSON (numbers become strings, as presets store them). Otherwise it is text:
  over a key that holds a list it sets every entry; give a JSON list to set entries one by one, e.g. a
  retraction that differs per extruder variant. A key the preset lacks becomes a one-entry list in a filament
  and plain text in a machine or process (brim_type is plain text; filament_colour is a list).

Exit status: 0 done, 1 error, 2 usage. Standard library only.
"""

import argparse
import json
import os
import plistlib
import sys
from typing import NoReturn

KINDS = ("machine", "process", "filament")
UPDATED = os.path.expanduser("~/Library/Application Support/BambuStudio/system")
BUNDLED = "/Applications/BambuStudio.app/Contents/Resources/profiles"
APP_PLIST = "/Applications/BambuStudio.app/Contents/Info.plist"
# Keys of a preset that describe the preset itself, not a setting: never copied from an included template.
META = ("name", "inherits", "include", "from", "type", "instantiation", "setting_id", "version")


def die(msg: str) -> NoReturn:
    sys.exit("bambu_presets: " + msg)


def profile_dir(vendor, override=None):
    if override:
        path = os.path.expanduser(override)
        if not os.path.isdir(path):
            die("no profile folder at %s" % path)
        return path
    for root in (UPDATED, BUNDLED):
        path = os.path.join(root, vendor)
        if os.path.isdir(path):
            return path
    die("no Bambu Studio profiles for %s in %s or %s" % (vendor, UPDATED, BUNDLED))


def profile_version(path):
    try:
        with open(path.rstrip("/") + ".json", encoding="utf-8") as f:
            return json.load(f).get("version", "?")
    except (OSError, ValueError):
        return "?"


def app_version():
    try:
        with open(APP_PLIST, "rb") as f:
            return plistlib.load(f).get("CFBundleShortVersionString", "?")
    except (OSError, plistlib.InvalidFileException):
        return "?"


class Profiles:
    """Every preset of one vendor folder, by kind and name, resolved on demand."""

    def __init__(self, path):
        self.path = path
        self.files = {k: {} for k in KINDS}
        self.raw = {}
        self.dupes = []
        for kind in KINDS:
            for dirpath, _, names in os.walk(os.path.join(path, kind)):
                for fname in sorted(names):
                    if not fname.endswith(".json"):
                        continue
                    full = os.path.join(dirpath, fname)
                    try:
                        with open(full, encoding="utf-8") as f:
                            d = json.load(f)
                    except (OSError, ValueError):
                        continue
                    name = d.get("name") if isinstance(d, dict) else None
                    if not name:
                        continue
                    if name in self.files[kind]:
                        self.dupes.append((kind, name))
                    self.files[kind][name] = full
                    self.raw[(kind, name)] = d

    def names(self, kind):
        return sorted(self.files[kind])

    def resolve(self, kind, name, seen=()):
        """The complete preset: inherited, then included templates, then its own keys."""
        if name in seen:
            die("preset loop at %r (%s)" % (name, " -> ".join(seen)))
        d = self.raw.get((kind, name))
        if d is None:
            die("no %s preset named %r in %s (try --list %s --match ...)" % (kind, name, self.path, kind))
        out = self.resolve(kind, d["inherits"], seen + (name,)) if d.get("inherits") else {}
        inc = d.get("include") or []
        for t in [inc] if isinstance(inc, str) else inc:
            tmpl = self.resolve(kind, t, seen + (name,))
            out.update({k: v for k, v in tmpl.items() if k not in META})
        out.update({k: v for k, v in d.items() if k not in ("inherits", "include")})
        return out


def to_value(text):
    if text.startswith(("[", "{")):
        try:
            v = json.loads(text)
        except ValueError as e:
            die("bad JSON value %r: %s" % (text, e))
        if isinstance(v, list):
            return [x if isinstance(x, str) else json.dumps(x) for x in v]
        return v
    return text


def apply_set(presets, specs):
    """presets: {"machine": d, "process": d, "filament1": d, ...}. Returns lines describing each change."""
    nfil = sum(1 for k in presets if k.startswith("filament"))
    notes = []
    for spec in specs:
        if "=" not in spec or "." not in spec.split("=", 1)[0]:
            die("--set wants KIND.key=VALUE, not %r" % spec)
        target, text = spec.split("=", 1)
        kind, key = target.split(".", 1)
        if kind == "filament":
            kinds = ["filament%d" % i for i in range(1, nfil + 1)]
        elif kind in ("machine", "process") or (kind.startswith("filament") and kind[8:].isdigit()):
            kinds = [kind]
        else:
            die("--set %s: KIND is machine, process, filament or filamentN" % spec)
        for k in kinds:
            if k not in presets:
                die("--set %s: there is no %s (%d filament(s) given)" % (spec, k, nfil))
            d = presets[k]
            value = to_value(text)
            old = d.get(key)
            if isinstance(value, str):
                if isinstance(old, list):
                    value = [value] * len(old)
                elif old is None and k.startswith("filament"):
                    value = [value]
            elif isinstance(value, list) and isinstance(old, list) and len(value) != len(old):
                notes.append("  warning: %s.%s had %d entries, now %d" % (k, key, len(old), len(value)))
            d[key] = value
            notes.append("  %s.%s: %s -> %s%s" % (k, key, json.dumps(old), json.dumps(value),
                                                    "  (new key)" if old is None else ""))
    return notes


def check_compat(presets, machine_name):
    warnings = []
    for k, d in presets.items():
        if k == "machine":
            continue
        compat = d.get("compatible_printers") or []
        if compat and machine_name not in compat:
            warnings.append("warning: %s %r is not made for %r (it lists %s)" % (k, d.get("name"), machine_name,
                                                                              ", ".join(compat)))
    for k, d in presets.items():
        if d.get("instantiation") == "false":
            warnings.append("warning: %s %r is a base preset, not one the app offers" % (k, d.get("name")))
    return warnings


def list_presets(prof, kind, match, machine):
    words = [w.lower() for w in match]
    for name in prof.names(kind):
        if prof.raw[(kind, name)].get("instantiation") == "false":
            continue
        if not all(w in name.lower() for w in words):
            continue
        if machine and kind != "machine":
            compat = prof.resolve(kind, name).get("compatible_printers") or []
            if compat and machine not in compat:
                continue
        print(name)


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="See the module docstring (head -40 of this file) for the details.")
    ap.add_argument("--machine", help="printer preset, e.g. 'Bambu Lab X2D 0.4 nozzle'")
    ap.add_argument("--process", help="process preset, e.g. '0.20mm Standard @BBL X2D'")
    ap.add_argument("--filament", action="append", default=[], help="filament preset; repeat for several")
    ap.add_argument("--out", help="folder to write the flattened presets into")
    ap.add_argument("--set", action="append", default=[], metavar="KIND.key=VALUE", help="override a key")
    ap.add_argument("--vendor", default="BBL", help="vendor folder (default BBL)")
    ap.add_argument("--profiles", help="profile folder to read instead of the app's")
    ap.add_argument("--list", choices=KINDS, help="list the presets of a kind the app offers")
    ap.add_argument("--match", nargs="*", default=[], help="with --list: words every name must contain")
    ap.add_argument("--show", nargs="+", metavar=("KIND NAME", "KEY"),
                    help="print one flattened preset, or only the keys named")
    a = ap.parse_args(argv)

    path = profile_dir(a.vendor, a.profiles)
    prof = Profiles(path)
    version = profile_version(path)

    if a.list:
        list_presets(prof, a.list, a.match, a.machine)
        return 0
    if a.show:
        if len(a.show) < 2 or a.show[0] not in KINDS:
            ap.error("--show KIND NAME [KEY ...]")
        d = prof.resolve(a.show[0], a.show[1])
        keys = a.show[2:]
        print(json.dumps({k: d.get(k) for k in keys} if keys else d, indent=1, ensure_ascii=False))
        return 0

    if not (a.machine and a.process and a.filament and a.out):
        ap.error("--machine, --process, --filament and --out are needed (or --list / --show)")

    presets = {"machine": prof.resolve("machine", a.machine), "process": prof.resolve("process", a.process)}
    for i, name in enumerate(a.filament, 1):
        presets["filament%d" % i] = prof.resolve("filament", name)
    for d in presets.values():
        d["from"] = "system"
    notes = apply_set(presets, a.set)
    warnings = check_compat(presets, a.machine)

    out = os.path.abspath(os.path.expanduser(a.out))
    os.makedirs(out, exist_ok=True)
    nfil = len(a.filament)
    files = {}
    for k, d in presets.items():
        if k.startswith("filament"):
            fname = "filament.json" if nfil == 1 else "filament-%s.json" % k[8:]
        else:
            fname = k + ".json"
        full = os.path.join(out, fname)
        with open(full, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1, ensure_ascii=False)
            f.write("\n")
        files[k] = full
    home = os.path.expanduser("~")
    source = {
        "profiles": "~" + path[len(home):] if path.startswith(home + os.sep) else path,
        "profile_version": version,
        "bambu_studio": app_version(),
        "machine": a.machine,
        "process": a.process,
        "filaments": a.filament,
        "set": a.set,
        "files": {k: os.path.basename(v) for k, v in files.items()},
    }
    with open(os.path.join(out, "SOURCE.json"), "w", encoding="utf-8") as f:
        json.dump(source, f, indent=1, ensure_ascii=False)
        f.write("\n")

    print("profiles: %s (version %s), Bambu Studio %s" % (path, version, source["bambu_studio"]))
    for k, full in files.items():
        print("%-10s %4d keys  %s  <- %s" % (k, len(presets[k]), full, presets[k].get("name")))
    for line in notes:
        print(line)
    for line in warnings:
        print(line, file=sys.stderr)
    if prof.dupes:
        print("warning: %d preset names appear in more than one file; the last one read wins" % len(prof.dupes),
              file=sys.stderr)
    fil = ";".join(files["filament%d" % i] for i in range(1, nfil + 1))
    print('slicer args: --load-settings "%s;%s" --load-filaments "%s"' % (files["machine"], files["process"], fil))
    return 0


if __name__ == "__main__":
    sys.exit(main())
