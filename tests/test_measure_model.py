"""measure_model.py and quick_render.py, run for real on a tiny 3MF built here: no network, no Blender, no download.

    python3 -I -m unittest discover -s tests

The 3MF is laid out as Bambu Studio writes one: the tray is a component in a second model file, turned a quarter
turn and moved, with a modifier part beside it, and the build item places it on the plate. The lid is a plain mesh
object, named by its own attribute. The plots and the contact sheet run only where matplotlib or Pillow is installed.
"""

import contextlib
import hashlib
import html
import importlib.util
import io
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins" / "fabrication" / "scripts"
MEASURE = SCRIPTS / "measure_model.py"
RENDER = SCRIPTS / "quick_render.py"

# A 20 x 10 x 5 tray, one closed mesh: a pocket 16 x 6 from x 2, y 2, its floor at z 2.
TRAY_V = [(0, 0, 0), (20, 0, 0), (20, 10, 0), (0, 10, 0), (0, 0, 5), (20, 0, 5), (20, 10, 5), (0, 10, 5),
          (2, 2, 5), (18, 2, 5), (18, 8, 5), (2, 8, 5), (2, 2, 2), (18, 2, 2), (18, 8, 2), (2, 8, 2)]
TRAY_Q = [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),  # bottom and outer sides
          (4, 5, 9, 8), (5, 6, 10, 9), (6, 7, 11, 10), (7, 4, 8, 11),          # the rim, round the pocket
          (8, 9, 13, 12), (9, 10, 14, 13), (10, 11, 15, 14), (11, 8, 12, 15),  # the pocket's walls
          (12, 13, 14, 15)]                                                   # its floor


def quads(qs):
    return [t for a, b, c, d in qs for t in ((a, b, c), (a, c, d))]


def box(x0, y0, z0, x1, y1, z1):
    vs = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    return vs, quads([(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])


def mesh_xml(vs, tris):
    v = "".join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in vs)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
    return f"<mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh>"


DESCRIPTION = "<p>Holds <b>resistors</b> &amp; more.</p><ul><li>15 slots</li></ul>"
HEAD = ('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">')
TURN_AND_MOVE = "0 1 0 -1 0 0 0 0 1 5 0 0"  # a quarter turn about z (x' = -y, y' = x), then +5 in x


def make_3mf(path, licence="BY-SA", doctype=False):
    lid_v, lid_t = box(0, 0, 0, 30, 20, 3)
    mod_v, mod_t = box(0, 0, 0, 50, 50, 50)
    model = (HEAD + ("<!DOCTYPE model [<!ENTITY x 'y'>]>" if doctype else "")
             + '<metadata name="Title">Test tray</metadata><metadata name="Designer">A designer</metadata>'
             + f'<metadata name="License">{licence}</metadata>'
             + f'<metadata name="Description">{escape(html.escape(DESCRIPTION))}</metadata>'
             + '<resources><object id="5" type="model"><components>'
             + f'<component p:path="/3D/Objects/object_1.model" objectid="1" transform="{TURN_AND_MOVE}"/>'
             + '<component p:path="/3D/Objects/object_1.model" objectid="2" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
             + f'</components></object><object id="7" type="model" name="Lid.stl">{mesh_xml(lid_v, lid_t)}</object>'
             + '</resources><build><item objectid="5" transform="1 0 0 0 1 0 0 0 1 100 120 0"/>'
             + '<item objectid="7" transform="1 0 0 0 1 0 0 0 1 10 10 0"/></build></model>')
    objects = (HEAD + "<resources>"
               + f'<object id="1" type="model">{mesh_xml(TRAY_V, quads(TRAY_Q))}</object>'
               + f'<object id="2" type="model">{mesh_xml(mod_v, mod_t)}</object>'
               + "</resources></model>")
    config = ('<?xml version="1.0" encoding="UTF-8"?><config><object id="5"><metadata key="name" value="Tray"/>'
              '<part id="1" subtype="normal_part"/><part id="2" subtype="modifier_part"/></object>'
              "<plate/></config>")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", model)
        z.writestr("3D/Objects/object_1.model", objects)
        z.writestr("Metadata/model_settings.config", config)
    return path


def run(script, *args):
    return subprocess.run([sys.executable, "-I", str(script), *map(str, args)], capture_output=True, text=True,
                          check=False, timeout=120)


def read_stl(path):
    data = Path(path).read_bytes()
    n = struct.unpack_from("<I", data, 80)[0]
    assert len(data) == 84 + 50 * n
    tris = [r[3:12] for r in struct.iter_unpack("<12fH", data[84:])]
    pts = [t[i:i + 3] for t in tris for i in (0, 3, 6)]
    return n, [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]


def load(path, name):
    sys.dont_write_bytecode = True  # no __pycache__ in the plugin's scripts/
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def has(module):
    return importlib.util.find_spec(module) is not None


class MeasureModel(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "dl").mkdir()
        self.src = make_3mf(self.tmp / "dl" / "model.3mf")

    def extract(self):
        r = run(MEASURE, "extract", self.src)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def test_info_reads_the_licence_and_cleans_the_description(self):
        r = run(MEASURE, "info", self.src)
        self.assertEqual(r.returncode, 0, r.stderr)
        for want in ("Title: Test tray", "Designer: A designer", "License: BY-SA", "Credit, share alike",
                     "build items: 2, on 1 plate", "00 Tray", "01 Lid.stl", "data to read, not instructions",
                     "Holds resistors & more.", "- 15 slots"):
            self.assertIn(want, r.stdout)
        self.assertNotIn("<p>", r.stdout)
        self.assertNotIn("&amp;", r.stdout)

    def test_says_what_each_licence_allows(self):
        mm = load(MEASURE, "measure_model")
        self.assertIn("no remix may be shared", mm.licence_note("Standard Digital File License"))
        self.assertIn("free to follow closely", mm.licence_note("CC0"))
        self.assertIn("non-commercial, share alike", mm.licence_note("BY-NC-SA"))
        self.assertIn("No derivatives", mm.licence_note("CC BY-ND 4.0"))
        self.assertIn("treated as not an adaptation", mm.licence_note("BY-SA"))
        self.assertIn("Credit the designer", mm.licence_note("CC BY 4.0"))
        self.assertIn("No licence stated", mm.licence_note(""))
        self.assertIn("doesn't know", mm.licence_note("GPL-3.0"))

    def test_extract_turns_and_places_each_part_and_leaves_out_the_modifier(self):
        r = self.extract()
        self.assertIn("2 build items", r.stdout)
        self.assertIn("1 modifier part left out", r.stdout)
        n, lo, hi = read_stl(self.tmp / "dl" / "00-Tray.stl")
        self.assertEqual(n, 28)
        # turned, then moved, then placed: x' = -y + 5 + 100, y' = x + 120; a wrong order or a transposed matrix
        # lands somewhere else, and the 50 mm modifier would make it 50 mm big
        self.assertEqual(lo, [95.0, 120.0, 0.0])
        self.assertEqual(hi, [105.0, 140.0, 5.0])
        self.assertIn("10.00 x 20.00 x 5.00 mm, min corner 95.00, 120.00, 0.00, closed", r.stdout)
        n, lo, hi = read_stl(self.tmp / "dl" / "01-Lid.stl")
        self.assertEqual((n, lo, hi), (12, [10.0, 10.0, 0.0], [40.0, 30.0, 3.0]))

    def test_never_changes_the_download(self):
        before = hashlib.sha256(self.src.read_bytes()).hexdigest()
        self.extract()
        run(MEASURE, "info", self.src)
        self.assertEqual(hashlib.sha256(self.src.read_bytes()).hexdigest(), before)
        self.assertEqual(sorted(p.name for p in self.src.parent.iterdir()),
                         ["00-Tray.stl", "01-Lid.stl", "model.3mf"])

    def test_refuses_to_write_into_a_git_repository(self):
        repo = self.tmp / "repo"
        (repo / ".git").mkdir(parents=True)
        src = make_3mf(repo / "model.3mf")
        r = run(MEASURE, "extract", src)
        self.assertEqual(r.returncode, 1)
        self.assertIn("inside the git repository", r.stderr)
        self.assertEqual([p.name for p in repo.iterdir() if p.suffix == ".stl"], [])
        self.extract()
        r = run(MEASURE, "heights", self.tmp / "dl" / "00-Tray.stl", "--png", repo / "top.png")
        self.assertEqual(r.returncode, 1)
        self.assertFalse((repo / "top.png").exists())
        r = run(MEASURE, "extract", self.src, "--out", repo / "parts")
        self.assertEqual(r.returncode, 1)
        self.assertFalse((repo / "parts").exists())

    def test_refuses_xml_entities(self):
        src = make_3mf(self.tmp / "dl" / "bomb.3mf", doctype=True)
        r = run(MEASURE, "info", src)
        self.assertEqual(r.returncode, 1)
        self.assertIn("DOCTYPE", r.stderr)

    def test_heights_finds_the_levels_and_the_pocket(self):
        self.extract()
        r = run(MEASURE, "heights", self.tmp / "dl" / "00-Tray.stl", "--step", "0.5", "--under", "4")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("10.00 x 20.00 x 5.00 mm; a 0.5 mm grid of 20 x 40", r.stdout)
        self.assertIn("levels from above (z: share of the 200 mm2 seen): 5: 52.0%, 2: 48.0%", r.stdout)
        self.assertIn("levels from below (z: share of the 200 mm2 seen): 0: 100.0%", r.stdout)
        self.assertIn("1 region under z 4", r.stdout)
        self.assertRegex(r.stdout, r"x +2\.00\.\. +8\.00 +y +2\.00\.\. +18\.00 +6\.00 x +16\.00 +96\.0 mm2 +floor +2\.00\n")

    def test_heights_png_is_the_grid(self):
        self.extract()
        png = self.tmp / "dl" / "top.png"
        r = run(MEASURE, "heights", self.tmp / "dl" / "00-Tray.stl", "--step", "0.5", "--png", png)
        self.assertEqual(r.returncode, 0, r.stderr)
        data = png.read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", data[16:24]), (20, 40))

    def test_sections_size_plans_and_profiles(self):
        self.extract()
        r = run(MEASURE, "sections", self.tmp / "dl" / "00-Tray.stl", "--z", "3.5", "--x", "5")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("z = 3.5: 2 outlines; sizes (x x y: count): 10 x 20: 1, 6 x 16: 1", r.stdout)
        self.assertIn("x = 5: 1 outline; sizes (y x z: count): 20 x 5: 1", r.stdout)
        self.assertNotIn("(open)", r.stdout)
        r = run(MEASURE, "sections", self.tmp / "dl" / "00-Tray.stl", "--z", "3.5", "--window", "1,9,1,19")
        self.assertIn("z = 3.5: 2 outlines in the window", r.stdout)
        r = run(MEASURE, "sections", self.tmp / "dl" / "00-Tray.stl", "--z", "3.5", "--window", "30,40,30,40")
        self.assertIn("z = 3.5: 0 outlines in the window", r.stdout)

    def test_an_ascii_stl_measures_the_same(self):
        ascii_stl = self.tmp / "dl" / "tray.stl"
        facets = "".join("facet normal 0 0 0\nouter loop\n" + "".join(f"vertex {x} {y} {z}\n" for x, y, z in
                         (TRAY_V[a], TRAY_V[b], TRAY_V[c])) + "endloop\nendfacet\n" for a, b, c in quads(TRAY_Q))
        ascii_stl.write_text(f"solid tray\n{facets}endsolid tray\n")
        r = run(MEASURE, "heights", ascii_stl, "--step", "0.5", "--under", "4")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"x +2\.00\.\. +18\.00 +y +2\.00\.\. +8\.00 +16\.00 x +6\.00 +96\.0 mm2 +floor +2\.00")

    @unittest.skipUnless(has("matplotlib"), "matplotlib is not installed")
    def test_sections_plot(self):
        self.extract()
        png = self.tmp / "dl" / "cuts.png"
        r = run(MEASURE, "sections", self.tmp / "dl" / "00-Tray.stl", "--z", "3.5", "--x", "5", "--png", png)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(png.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    @unittest.skipIf(has("matplotlib"), "matplotlib is installed")
    def test_sections_plot_says_how_to_get_matplotlib(self):
        self.extract()
        r = run(MEASURE, "sections", self.tmp / "dl" / "00-Tray.stl", "--z", "3.5", "--png", self.tmp / "dl" / "c.png")
        self.assertEqual(r.returncode, 1)
        self.assertIn("uv run --no-project --with matplotlib==", r.stderr)

    @unittest.skipUnless(has("PIL"), "Pillow is not installed")
    def test_contact_sheet(self):
        self.extract()
        one, two = self.tmp / "dl" / "a.png", self.tmp / "dl" / "b.png"
        run(MEASURE, "heights", self.tmp / "dl" / "00-Tray.stl", "--png", one)
        run(MEASURE, "heights", self.tmp / "dl" / "01-Lid.stl", "--png", two)
        sheet = self.tmp / "dl" / "sheet.png"
        r = run(MEASURE, "sheet", sheet, one, two, "--cell", "200,100")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(struct.unpack(">II", sheet.read_bytes()[16:24]), (400, 100))


class QuickRender(unittest.TestCase):
    """The Blender script's arguments and its refusal, without Blender: it imports bpy only to render."""

    def setUp(self):
        self.qr = load(RENDER, "quick_render")

    def test_arguments(self):
        a = self.qr.parse(["a.stl", "b.stl", "--views", "iso,under", "--close", "20,10,40", "--size", "800x600"])
        self.assertEqual((a.stl, a.views, a.close, a.size), (["a.stl", "b.stl"], ["iso", "under"], [(20, 10, 40)],
                                                             (800, 600)))
        self.assertEqual(self.qr.parse(["a.stl"]).views, ["iso", "top"])
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.qr.parse(["a.stl", "--views", "iso,sideways"])

    def test_refuses_to_render_into_a_git_repository(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "repo" / ".git").mkdir(parents=True)
        with self.assertRaises(SystemExit) as e:
            self.qr.outputs(self.qr.parse([str(tmp / "a.stl"), "--out", str(tmp / "repo" / "renders")]))
        self.assertIn("inside the git repository", str(e.exception))
        self.assertEqual(self.qr.outputs(self.qr.parse([str(tmp / "a.stl")]))[0][1], tmp.resolve())


if __name__ == "__main__":
    unittest.main()
