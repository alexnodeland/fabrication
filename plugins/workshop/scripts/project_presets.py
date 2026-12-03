"""Make Bambu Studio keep the settings of a project exported by its command-line slicer.

    python3 -I project_presets.py out/plate.3mf \\
        --print presets/stock/process.json presets/tuned/process.json \\
        --filament presets/stock/filament.json presets/tuned/filament.json \\
        [--print-name "Box 0.24mm (Textured PEI)"] [--filament-name "Box PLA (tuned)"] \\
        [--machine presets/stock/machine.json presets/tuned/machine.json] [--machine-name NAME] \\
        [--out other.3mf] [--dry-run]

The command-line slicer (`--export-3mf`) writes the settings it was given into the project, but under the stock
preset names and with an empty `different_settings_to_system`. Bambu Studio, opening the file, then loads the
stock presets and quietly drops every change (found 2026-12-01: brim back to Auto, temperatures back to stock).

This names a project print preset and a project filament preset per filament (and a printer preset, with
--machine), sets `inherits_group` to the stock presets they come from, and lists in `different_settings_to_system`
every key the tuned preset sets differently from stock, keys the stock preset leaves unset included (brim_type).
Its slots are [print, filament 1, ..., filament N, printer], each a ;-joined, sorted list of keys.

Stock and tuned presets are complete, flattened JSON files, as bambu_presets.py writes them (run it twice:
once plain, once with --set). Give --filament once per filament in the project, in order. The plate type
(curr_bed_type) and filament colours (filament_colour) are the project's own, never listed as preset changes.

Checks before writing: the 3MF has a project block; the slot count matches the project's filaments; each
filament's type matches its tuned preset's. It warns when the project's values aren't the tuned ones (the
wrong tuned file). The rewrite keeps every other entry byte for byte, in order, with its compression; it is
written to a temporary file beside the target, read back and checked, then moved over the target in one step.
Running it again with the same arguments gives the same file.

Exit status: 0 done, 1 refused or failed (the file is left as it was), 2 usage. Standard library only.
"""

import argparse
import json
import os
import sys
import tempfile
import zipfile
from typing import NoReturn

CONFIG = "Metadata/project_settings.config"
# Keys that describe a preset rather than set something.
SKIP = {"name", "inherits", "include", "from", "setting_id", "instantiation", "version", "filament_id", "type",
        "compatible_printers", "compatible_printers_condition", "compatible_prints", "compatible_prints_condition"}
# Keys the project holds for itself: the plate in the app's plate menu, the colour of each filament slot.
PROJECT_KEYS = {"print": {"curr_bed_type"}, "filament": {"filament_colour"}, "machine": set()}


def die(msg: str) -> NoReturn:
    sys.exit("project_presets: " + msg)


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError) as e:
        die("cannot read preset %s: %s" % (path, e))
    if not isinstance(d, dict) or not d.get("name"):
        die("%s is not a preset (no name)" % path)
    return d


def changed(stock, tuned, kind):
    """Every key the tuned preset sets to something other than stock, including keys stock leaves unset."""
    return sorted(k for k, v in tuned.items()
                  if k not in SKIP and k not in PROJECT_KEYS[kind] and stock.get(k) != v)


def flat(v):
    return v if isinstance(v, list) else [v]


def norm(v):
    """A value as the app compares it: "5", "5.0" and "5%" alike, so its own rewriting isn't a difference."""
    t = str(v).strip().rstrip("%")
    try:
        return repr(float(t))
    except ValueError:
        return t


def project_holds(conf, tuned_list, keys):
    """Keys whose project value is not among the tuned presets' values (the wrong tuned file was given)."""
    odd = []
    for k in keys:
        want = set()
        for t in tuned_list:
            want.update(norm(x) for x in flat(t.get(k)))
        have = conf.get(k)
        if have is None or not {norm(x) for x in flat(have)} <= want:
            odd.append(k)
    return odd


def rewrite(src, dst, new_config):
    """Copy src to dst with only the project block replaced; atomic, checked, every other entry untouched."""
    with zipfile.ZipFile(src) as z:
        infos = z.infolist()
        blobs = {i.filename: z.read(i.filename) for i in infos}
    folder = os.path.dirname(os.path.abspath(dst))
    fd, tmp = tempfile.mkstemp(prefix=".project_presets-", suffix=".3mf", dir=folder)
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, "w") as out:
            for i in infos:
                zi = zipfile.ZipInfo(i.filename, date_time=i.date_time)
                zi.compress_type = i.compress_type
                zi.external_attr = i.external_attr
                zi.create_system = i.create_system
                out.writestr(zi, new_config if i.filename == CONFIG else blobs[i.filename])
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None:
                raise ValueError("the new file fails its CRC check")
            if [i.filename for i in z.infolist()] != [i.filename for i in infos]:
                raise ValueError("the new file's entries differ")
            for i in infos:
                data = z.read(i.filename)
                if data != (new_config if i.filename == CONFIG else blobs[i.filename]):
                    raise ValueError("entry %s did not survive" % i.filename)
            json.loads(z.read(CONFIG))
        with open(tmp, "rb") as f:
            os.fsync(f.fileno())
        if os.path.exists(dst):
            os.chmod(tmp, os.stat(dst).st_mode & 0o777)
        os.replace(tmp, dst)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="See the module docstring (head -35 of this file) for the details.")
    ap.add_argument("project", help="a .3mf exported by Bambu Studio's command-line slicer")
    ap.add_argument("--print", nargs=2, required=True, metavar=("STOCK", "TUNED"), dest="print_pair")
    ap.add_argument("--filament", nargs=2, action="append", required=True, metavar=("STOCK", "TUNED"),
                    help="once per filament in the project, in order")
    ap.add_argument("--machine", nargs=2, metavar=("STOCK", "TUNED"), help="only if the printer preset changed")
    ap.add_argument("--print-name", help="default: '<stock print preset> (project)'")
    ap.add_argument("--filament-name", action="append", default=[],
                    help="once for all filaments, or once per filament; default: '<stock filament> (project)'")
    ap.add_argument("--machine-name", help="default: '<stock printer preset> (project)'")
    ap.add_argument("--out", help="write here instead of rewriting the project in place")
    ap.add_argument("--dry-run", action="store_true", help="say what would change, write nothing")
    a = ap.parse_args(argv)

    path = os.path.abspath(os.path.expanduser(a.project))
    try:
        with zipfile.ZipFile(path) as z:
            if CONFIG not in z.namelist():
                die("%s has no %s: not a Bambu Studio project" % (a.project, CONFIG))
            conf = json.loads(z.read(CONFIG))
    except (OSError, zipfile.BadZipFile, ValueError) as e:
        die("cannot read %s: %s" % (a.project, e))

    nfil = len(conf.get("filament_settings_id") or [])
    slots = conf.get("different_settings_to_system")
    if not isinstance(slots, list) or len(slots) != nfil + 2:
        die("different_settings_to_system has %s slots; a project with %d filament(s) needs %d"
            % (len(slots) if isinstance(slots, list) else "no", nfil, nfil + 2))
    if len(a.filament) != nfil:
        die("the project has %d filament(s) but --filament was given %d time(s); give one pair per filament"
            % (nfil, len(a.filament)))
    if a.filament_name and len(a.filament_name) not in (1, nfil):
        die("give --filament-name once, or once per filament (%d)" % nfil)

    stock_p, tuned_p = load(a.print_pair[0]), load(a.print_pair[1])
    fils = [(load(s), load(t)) for s, t in a.filament]
    mach = (load(a.machine[0]), load(a.machine[1])) if a.machine else None

    warnings = []
    types = conf.get("filament_type") or []
    for i, (s, t) in enumerate(fils):
        want = flat(t.get("filament_type"))[0] if t.get("filament_type") else None
        if i < len(types) and want and types[i] != want:
            die("filament %d is %s in the project but its tuned preset is %s (wrong order?)" % (i + 1, types[i], want))
        if s["name"] != t["name"]:
            warnings.append("filament %d: stock %r and tuned %r have different names; inherits_group uses the stock"
                            % (i + 1, s["name"], t["name"]))
    if stock_p["name"] != tuned_p["name"]:
        warnings.append("print: stock %r and tuned %r have different names" % (stock_p["name"], tuned_p["name"]))
    compat = stock_p.get("compatible_printers") or []
    if mach is None and compat and conf.get("printer_settings_id") not in compat:
        warnings.append("the project's printer %r is not one the print preset is for" % conf.get("printer_settings_id"))

    pkeys = changed(stock_p, tuned_p, "print")
    fkeys = [changed(s, t, "filament") for s, t in fils]
    mkeys = changed(mach[0], mach[1], "machine") if mach else None

    odd = project_holds(conf, [tuned_p], pkeys)
    odd += project_holds(conf, [t for _, t in fils], sorted({k for ks in fkeys for k in ks}))
    if mach:
        odd += project_holds(conf, [mach[1]], mkeys)
    if not pkeys and not any(fkeys) and not mkeys:
        warnings.append("no preset differs from stock: were the tuned files given as TUNED?")
    if odd:
        warnings.append("the project's values differ from the tuned presets for: %s (was it sliced with them?)"
                        % ", ".join(odd))

    # A preset with no changes and no name given stays the stock preset, as the app itself saves one.
    def project_name(given, stock, keys):
        return given or ("%s (project)" % stock["name"] if keys else stock["name"])

    print_name = project_name(a.print_name, stock_p, pkeys)
    if a.filament_name:
        fnames = a.filament_name * nfil if len(a.filament_name) == 1 else list(a.filament_name)
    else:
        fnames = [project_name(None, s, ks) for (s, _), ks in zip(fils, fkeys)]
    # One name for two different tunings would make the app merge them into one preset.
    by_name = {}
    for i, n in enumerate(fnames):
        by_name.setdefault(n, []).append(i)
    for n, idx in by_name.items():
        tunings = {json.dumps({k: fils[i][1][k] for k in fkeys[i]}, sort_keys=True) for i in idx}
        if len(tunings) > 1:
            if a.filament_name:
                die("filaments %s are tuned differently but share the name %r" % ([i + 1 for i in idx], n))
            for i in idx:
                fnames[i] = "%s %d" % (n, i + 1)

    inherits = [""] * (nfil + 2)
    new_slots = list(slots)
    if print_name != stock_p["name"]:
        inherits[0] = stock_p["name"]
    new_slots[0] = ";".join(pkeys)
    for i, ((s, _), ks) in enumerate(zip(fils, fkeys)):
        if fnames[i] != s["name"]:
            inherits[1 + i] = s["name"]
        new_slots[1 + i] = ";".join(ks)
    conf["print_settings_id"] = print_name
    conf["filament_settings_id"] = fnames
    if mach:
        machine_name = project_name(a.machine_name, mach[0], mkeys)
        if machine_name != mach[0]["name"]:
            inherits[-1] = mach[0]["name"]
        new_slots[-1] = ";".join(mkeys)
        conf["printer_settings_id"] = machine_name
    conf["different_settings_to_system"] = new_slots
    conf["inherits_group"] = inherits

    print("%s:" % a.project)
    print("  print preset %r <- %r: %d changes: %s" % (print_name, stock_p["name"], len(pkeys), ", ".join(pkeys) or "-"))
    for i, (n, (s, _), ks) in enumerate(zip(fnames, fils, fkeys)):
        print("  filament %d preset %r <- %r: %d changes: %s" % (i + 1, n, s["name"], len(ks), ", ".join(ks) or "-"))
    if mach:
        print("  printer preset %r <- %r: %d changes: %s" % (conf["printer_settings_id"], mach[0]["name"], len(mkeys),
                                                            ", ".join(mkeys) or "-"))
    else:
        print("  printer preset %r: unchanged" % conf.get("printer_settings_id"))
    for w in warnings:
        print("warning: " + w, file=sys.stderr)
    if a.dry_run:
        print("dry run: nothing written")
        return 0

    new_config = (json.dumps(conf, indent=4, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    dst = os.path.abspath(os.path.expanduser(a.out)) if a.out else path
    try:
        rewrite(path, dst, new_config)
    except (OSError, ValueError, zipfile.BadZipFile) as e:
        die("not written (%s); %s is unchanged" % (e, a.project))
    print("wrote %s" % (a.out or a.project))
    return 0


if __name__ == "__main__":
    sys.exit(main())
