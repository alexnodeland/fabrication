"""The website's test: the catalog against the repository, and the built site against itself.

    python3 site/build.py && python3 site/test_site.py     # `make site-test`; `make check` runs it last

Standard library only. It fails when:
- a file the repository tracks under */out/ is neither offered by some model nor excluded with a reason;
- a model lacks its page, its pictures, its 3D model or its numbers, or a number disagrees with its STL or 3MF;
- the builds' summary (site/reports.json) is missing a part, has a failing check, or no longer matches the STLs;
- a link, picture, script, model or download on any page doesn't resolve inside the site;
- a credit isn't in NOTICE, or the standards page has drifted from STANDARDS.md;
- the site grows past its budget.
"""

import fnmatch
import html.parser
import json
import pathlib
import re
import sys
import unittest

import tomllib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
OUT = ROOT / "_site"
sys.path.insert(0, str(SITE))
import build  # noqa: E402

CAT = tomllib.loads((SITE / "catalog.toml").read_text(encoding="utf-8"))
REPORTS = json.loads((SITE / "reports.json").read_text(encoding="utf-8"))
TRACKED = build.tracked()  # git's files: the GitHub links name these
HELD = TRACKED | build.pinned()  # and the model files the lock pins: the downloads come from these
PRINTABLE = (".stl", ".step", ".3mf")
BUDGET_MB = 150  # GitHub Pages publishes up to 1 GB; this site is about a tenth of its budget
LIMITS_KB = {"views": 450, "drawer": 400, "glb": 1500}  # a picture, a drawer tile, a 3D model


class Page(html.parser.HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.refs, self.ids, self.imgs, self.stack, self.errors, self.scripts = [], set(), [], [], [], []
        self.base, self._script = None, None
        self.feed(text)
        self.close()
        if self.stack:
            self.errors.append("unclosed: %s" % self.stack)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            if a["id"] in self.ids:
                self.errors.append("duplicate id %s" % a["id"])
            self.ids.add(a["id"])
        for k in ("href", "src"):
            if a.get(k) is not None:
                self.refs.append((tag, a[k]))
        if tag == "base":
            self.base = a.get("href")
        if tag == "img":
            self.imgs.append(a)
        if tag == "script":
            self._script = [a.get("type", ""), ""]
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID and self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append("</%s> closes <%s>" % (tag, self.stack[-1] if self.stack else "nothing"))
            if tag in self.stack:
                while self.stack and self.stack.pop() != tag:
                    pass
            return
        self.stack.pop()
        if tag == "script" and self._script:
            self.scripts.append(tuple(self._script))
            self._script = None

    def handle_data(self, data):
        if self._script:
            self._script[1] += data


def pages():
    return sorted(OUT.rglob("*.html"))


_PARSED = {}


def parsed(path):
    if path not in _PARSED:
        _PARSED[path] = Page(path.read_text(encoding="utf-8"))
    return _PARSED[path]


def resolve(page, ref, base=None):
    """The file a site-relative reference points at, or None for one outside the site."""
    if re.match(r"[a-z][a-z0-9+.-]*:", ref) or ref.startswith(("//", "#")):
        return None
    path = ref.split("#")[0].split("?")[0]
    origin = OUT if (base == "/" or path.startswith("/")) else page.parent
    target = (origin / path.lstrip("/")).resolve()
    if path == "" or path.endswith("/") or target.is_dir():
        target = target / "index.html"
    return target


def gh_paths(text):
    return set(re.findall(r"github\.com/%s/(?:blob|tree)/%s/([^\"'#?)\s<]+)" % (
        re.escape(CAT["site"]["repo"]), re.escape(CAT["site"]["branch"])), text))


class Catalog(unittest.TestCase):
    def test_every_printable_file_is_offered_or_excluded(self):
        listed = build.Catalog().files()
        out = {p for p in HELD if "/out/" in p and p.endswith(PRINTABLE)}
        excluded = {p for p in out for e in CAT.get("exclude", []) if fnmatch.fnmatch(p, e["pattern"])}
        self.assertEqual(sorted(out - listed - excluded), [], "pinned under out/ but on no page and not excluded")
        self.assertEqual(sorted(listed - HELD), [], "listed but neither tracked nor pinned")
        self.assertFalse({p for p in TRACKED if "/out/" in p and p.endswith(PRINTABLE)}, "a model file in git: publish it instead")
        for e in CAT.get("exclude", []):
            self.assertTrue(e["reason"].strip())
            self.assertTrue(any(fnmatch.fnmatch(p, e["pattern"]) for p in out), "exclusion matches nothing: " + e["pattern"])

    def test_models_are_whole(self):
        fams = {f["id"] for f in CAT["families"]}
        ids = [m["id"] for m in CAT["models"]]
        self.assertEqual(len(ids), len(set(ids)))
        for m in CAT["models"]:
            with self.subTest(m["id"]):
                for k in ("title", "purpose", "description", "checks", "credits", "views", "source", "readme", "make"):
                    self.assertTrue(m.get(k), k)
                self.assertIn(m["family"], fams)
                self.assertIn(m["source"], TRACKED)
                self.assertIn(m["readme"], TRACKED)
                vids = [v["id"] for v in m["variants"]]
                self.assertIn(m["default"], vids)
                self.assertEqual(len(vids), len(set(vids)))
                for c in m["credits"]:
                    self.assertIn(c, CAT["credits"])
                views = {x["id"] for x in m["views"]}
                self.assertIn(m.get("card", "34"), views)
                self.assertTrue(all(x["alt"].strip() for x in m["views"]))
                if "lineup" in views:
                    self.assertGreater(len(vids), 1)
                for p in m.get("plates", []):
                    self.assertLessEqual(set(p["holds"]), set(vids), p["file"])
                for f in m.get("features", []):
                    self.assertTrue(f["meshes"] and f["label"])

    def test_credits_are_in_notice(self):
        notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
        for key, c in CAT["credits"].items():
            for name in c["who"].split(" and "):
                self.assertIn(name.strip(), notice, "%s: %s isn't in NOTICE" % (key, name))
        self.assertIn("three.js", notice)
        self.assertIn("Draco", notice)

    def test_numbers_agree_with_the_stl(self):
        """Cells and height from the parameters, the outside from the mesh: they must say the same."""
        for m in CAT["models"]:
            for v in m["variants"]:
                with self.subTest(v["stl"]):
                    x, y, z = build.stl_info(v["stl"])["size"]
                    p = v["params"]
                    self.assertAlmostEqual(x, 42 * p["NX"] - 0.5, delta=0.02)
                    self.assertAlmostEqual(y, 42 * p["NY"] - 0.5, delta=0.02)
                    if "NU" in p and "height" not in v:
                        self.assertAlmostEqual(z, 7 * p["NU"] + (4.4 if "LIP_FIT" in p else 0), delta=0.02)

    def test_reports_are_current_and_pass(self):
        """Every part with a report has its summary, every check passes, and the measured outside is the STL's."""
        for m in CAT["models"]:
            for e in m["variants"] + m.get("coupons", []):
                if "report" not in e:
                    continue
                stem = pathlib.Path(e["stl"]).stem
                with self.subTest(stem):
                    self.assertIn(stem, REPORTS, "no summary: run the build, then `python3 site/reports.py`")
                    r = REPORTS[stem]
                    self.assertTrue(r["checks"])
                    self.assertEqual([c["check"] for c in r["checks"] if not c["ok"]], [])
                    if "outside_mm" in r["dims"]:
                        size = build.stl_info(e["stl"])["size"]
                        for a, b in zip(sorted(r["dims"]["outside_mm"]), sorted(size)):
                            self.assertAlmostEqual(a, b, delta=0.02, msg="stale: the STL changed since its report")
        stems = {pathlib.Path(e["stl"]).stem for m in CAT["models"] for e in m["variants"] + m.get("coupons", []) if "report" in e}
        self.assertEqual(sorted(set(REPORTS) - stems), [], "summaries for parts the catalog doesn't list")

    def test_plates_hold_what_they_say(self):
        for m in CAT["models"]:
            for p in m.get("plates", []):
                with self.subTest(p["file"]):
                    info = build.slice_info(p["file"])
                    self.assertEqual(len(info["objects"]), sum(p["holds"].values()))
                    self.assertGreater(info["seconds"], 0)
                    self.assertGreater(info["grams"], 0)

    def test_collections(self):
        """Every family belongs to a collection, and every collection has families and a picture."""
        ids = {c["id"] for c in CAT["collections"]}
        for f in CAT["families"]:
            self.assertIn(f.get("collection"), ids, f["id"])
        for c in CAT["collections"]:
            self.assertTrue(any(f["collection"] == c["id"] for f in CAT["families"]), c["id"])
            self.assertIn(c["image"], {m["id"] for m in CAT["models"]})
            self.assertTrue(c["blurb"].strip() and c["description"].strip())

    def test_drawer(self):
        for c in CAT["collections"]:
            if "drawer" in c:
                self.drawer(c["drawer"])

    def drawer(self, d):
        taken = {}
        models = {m["id"]: m for m in CAT["models"]}
        for place in d["places"]:
            mid, vid = place["variant"].split("/")
            v = next(x for x in models[mid]["variants"] if x["id"] == vid)
            nx, ny = v["params"]["NX"], v["params"]["NY"]
            for i in range(place["x"], place["x"] + nx):
                for j in range(place["y"], place["y"] + ny):
                    self.assertTrue(0 <= i < d["cols"] and 0 <= j < d["rows"], "%s off the plate" % place["variant"])
                    self.assertNotIn((i, j), taken, "%s on %s" % (place["variant"], taken.get((i, j))))
                    taken[(i, j)] = place["variant"]


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (OUT / "index.html").exists():
            raise unittest.SkipTest("build the site first: python3 site/build.py")

    def test_pages_exist(self):
        for rel in ["index.html", "standards/index.html", "about/index.html", "404.html", "data/catalog.json"] + [
                "parts/%s/index.html" % m["id"] for m in CAT["models"]] + ["%s/index.html" % c["id"] for c in CAT["collections"]]:
            self.assertTrue((OUT / rel).is_file(), rel)
        self.assertEqual((OUT / "CNAME").read_text().strip(), CAT["site"]["url"].split("//")[1].strip("/"))
        self.assertIn('<base href="/">', (OUT / "404.html").read_text(encoding="utf-8"))

    def test_well_formed(self):
        for p in pages():
            self.assertEqual(parsed(p).errors, [], p.relative_to(OUT))

    def test_every_reference_resolves(self):
        missing = []
        for p in pages():
            doc = parsed(p)
            for _tag, ref in doc.refs:
                target = resolve(p, ref, doc.base)
                if target is not None and not target.is_file():
                    missing.append("%s: %s" % (p.relative_to(OUT), ref))
                if ref.startswith("#") and len(ref) > 1 and ref[1:] not in doc.ids:
                    missing.append("%s: no id %s" % (p.relative_to(OUT), ref))
                if target is not None and "#" in ref and target.is_file() and target.suffix == ".html":
                    frag = ref.split("#", 1)[1]
                    if frag and frag not in parsed(target).ids:
                        missing.append("%s: %s has no id %s" % (p.relative_to(OUT), target.relative_to(OUT), frag))
            for kind, text in doc.scripts:
                if kind == "importmap":
                    for url in json.loads(text)["imports"].values():
                        t = resolve(p, url)
                        if not (t and (t.is_file() if not url.endswith("/") else t.parent.is_dir())):
                            missing.append("%s: import map %s" % (p.relative_to(OUT), url))
                if kind == "application/json":
                    data = json.loads(text)
                    for v in data["variants"]:
                        if not resolve(p, v["glb"]).is_file():
                            missing.append("%s: %s" % (p.relative_to(OUT), v["glb"]))
                    decoder = resolve(p, data["draco"]).parent
                    for f in ("draco_decoder.wasm", "draco_wasm_wrapper.js"):
                        if not (decoder / f).is_file():
                            missing.append("%s: draco %s" % (p.relative_to(OUT), f))
        css = (OUT / "assets" / "site.css").read_text(encoding="utf-8")
        for url in re.findall(r"url\((?![\"']?data:)[\"']?([^)\"']+)", css):
            if not (OUT / "assets" / url).is_file():
                missing.append("site.css: " + url)
        self.assertEqual(missing, [])

    def test_social_cards_and_canonical_urls_are_on_the_site(self):
        url = CAT["site"]["url"]
        for p in pages():
            text = p.read_text(encoding="utf-8")
            image = re.search(r'<meta property="og:image" content="([^"]+)"', text).group(1)
            self.assertTrue(image.startswith(url) and (OUT / image[len(url):]).is_file(), "%s: %s" % (p.relative_to(OUT), image))
            self.assertIn('<link rel="canonical" href="%s' % url, text)

    def test_github_links_name_tracked_files(self):
        for p in pages():
            for path in gh_paths(p.read_text(encoding="utf-8")):
                self.assertTrue(path in TRACKED or any(t.startswith(path.rstrip("/") + "/") for t in TRACKED),
                                "%s links %s" % (p.relative_to(OUT), path))

    def test_import_map_before_any_module(self):
        """Firefox ignores an import map that comes after a module load has started (the xiangqi site, 2026-12-02)."""
        for p in pages():
            text = p.read_text(encoding="utf-8")
            first = re.search(r'<script\b[^>]*type="module"|<link\b[^>]*rel="modulepreload"', text)
            imap = text.find('<script type="importmap"')
            if first:
                self.assertTrue(0 <= imap < first.start(), p.relative_to(OUT))

    def test_every_model_page_renders(self):
        for m in build.Catalog().models:
            p = OUT / "parts" / m["id"] / "index.html"
            text, doc = p.read_text(encoding="utf-8"), parsed(p)
            with self.subTest(m["id"]):
                self.assertIn("<h1>%s</h1>" % build.esc(m["title"]), text)
                for x in m["views"]:
                    self.assertTrue((OUT / "img" / m["id"] / ("%s.webp" % x["id"])).is_file(), x["id"])
                self.assertTrue((OUT / "img" / m["id"] / "card.webp").is_file())
                for v in m["variants"]:
                    self.assertIn("%s × %s × %s mm" % tuple(build.mm(s) for s in v["size"]), text, "the outside size")
                    for f in (v["stl"], v["step"]):
                        self.assertIn('href="../../files/%s"' % f, text)
                    self.assertTrue((OUT / v["glb"]).is_file())
                for c in m["coupons"]:
                    for f in c["files"]:
                        self.assertIn('href="../../files/%s"' % f, text)
                for check in m["checks"]:
                    self.assertIn(build.inline(check), text)
                self.assertTrue(any("poster" in (i.get("class") or "") for i in doc.imgs))
                for i in doc.imgs:
                    self.assertIn("alt", i)
                    self.assertTrue(i.get("width") and i.get("height"), i.get("src"))
                self.assertTrue(all(i["alt"].strip() for i in doc.imgs), "a picture on a part's page without words")

    def test_downloads_are_the_repositorys_files(self):
        for f in build.Catalog().files():
            self.assertEqual((OUT / "files" / f).read_bytes(), (ROOT / f).read_bytes(), f)
        shipped = {str(p.relative_to(OUT / "files")) for p in (OUT / "files").rglob("*") if p.is_file()}
        self.assertEqual(sorted(shipped - HELD), [], "a download neither git nor the models lock holds")
        self.assertFalse(any("/slice/" in s for s in shipped))

    def test_standards_page_is_standards_md(self):
        md = (ROOT / "STANDARDS.md").read_text(encoding="utf-8")
        page = (OUT / "standards" / "index.html").read_text(encoding="utf-8")
        for h in re.findall(r"^#+\s+(.*)$", md, re.M):
            self.assertIn(build.inline(h), page)
        for row in re.findall(r"^\|([^|\n]+)\|", md, re.M):
            cell = row.strip()
            if not re.fullmatch(r":?-+:?", cell):
                self.assertIn(build.inline(cell), page)

    def test_sizes_within_budget(self):
        total = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
        print("\nsite: %.1f MB, %d files" % (total / 1e6, sum(1 for p in OUT.rglob("*") if p.is_file())), file=sys.stderr)
        self.assertLess(total, BUDGET_MB * 1e6)
        for p in (OUT / "img").rglob("*.webp"):
            limit = LIMITS_KB["drawer" if p.parent.name == "drawer" else "views"]
            self.assertLess(p.stat().st_size, limit * 1000, p.relative_to(OUT))
        for p in (OUT / "glb").glob("*.glb"):
            self.assertLess(p.stat().st_size, LIMITS_KB["glb"] * 1000, p.relative_to(OUT))
        for p in (SITE / "img").rglob("*"):
            self.assertIn(p.suffix, ("", ".webp"), "only web pictures under site/img: %s" % p)
        for p in (SITE / "glb").glob("*.glb"):
            self.assertIn(b"KHR_draco_mesh_compression", p.read_bytes()[:8000], "not Draco-compressed: %s" % p.name)

    def test_public(self):
        """No home folders and no github.io address (the site lives at its own domain)."""
        for p in OUT.rglob("*"):
            if p.suffix in (".html", ".js", ".css", ".json", ".md"):
                text = p.read_text(encoding="utf-8")
                self.assertIsNone(re.search(r"/(Users|home)/[A-Za-z]", text), p.relative_to(OUT))
                self.assertNotIn("alexnodeland.github.io", text, p.relative_to(OUT))


if __name__ == "__main__":
    unittest.main(verbosity=1)
