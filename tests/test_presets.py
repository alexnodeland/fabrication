"""bambu_presets.py and project_presets.py, run for real on a synthetic profile folder and a synthetic 3MF.

    python3 -I -m unittest discover -s tests

No Bambu Studio needed: the profile folder mimics the app's layout (inherits, include, base presets), and
the 3MF is a zip with a project block, as the command-line slicer writes one.
"""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins" / "fabrication" / "scripts"
PRESETS = SCRIPTS / "bambu_presets.py"
PROJECT = SCRIPTS / "project_presets.py"

MACHINE = "Test X2D 0.4 nozzle"
PROCESS = "0.24mm Standard @Test X2D"
PLA = "Test PLA @Test X2D 0.4 nozzle"
PETG = "Test PETG @Test X2D 0.4 nozzle"


def run(script, *args, cwd=None):
    return subprocess.run([sys.executable, "-I", str(script), *map(str, args)], capture_output=True, text=True, check=False,
                          cwd=cwd, timeout=60)


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


def profiles(root):
    """A vendor folder laid out as Bambu Studio's: base presets, a template included over them, the presets."""
    v = root / "TEST"
    write(root / "TEST.json", {"name": "TEST", "version": "02.09.00.01"})
    write(v / "machine" / "fdm_machine_common.json", {
        "name": "fdm_machine_common", "instantiation": "false", "type": "machine",
        "machine_start_gcode": "generic start", "printable_height": "250"})
    write(v / "machine" / "fdm_test_x2d_gcode.json", {
        "name": "fdm_test_x2d_gcode", "instantiation": "false", "type": "machine",
        "machine_start_gcode": "the X2D's own start"})
    write(v / "machine" / "Test X2D 0.4 nozzle.json", {
        "name": MACHINE, "inherits": "fdm_machine_common", "include": ["fdm_test_x2d_gcode"],
        "instantiation": "true", "nozzle_diameter": ["0.4"]})
    write(v / "process" / "fdm_process_common.json", {
        "name": "fdm_process_common", "instantiation": "false", "layer_height": "0.2", "wall_loops": "2"})
    write(v / "process" / "0.24mm Standard @Test X2D.json", {
        "name": PROCESS, "inherits": "fdm_process_common", "instantiation": "true", "layer_height": "0.24",
        "compatible_printers": [MACHINE]})
    write(v / "process" / "0.20mm Other @Elsewhere.json", {
        "name": "0.20mm Other @Elsewhere", "inherits": "fdm_process_common", "instantiation": "true",
        "compatible_printers": ["Another printer"]})
    write(v / "filament" / "fdm_filament_common.json", {
        "name": "fdm_filament_common", "instantiation": "false", "hot_plate_temp": ["55"],
        "nozzle_temperature": ["220"], "filament_retraction_length": ["1"], "filament_type": ["PLA"]})
    write(v / "filament" / "filament_x2d_variants.json", {
        "name": "filament_x2d_variants", "instantiation": "false", "type": "filament",
        "nozzle_temperature": ["215", "215"], "filament_retraction_length": ["0.8", "3"]})
    write(v / "filament" / "Test PLA.json", {
        "name": PLA, "inherits": "fdm_filament_common", "include": "filament_x2d_variants",
        "instantiation": "true", "nozzle_temperature": ["210", "210"], "compatible_printers": [MACHINE]})
    write(v / "filament" / "Test PETG.json", {
        "name": PETG, "inherits": "fdm_filament_common", "include": ["filament_x2d_variants"],
        "instantiation": "true", "filament_type": ["PETG"], "nozzle_temperature": ["250", "250"],
        "compatible_printers": [MACHINE]})
    write(v / "filament" / "Loop.json", {"name": "Loop", "inherits": "Loop", "instantiation": "true"})
    return v


class BambuPresets(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.prof = profiles(self.tmp)
        self.out = self.tmp / "out"

    def flatten(self, *extra, filaments=(PLA,)):
        args = ["--profiles", self.prof, "--machine", MACHINE, "--process", PROCESS, "--out", self.out]
        for f in filaments:
            args += ["--filament", f]
        return run(PRESETS, *args, *extra)

    def read(self, name):
        return json.loads((self.out / name).read_text())

    def test_resolves_inherits_then_include_then_own_keys(self):
        r = self.flatten()
        self.assertEqual(r.returncode, 0, r.stderr)
        machine, process, fil = self.read("machine.json"), self.read("process.json"), self.read("filament.json")
        # The included template's start G-code wins over the inherited generic one.
        self.assertEqual(machine["machine_start_gcode"], "the X2D's own start")
        self.assertEqual(machine["printable_height"], "250")
        self.assertEqual(machine["name"], MACHINE)
        self.assertEqual(process["layer_height"], "0.24")
        self.assertEqual(process["wall_loops"], "2")
        # The preset's own keys win over the template; the template's arrays win over the base's.
        self.assertEqual(fil["nozzle_temperature"], ["210", "210"])
        self.assertEqual(fil["filament_retraction_length"], ["0.8", "3"])
        self.assertEqual(fil["hot_plate_temp"], ["55"])
        for d in (machine, process, fil):
            self.assertNotIn("inherits", d)
            self.assertNotIn("include", d)
            self.assertEqual(d["from"], "system")
        # A template's own name and type never leak into the preset.
        self.assertEqual(fil["name"], PLA)
        self.assertNotIn("type", fil)

    def test_records_its_source_and_prints_the_slicer_arguments(self):
        r = self.flatten("--set", "process.brim_type=outer_only")
        source = self.read("SOURCE.json")
        self.assertEqual(source["profile_version"], "02.09.00.01")
        self.assertEqual(source["machine"], MACHINE)
        self.assertEqual(source["filaments"], [PLA])
        self.assertEqual(source["set"], ["process.brim_type=outer_only"])
        self.assertEqual(source["files"], {"machine": "machine.json", "process": "process.json",
                                           "filament1": "filament.json"})
        self.assertIn('--load-settings "%s;%s"' % (self.out / "machine.json", self.out / "process.json"), r.stdout)
        self.assertIn('--load-filaments "%s"' % (self.out / "filament.json"), r.stdout)

    def test_set_overrides(self):
        r = self.flatten(
            "--set", "process.brim_type=outer_only",          # new key in a process: plain text
            "--set", "filament.hot_plate_temp=65",            # text over a list: every entry
            "--set", 'filament.filament_retraction_length=[0.6, "2"]',  # JSON list: entries one by one, as text
            "--set", "filament.filament_colour=#FFFFFF",      # new key in a filament: a one-entry list
            "--set", "machine.nozzle_diameter=0.4",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        process, fil = self.read("process.json"), self.read("filament.json")
        self.assertEqual(process["brim_type"], "outer_only")
        self.assertEqual(fil["hot_plate_temp"], ["65"])
        self.assertEqual(fil["filament_retraction_length"], ["0.6", "2"])
        self.assertEqual(fil["filament_colour"], ["#FFFFFF"])
        self.assertIn("(new key)", r.stdout)

    def test_warns_when_a_list_changes_length(self):
        r = self.flatten("--set", 'filament.nozzle_temperature=["205"]')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("had 2 entries, now 1", r.stdout)

    def test_several_filaments_each_get_a_file_and_their_own_overrides(self):
        r = self.flatten("--set", "filament2.nozzle_temperature=245", filaments=(PLA, PETG))
        self.assertEqual(r.returncode, 0, r.stderr)
        one, two = self.read("filament-1.json"), self.read("filament-2.json")
        self.assertEqual(one["nozzle_temperature"], ["210", "210"])
        self.assertEqual(two["nozzle_temperature"], ["245", "245"])
        self.assertEqual(two["filament_type"], ["PETG"])
        self.assertFalse((self.out / "filament.json").exists())
        self.assertIn("filament-1.json;%s" % (self.out / "filament-2.json"), r.stdout)

    def test_refuses_bad_overrides(self):
        for spec, msg in [
            ("brim_type=outer_only", "KIND.key=VALUE"),
            ("printer.brim_type=x", "KIND is machine"),
            ("filament3.nozzle_temperature=200", "no filament3"),
            ("process.x=[1, 2", "bad JSON"),
        ]:
            with self.subTest(spec=spec):
                r = self.flatten("--set", spec)
                self.assertEqual(r.returncode, 1)
                self.assertIn(msg, r.stderr)

    def test_warns_about_presets_made_for_another_printer(self):
        args = ["--profiles", self.prof, "--machine", MACHINE, "--process", "0.20mm Other @Elsewhere",
                "--filament", PLA, "--out", self.out]
        r = run(PRESETS, *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("is not made for", r.stderr)

    def test_lists_only_presets_the_app_offers(self):
        r = run(PRESETS, "--profiles", self.prof, "--list", "filament", "--match", "test")
        self.assertEqual(r.stdout.split("\n")[:-1], [PETG, PLA])
        r = run(PRESETS, "--profiles", self.prof, "--list", "process", "--machine", MACHINE)
        self.assertEqual(r.stdout.strip(), PROCESS)

    def test_shows_one_flattened_preset(self):
        r = run(PRESETS, "--profiles", self.prof, "--show", "machine", MACHINE, "machine_start_gcode")
        self.assertEqual(json.loads(r.stdout), {"machine_start_gcode": "the X2D's own start"})

    def test_errors(self):
        r = run(PRESETS, "--profiles", self.prof, "--machine", MACHINE, "--process", "0.28mm Missing",
                "--filament", PLA, "--out", self.out)
        self.assertEqual(r.returncode, 1)
        self.assertIn("no process preset named", r.stderr)
        r = run(PRESETS, "--profiles", self.prof, "--show", "filament", "Loop")
        self.assertEqual(r.returncode, 1)
        self.assertIn("preset loop", r.stderr)
        r = run(PRESETS, "--profiles", self.tmp / "nowhere", "--list", "machine")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no profile folder", r.stderr)
        r = run(PRESETS, "--profiles", self.prof, "--machine", MACHINE)
        self.assertEqual(r.returncode, 2)


STOCK_PRINT = {"name": "0.24mm Standard @Test X2D", "layer_height": "0.24", "curr_bed_type": "Cool Plate",
               "compatible_printers": [MACHINE]}
TUNED_PRINT = {**STOCK_PRINT, "brim_type": "outer_only", "curr_bed_type": "Textured PEI Plate"}
STOCK_PLA = {"name": PLA, "nozzle_temperature": ["220"], "filament_type": ["PLA"], "filament_colour": ["#000000"]}
TUNED_PLA = {**STOCK_PLA, "nozzle_temperature": ["210"], "filament_colour": ["#FFFFFF"]}
HOT_PLA = {**STOCK_PLA, "nozzle_temperature": ["230"]}


def project(path, nfil=1, **conf):
    """A 3MF as the command-line slicer exports one: stock preset names, empty change lists."""
    config = {
        "print_settings_id": STOCK_PRINT["name"], "filament_settings_id": [PLA] * nfil,
        "printer_settings_id": MACHINE, "different_settings_to_system": [""] * (nfil + 2),
        "inherits_group": [""] * (nfil + 2), "brim_type": "outer_only", "layer_height": "0.24",
        "nozzle_temperature": ["210"] * nfil, "filament_type": ["PLA"] * nfil,
        "curr_bed_type": "Textured PEI Plate", "filament_colour": ["#FFFFFF"] * nfil, **conf,
    }
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(zipfile.ZipInfo("[Content_Types].xml", (2026, 12, 1, 14, 0, 0)), "<Types/>",
                   compress_type=zipfile.ZIP_STORED)
        z.writestr(zipfile.ZipInfo("3D/3dmodel.model", (2026, 12, 1, 14, 0, 0)), "<model>" + "v" * 5000 + "</model>",
                   compress_type=zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo("Metadata/project_settings.config", (2026, 12, 1, 14, 0, 0)),
                   json.dumps(config, indent=4), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo("Metadata/plate_1.png", (2026, 12, 1, 14, 0, 0)), b"\x89PNG fake",
                   compress_type=zipfile.ZIP_STORED)
    return path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def config_of(path):
    with zipfile.ZipFile(path) as z:
        return json.loads(z.read("Metadata/project_settings.config"))


class ProjectPresets(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for name, d in [("stock-print", STOCK_PRINT), ("tuned-print", TUNED_PRINT), ("stock-pla", STOCK_PLA),
                        ("tuned-pla", TUNED_PLA), ("hot-pla", HOT_PLA),
                        ("tuned-petg", {**TUNED_PLA, "filament_type": ["PETG"]})]:
            write(self.tmp / (name + ".json"), d)
        self.p = {n: self.tmp / (n + ".json") for n in
                  ("stock-print", "tuned-print", "stock-pla", "tuned-pla", "hot-pla", "tuned-petg")}
        self.plate = project(self.tmp / "plate.3mf")

    def fix(self, plate=None, *extra, fils=(("stock-pla", "tuned-pla"),)):
        args = [plate or self.plate, "--print", self.p["stock-print"], self.p["tuned-print"]]
        for s, t in fils:
            args += ["--filament", self.p[s], self.p[t]]
        return run(PROJECT, *args, *extra)

    def test_names_the_presets_and_lists_what_differs_from_stock(self):
        r = self.fix(None, "--print-name", "Box 0.24mm (Textured PEI)", "--filament-name", "Box PLA (tuned)")
        self.assertEqual(r.returncode, 0, r.stderr)
        conf = config_of(self.plate)
        self.assertEqual(conf["print_settings_id"], "Box 0.24mm (Textured PEI)")
        self.assertEqual(conf["filament_settings_id"], ["Box PLA (tuned)"])
        self.assertEqual(conf["printer_settings_id"], MACHINE)
        # brim_type is unset in stock and still counts; the plate type and colours are the project's own.
        self.assertEqual(conf["different_settings_to_system"], ["brim_type", "nozzle_temperature", ""])
        self.assertEqual(conf["inherits_group"], [STOCK_PRINT["name"], PLA, ""])
        self.assertEqual(r.stderr, "")

    def test_keeps_every_other_entry_byte_for_byte(self):
        with zipfile.ZipFile(self.plate) as z:
            before = [(i.filename, i.compress_type, i.date_time, z.read(i.filename)) for i in z.infolist()]
        self.assertEqual(self.fix().returncode, 0)
        with zipfile.ZipFile(self.plate) as z:
            after = [(i.filename, i.compress_type, i.date_time, z.read(i.filename)) for i in z.infolist()]
        self.assertEqual([b[:3] for b in before], [a[:3] for a in after])
        for b, a in zip(before, after):
            if b[0] != "Metadata/project_settings.config":
                self.assertEqual(b[3], a[3], b[0])

    def test_running_it_again_gives_the_same_file(self):
        self.fix()
        first = sha(self.plate)
        self.fix()
        self.assertEqual(sha(self.plate), first)

    def test_default_names_mark_the_project_presets(self):
        self.fix()
        conf = config_of(self.plate)
        self.assertEqual(conf["print_settings_id"], STOCK_PRINT["name"] + " (project)")
        self.assertEqual(conf["filament_settings_id"], [PLA + " (project)"])

    def test_two_filaments_tuned_differently_get_two_presets(self):
        plate = project(self.tmp / "two.3mf", nfil=2, nozzle_temperature=["210", "230"])
        r = self.fix(plate, fils=(("stock-pla", "tuned-pla"), ("stock-pla", "hot-pla")))
        self.assertEqual(r.returncode, 0, r.stderr)
        conf = config_of(plate)
        self.assertEqual(conf["filament_settings_id"], [PLA + " (project) 1", PLA + " (project) 2"])
        self.assertEqual(len(conf["different_settings_to_system"]), 4)
        # Named once for both, they would merge into one preset in the app: refused.
        before = sha(plate)
        r = self.fix(plate, "--filament-name", "One PLA", fils=(("stock-pla", "tuned-pla"), ("stock-pla", "hot-pla")))
        self.assertEqual(r.returncode, 1)
        self.assertIn("share the name", r.stderr)
        self.assertEqual(sha(plate), before)

    def test_refuses_without_touching_the_file(self):
        before = sha(self.plate)
        for extra, fils, msg in [
            ((), (("stock-pla", "tuned-pla"), ("stock-pla", "tuned-pla")), "give one pair per filament"),
            ((), (("stock-pla", "tuned-petg"),), "wrong order"),
        ]:
            with self.subTest(msg=msg):
                r = self.fix(None, *extra, fils=fils)
                self.assertEqual(r.returncode, 1)
                self.assertIn(msg, r.stderr)
                self.assertEqual(sha(self.plate), before)

    def test_refuses_a_file_that_is_not_a_project(self):
        other = self.tmp / "other.3mf"
        with zipfile.ZipFile(other, "w") as z:
            z.writestr("3D/3dmodel.model", "<model/>")
        r = self.fix(other)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not a Bambu Studio project", r.stderr)
        text = self.tmp / "notes.3mf"
        text.write_text("not a zip")
        r = self.fix(text)
        self.assertEqual(r.returncode, 1)
        self.assertIn("cannot read", r.stderr)

    def test_dry_run_and_out(self):
        before = sha(self.plate)
        r = self.fix(None, "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("nothing written", r.stdout)
        self.assertEqual(sha(self.plate), before)
        copy = self.tmp / "copy.3mf"
        self.assertEqual(self.fix(None, "--out", copy).returncode, 0)
        self.assertEqual(sha(self.plate), before)
        self.assertEqual(config_of(copy)["different_settings_to_system"][0], "brim_type")

    def test_warns_when_the_project_was_sliced_with_other_values(self):
        plate = project(self.tmp / "cold.3mf", nozzle_temperature=["200"])
        r = self.fix(plate)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("differ from the tuned presets for: nozzle_temperature", r.stderr)

    def test_warns_when_nothing_differs(self):
        r = run(PROJECT, self.plate, "--print", self.p["stock-print"], self.p["stock-print"],
                "--filament", self.p["stock-pla"], self.p["stock-pla"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("no preset differs from stock", r.stderr)
        self.assertEqual(config_of(self.plate)["print_settings_id"], STOCK_PRINT["name"])


if __name__ == "__main__":
    unittest.main()
