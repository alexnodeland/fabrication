"""Build the website into _site/: the library, a page per model, the standards, the about page and a 404.

    python3 site/build.py            # from the repository's root; `make site` does the same
    python3 site/build.py --out DIR  # somewhere else

Standard library only (Python 3.11+), so GitHub's runner builds it without FreeCAD or Blender. It reads:

- site/catalog.toml, the words and grouping (one source of truth);
- each model's STL (its outside size, from the mesh's bounding box) and 3MF projects (print time, grams and filament,
  from the slice info Bambu Studio writes into them);
- site/reports.json, the builds' checks and measurements (site/reports.py collects it after each build);
- STANDARDS.md, rendered to the standards page, so the standards stay one document;
- site/templates/, site/assets/, site/vendor/, and the committed pictures and 3D models (site/img/, site/glb/), which
  site/render.py makes in Blender.

Downloads are served from the site itself: every file a model lists is copied to files/<its path in the repository>,
and only files git tracks (`git ls-files`), so slicer leftovers under out/ never ship.
"""

import argparse
import hashlib
import html
import json
import math
import pathlib
import re
import shutil
import string
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

import tomllib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
PITCH, GAP, UNIT_H, LIP_H, STACK_OVER_RIM = 42.0, 0.5, 7.0, 4.4, 0.15  # the Gridfinity numbers (lib/gridfinity.py)
THREE = "vendor/three-0.170.0"
esc = html.escape


# --- what the repository holds -----------------------------------------------------------------------------------------

def tracked():
    """Every file git tracks, as repository paths."""
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return {p for p in out.decode().split("\0") if p}


def pinned():
    """The model files site/models.lock.json pins, as repository paths: build outputs kept out of git and published
    as a release's assets (scripts/models_release.py fetches them into place)."""
    lock = SITE / "models.lock.json"
    return set(json.loads(lock.read_text(encoding="utf-8"))["files"]) if lock.exists() else set()


_stl = {}


def stl_info(rel):
    """A binary STL's bounding box (mm), solid volume (cm3) and triangle count."""
    if rel not in _stl:
        data = (ROOT / rel).read_bytes()
        n = struct.unpack_from("<I", data, 80)[0]
        if 84 + 50 * n != len(data):
            raise ValueError("%s: not a binary STL" % rel)
        lo, hi, vol = [math.inf] * 3, [-math.inf] * 3, 0.0
        for t in struct.iter_unpack("<12fH", data[84:]):
            a, b, c = t[3:6], t[6:9], t[9:12]
            for k in range(3):
                lo[k] = min(lo[k], a[k], b[k], c[k])
                hi[k] = max(hi[k], a[k], b[k], c[k])
            vol += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                    + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
        _stl[rel] = {"size": [round(hi[k] - lo[k], 2) for k in range(3)], "min": [round(x, 2) for x in lo],
                     "volume_cm3": round(abs(vol) / 1000, 2), "triangles": n}
    return _stl[rel]


def slice_info(rel):
    """What Bambu Studio's slicer wrote into a 3MF project: seconds, grams, the objects on the plate and the filament."""
    with zipfile.ZipFile(ROOT / rel) as z:
        root = ET.fromstring(z.read("Metadata/slice_info.config"))
    plate = root.find("plate")
    meta = {m.get("key"): m.get("value") for m in plate.findall("metadata")}
    objects = [o.get("name") for o in plate.findall("object")]
    filament = [{"type": f.get("type"), "colour": f.get("color"), "grams": float(f.get("used_g") or 0)}
                for f in plate.findall("filament")]
    return {"seconds": int(float(meta["prediction"])), "grams": float(meta["weight"]), "objects": objects,
            "filament": filament}


def duration(s):
    m = round(s / 60)
    return "%d min" % m if m < 60 else ("%d h" % (m // 60) + (" %d min" % (m % 60) if m % 60 else ""))


def mm(x):
    return ("%.2f" % x).rstrip("0").rstrip(".")


# --- Markdown, the little the catalog and STANDARDS.md use ------------------------------------------------------------

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def inline(text, link=lambda u: u):
    """Inline Markdown on escaped text: `code`, **bold**, *em*, [links](url)."""
    out, parts = [], re.split(r"(`[^`]+`)", text)
    for i, p in enumerate(parts):
        if i % 2:
            out.append("<code>%s</code>" % esc(p[1:-1]))
            continue
        p = esc(p, quote=False)
        p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
        p = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", p)
        p = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: '<a href="%s">%s</a>' % (esc(link(html.unescape(m.group(2)))), m.group(1)), p)
        out.append(p)
    return "".join(out)


def markdown(text, link=lambda u: u, shift=0):
    """Block Markdown: headings (shifted down `shift` levels), paragraphs, lists with continuation lines, tables and
    fenced code. Enough for STANDARDS.md and the catalog's descriptions; anything else reads as a paragraph."""
    lines, out, i = text.strip("\n").split("\n"), [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append("<pre><code>%s</code></pre>" % esc("\n".join(lines[i + 1:j])))
            i = j + 1
        elif m := re.match(r"(#{1,6})\s+(.*)", line):
            n = min(6, len(m.group(1)) + shift)
            out.append('<h%d id="%s">%s</h%d>' % (n, slug(m.group(2)), inline(m.group(2), link), n))
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            out.append('<div class="table"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
                "".join('<th scope="col">%s</th>' % inline(c, link) for c in head),
                "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c, link) for c in r) for r in body)))
        elif re.match(r"\s*([-*]|\d+\.)\s", line):
            ordered = bool(re.match(r"\s*\d+\.", line))
            items = []
            while i < len(lines) and (re.match(r"\s*([-*]|\d+\.)\s", lines[i]) or (lines[i].startswith("  ") and items)):
                m = re.match(r"\s*([-*]|\d+\.)\s+(.*)", lines[i])
                if m and not lines[i].startswith("    "):
                    items.append(m.group(2))
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            tag = "ol" if ordered else "ul"
            out.append("<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % inline(t, link) for t in items), tag))
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#{1,6}\s|\||```|\s*([-*]|\d+\.)\s)", lines[i]):
                para.append(lines[i].strip())
                i += 1
            out.append("<p>%s</p>" % inline(" ".join(para), link))
    return "\n".join(out)


# --- the catalog, resolved: every number from the files and reports -------------------------------------------------

class Catalog:
    def __init__(self):
        self.data = tomllib.loads((SITE / "catalog.toml").read_text(encoding="utf-8"))
        self.reports = json.loads((SITE / "reports.json").read_text(encoding="utf-8"))
        self.site = self.data["site"]
        self.look = self.data["look"]
        self.collections = self.data["collections"]
        self.families = self.data["families"]
        for f in self.families:  # every family belongs to one collection
            f["collection_title"] = next(c["title"] for c in self.collections if c["id"] == f["collection"])
        self.credits = self.data["credits"]
        self.models = [self.resolve(m) for m in self.data["models"]]
        self.by_id = {m["id"]: m for m in self.models}

    def gh(self, path, kind="blob"):
        return "https://github.com/%s/%s/%s/%s" % (self.site["repo"], kind, self.site["branch"], path)

    def holds(self, v, dims):
        def get(path):
            o = dims
            for k in path.split("."):
                o = o[int(k)] if isinstance(o, list) else o[k]
            return mm(o) if isinstance(o, float) else str(o)
        return re.sub(r"\{([\w.]+)\}", lambda m: get(m.group(1)), v.get("holds", ""))

    def resolve(self, m):
        m = dict(m)
        defaults = self.data["defaults"]["print"]
        m["print"] = dict(defaults, **m.get("print", {}))
        m["viewer"] = dict({"stack": False, "magnets": False}, **m.get("viewer", {}))
        plates = []
        for p in m.get("plates", []):
            info = slice_info(p["file"])
            plates.append(dict(p, **info, count=sum(p["holds"].values())))
        m["plates"] = plates
        variants = []
        for v in m["variants"]:
            v = dict(v)
            stem = pathlib.Path(v["stl"]).stem
            info = stl_info(v["stl"])
            rep = self.reports.get(stem, {})
            dims = rep.get("dims", {})
            prm = v["params"]
            nu = prm.get("NU")
            lip = "LIP_FIT" in prm
            v["stem"] = stem
            v["stl_info"] = info
            v["report"] = rep
            v["size"] = info["size"]
            v["cells"] = [prm["NX"], prm["NY"]]
            if not v.get("height"):
                v["height"] = "%dU, %s mm%s" % (nu, mm(info["size"][2]), " with the lip" if lip else ", no lip")
            v["lip"] = lip
            v["fit"] = prm.get("LIP_FIT")
            v["holds_text"] = self.holds(v, dims)
            v["magnet_count"] = v.get("magnets", 4 if m["viewer"]["magnets"] else 0)
            if m["viewer"]["stack"]:
                v["stack_z"] = dims.get("stack_z_mm") or round(nu * UNIT_H + STACK_OVER_RIM, 2)
            # print time and grams: from a plate of this variant alone (per copy), else not known for it alone
            v["print"] = None
            for p in plates:
                if list(p["holds"]) == [v["id"]]:
                    v["print"] = {"seconds": p["seconds"] / p["count"], "grams": p["grams"] / p["count"],
                                  "plate": p["file"], "count": p["count"], "note": p.get("note")}
                    break
            v["glb"] = "glb/%s.glb" % stem
            variants.append(v)
        m["variants"] = variants
        m["default_variant"] = next(v for v in variants if v["id"] == m["default"])
        coupons = []
        for c in m.get("coupons", []):
            c = dict(c)
            c["report"] = self.reports.get(pathlib.Path(c["stl"]).stem, {}) if c.get("stl") else {}
            c["plates"] = [dict(file=f, **slice_info(f)) for f in c["files"] if f.endswith(".3mf")]
            coupons.append(c)
        m["coupons"] = coupons
        return m

    def files(self):
        """Every file the library offers for download."""
        out = set()
        for m in self.models:
            for v in m["variants"]:
                out |= {v["stl"], v["step"]}
            out |= {p["file"] for p in m["plates"]}
            for c in m["coupons"]:
                out |= set(c["files"])
        return out

    def unique_checks(self):
        """Every passing check the builds report, each once: a check of one report that several parts share (the X2D
        holders' envelope, a coupon plate on two pages) counts once, the same check on two parts twice."""
        shared = set()  # parts whose report is shared with others (the catalog's {file, match})
        for m in self.data["models"]:
            for e in m["variants"] + m.get("coupons", []):
                if isinstance(e.get("report"), dict):
                    shared.add(pathlib.Path(e["stl"]).stem)
        return {(r["source"], None if stem in shared else stem, c["check"])
                for stem, r in self.reports.items() for c in r["checks"] if c["ok"]}

    def checks(self, m):
        """The build's own checks for a model: (variant or coupon label, [checks])."""
        rows = [(v["label"], v["report"].get("checks", [])) for v in m["variants"]]
        rows += [(c["title"], c["report"].get("checks", [])) for c in m["coupons"] if c["report"]]
        return rows


# --- the pages -----------------------------------------------------------------------------------------------------------

class Site:
    def __init__(self, out):
        self.out = out
        self.cat = Catalog()
        self.tpl = string.Template((SITE / "templates" / "page.html").read_text(encoding="utf-8"))
        self.hashes = {}

    def v(self, rel):
        """A site path with its content hash, so a changed file is fetched again (`?v=`)."""
        if rel not in self.hashes:
            src = self.out / rel
            self.hashes[rel] = hashlib.sha256(src.read_bytes()).hexdigest()[:10]
        return "%s?v=%s" % (rel, self.hashes[rel])

    def write(self, rel, text):
        p = self.out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def copy(self, src, rel):
        p = self.out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, p)

    def page(self, rel, title, body, description=None, current="", head="", image="img/tray-6x5/34.webp"):
        depth = rel.count("/")
        root = "../" * depth
        url = self.cat.site["url"] + (rel[:-len("index.html")] if rel.endswith("index.html") else rel)
        nav = "".join('<a href="%s%s"%s>%s</a>' % (root, href, ' aria-current="page"' if key == current else "", label)
                      for key, href, label in (("library", "./", "Library"), ("standards", "standards/", "Standards"),
                                               ("about", "about/", "About")))
        text = self.tpl.substitute(
            title=esc(title), description=esc(description or self.cat.site["description"]), root=root,
            canonical=esc(url), nav=nav, body=body, head=head, css=root + self.v("assets/site.css"),
            icon=root + self.v("assets/icon.svg"), og_image=esc(self.cat.site["url"] + image),
            repo="https://github.com/" + self.cat.site["repo"], base="", site=esc(self.cat.site["name"]))
        if rel == "404.html":  # served at any missing path: its links resolve from the root, and a skip link can't
            text = text.replace("<head>\n", '<head>\n<base href="/">\n', 1).replace('<a class="skip" href="#main">Skip to the content</a>\n', "")
        self.write(rel, text)

    # -- shared bits

    def footprint(self, cells, cls="fp"):
        """A part's footprint as cells on the grid: one square a cell."""
        nx, ny = cells
        s, g = 10, 1.6
        rects = "".join('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.6"/>' % (i * s + g / 2, j * s + g / 2, s - g, s - g)
                        for i in range(nx) for j in range(ny))
        return '<svg class="%s" viewBox="0 0 %d %d" width="%d" height="%d" aria-hidden="true">%s</svg>' % (
            cls, nx * s, ny * s, nx * s, ny * s, rects)

    def print_line(self, v):
        p = v["print"]
        if not p:
            return None
        each = " each, from a plate of %d" % p["count"] if p["count"] > 1 else ""
        return "%s, %s g%s" % (duration(p["seconds"]), mm(round(p["grams"], 1)), each)

    def img(self, root, model, view, sizes, cls="", alt="", eager=False):
        rel = "img/%s/%s.webp" % (model["id"], view)
        w, h = self.dims(rel)
        return '<img class="%s" src="%s%s" width="%d" height="%d" alt="%s"%s sizes="%s">' % (
            cls, root, self.v(rel), w, h, esc(alt), "" if eager else ' loading="lazy" decoding="async"', sizes)

    def dims(self, rel):
        """A WebP's pixel size, from its header (VP8X, VP8 or VP8L)."""
        b = (self.out / rel).read_bytes()[:40]
        kind = b[12:16]
        if kind == b"VP8X":
            return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
        if kind == b"VP8 ":
            return struct.unpack_from("<H", b, 26)[0] & 0x3FFF, struct.unpack_from("<H", b, 28)[0] & 0x3FFF
        if kind == b"VP8L":
            bits = int.from_bytes(b[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        raise ValueError(rel + ": not a WebP")

    # -- the landing page

    def drawer(self, c, root):
        d = c["drawer"]
        slots = []
        for place in d["places"]:
            mid, vid = place["variant"].split("/")
            m = self.cat.by_id[mid]
            v = next(x for x in m["variants"] if x["id"] == vid)
            nx, ny = v["cells"]
            rel = "img/drawer/%s.webp" % v["stem"]
            w, h = self.dims(rel)
            name = "%s, %s" % (m["title"], v["label"])
            slots.append(
                '<a class="slot%s" href="%sparts/%s/" style="--x:%d;--y:%d;--w:%d;--h:%d">'
                '<img src="%s" width="%d" height="%d" alt="%s" loading="eager" decoding="async">'
                '<span class="tag" aria-hidden="true">%s <b>%s</b></span></a>' % (
                    " east" if place["x"] + nx / 2 > d["cols"] / 2 else "", root, mid, place["x"], place["y"], nx, ny, root + self.v(rel), w, h,
                    esc(name), esc(m["title"]), esc(v["label"])))
        return ('<figure class="drawer" style="--cols:%d;--rows:%d">'
                '<div class="plate" role="group" aria-label="%s as one drawer">%s</div>'
                "<figcaption>Every %s part from straight above, at true scale on a %d x %d baseplate. "
                "Grey is printed; blue is what it holds. Choose one to open it.</figcaption></figure>" % (
                    d["cols"], d["rows"], esc(c["title"]), "".join(slots), esc(c["title"]), d["cols"], d["rows"]))

    def card(self, m, root=""):
        v = m["default_variant"]
        sizes = ", ".join(x["label"] for x in m["variants"])
        line = self.print_line(v)
        meta = ['<span class="sizes">%s</span>' % esc(sizes)]
        meta.append('<span class="time">%s</span>' % esc(line.split(" each")[0] if line else "Not sliced yet"))
        return ('<li class="card" data-family="%s"><a href="%sparts/%s/">'
                '<span class="shot">%s</span>'
                '<span class="name">%s<h3>%s</h3></span><p>%s</p><span class="meta">%s</span></a></li>') % (
            m["family"], root, m["id"], self.img(root, m, "card", "(min-width: 760px) 360px, 92vw", alt=""),
            self.footprint(v["cells"]), esc(m["title"]), esc(m["purpose"]), "".join(meta))

    def families_html(self, families, root, kicker=False):
        out = []
        for f in families:
            ms = [m for m in self.cat.models if m["family"] == f["id"]]
            kick = '<p class="kicker"><a href="%s%s/">%s</a></p>' % (root, f["collection"], esc(f["collection_title"])) if kicker else ""
            out.append('<section class="family" id="%s" data-family="%s" aria-labelledby="h-%s"><header>%s<h2 id="h-%s">%s</h2>'
                       "<p>%s</p></header><ul class=\"cards\">%s</ul></section>" % (
                           f["id"], f["id"], f["id"], kick, f["id"], esc(f["title"]), esc(f["blurb"]),
                           "".join(self.card(m, root) for m in ms)))
        return "".join(out)

    def models_in(self, c):
        return [m for m in self.cat.models if any(f["id"] == m["family"] and f["collection"] == c["id"] for f in self.cat.families)]

    def collection_card(self, c):
        ms = self.models_in(c)
        sizes = sum(len(m["variants"]) for m in ms)
        return ('<li class="card collection"><a href="%s/"><span class="shot">%s</span><span class="name"><h3>%s</h3></span>'
                '<p>%s</p><span class="meta"><span>%d designs, %d sizes</span><span>Open the collection</span></span></a></li>') % (
            c["id"], self.img("", self.cat.by_id[c["image"]], "card", "(min-width: 760px) 560px, 92vw", alt=""), esc(c["title"]),
            esc(c["blurb"]), len(ms), sizes)

    def index(self):
        filters = "".join('<button type="button" aria-pressed="%s" data-filter="%s">%s</button>' % (
            "true" if fid == "all" else "false", fid, esc(t)) for fid, t in [("all", "All")] + [(f["id"], f["title"]) for f in self.cat.families])
        n_checks = len(self.cat.unique_checks())
        n_sizes = sum(len(m["variants"]) for m in self.cat.models)
        body = string.Template((SITE / "templates" / "index.html").read_text(encoding="utf-8")).substitute(
            collections="".join(self.collection_card(c) for c in self.cat.collections),
            families=self.families_html(self.cat.families, "", kicker=True), filters=filters, models=len(self.cat.models),
            sizes=n_sizes, checks=n_checks, files=len(self.cat.files()), library=self.v("assets/library.js"))
        self.page("index.html", "%s: designed in code, checked, printed" % self.cat.site["name"], body, current="library")

    # -- a collection's page

    def collection(self, c):
        root = "../"
        fams = [f for f in self.cat.families if f["collection"] == c["id"]]
        credits = []
        for key in c.get("credits", []):
            cr = self.cat.credits[key]
            what = '<a href="%s">%s</a>' % (esc(cr["url"]), esc(cr["what"])) if cr.get("url") else esc(cr["what"])
            by = ", " + esc(cr["who"]) if cr["who"] != cr["what"] else ""
            lic = " (%s)" % esc(cr["licence"]) if cr.get("licence") else ""
            credits.append("<li>%s%s%s: %s.</li>" % (what, by, lic, esc(cr["how"])))
        body = (
            '<nav class="crumbs" aria-label="Breadcrumb"><a href="%s">Library</a></nav>'
            '<header class="part-head"><h1>%s</h1><p class="purpose">%s</p></header>'
            '<div class="prose collection-about">%s<p>Its parts build on:</p><ul>%s</ul>'
            '<p><a href="%sstandards/">The standards</a> every part here follows.</p></div>'
            '%s<section class="library" aria-label="%s parts">%s</section>') % (
            root, esc(c["title"]), esc(c["blurb"]), markdown(c["description"]), "".join(credits), root,
            self.drawer(c, root) if c.get("drawer") else "", esc(c["title"]), self.families_html(fams, root))
        self.page("%s/index.html" % c["id"], "%s – %s" % (c["title"], self.cat.site["name"]), body, c["blurb"], "library",
                  image="img/%s/card.webp" % c["image"])

    # -- a model's page

    def model(self, m):
        root = "../../"
        fam = next(f for f in self.cat.families if f["id"] == m["family"])
        dv = m["default_variant"]
        link = self.repo_link
        views = [x for x in m["views"]]
        main_view = next((x for x in views if x["id"] == "34"), views[0])

        # the 3D stage: the 3/4 render is its poster until (and unless) WebGL draws the model
        data = {"look": self.cat.look, "viewer": m["viewer"], "default": dv["id"],
                "features": [{"id": f["id"], "label": f["label"], "meshes": f["meshes"]} for f in m.get("features", [])],
                "variants": [{"id": v["id"], "label": v["label"], "glb": root + self.v(v["glb"]),
                              "stack": v.get("stack_z"), "size": v["size"]} for v in m["variants"]],
                "draco": root + THREE + "/examples/jsm/libs/draco/gltf/"}
        toggles = []
        if any(f["id"] == "contents" for f in m.get("features", [])):
            label = next(f["label"] for f in m["features"] if f["id"] == "contents")
            toggles.append('<button type="button" class="tog" data-act="contents" aria-pressed="true">%s</button>' % esc(label))
        if m["viewer"]["stack"]:
            toggles.append('<button type="button" class="tog" data-act="stack" aria-pressed="false">Stacked</button>')
        if any(f["id"] in ("contents", "magnets") for f in m.get("features", [])):
            toggles.append('<button type="button" class="tog" data-act="explode" aria-pressed="false">Exploded</button>')
        picker = ""
        if len(m["variants"]) > 1:
            picker = '<div class="seg" role="radiogroup" aria-label="Size">%s</div>' % "".join(
                '<button type="button" role="radio" data-variant="%s" aria-checked="%s">%s</button>' % (
                    v["id"], "true" if v is dv else "false", esc(v["label"])) for v in m["variants"])
        stage = (
            '<div class="stage" id="stage" data-state="poster">'
            '%s'
            '<p class="loading" id="loading" role="status"></p>'
            '<p class="hint" id="stageKeys">Drag to turn, or use the arrow keys. Plus and minus zoom.</p>'
            '<div class="turns" role="group" aria-label="Turn the model">'
            '<button class="round" type="button" id="turnLeft" aria-label="Turn left" disabled>%s</button>'
            '<button class="round" type="button" id="turnRight" aria-label="Turn right" disabled>%s</button>'
            '<button type="button" class="tog" id="turnOver" aria-pressed="false" disabled>Turn it over</button>'
            "</div></div>"
            '<div class="controls">%s<div class="toggles" role="group" aria-label="Show">%s</div></div>'
            '<script type="application/json" id="part-data">%s</script>'
        ) % (self.img(root, m, main_view["id"], "(min-width: 1000px) 720px, 100vw", "poster", main_view["alt"], eager=True),
             ICON_LEFT, ICON_RIGHT, picker, "".join(toggles), json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))

        # the title block: the default size's numbers, one block a size (the picker shows its own)
        blocks = []
        for v in m["variants"]:
            blocks.append('<dl class="titleblock" data-variant="%s"%s>%s</dl>' % (
                v["id"], "" if v is dv else " hidden", "".join(
                    '<div class="%s"><dt>%s</dt><dd>%s</dd></div>' % (c, esc(k), val) for c, k, val in self.block_rows(m, v))))

        gallery = "".join('<figure>%s<figcaption>%s</figcaption></figure>' % (
            self.img(root, m, x["id"], "(min-width: 1000px) 400px, 92vw", alt=x["alt"]), esc(VIEW_NAMES[x["id"]]))
            for x in views)

        body = (
            '<nav class="crumbs" aria-label="Breadcrumb"><a href="%s">Library</a><span aria-hidden="true">/</span><a href="%s%s/">%s</a>'
            '<span aria-hidden="true">/</span><a href="%s%s/#%s">%s</a></nav>'
            '<header class="part-head"><h1>%s</h1><p class="purpose">%s</p></header>'
            '<div class="part-top"><section class="viewer" aria-label="The model in 3D">%s</section>'
            '<aside class="sheet" aria-label="Numbers">%s<p class="dl-jump"><a class="button" href="#downloads">Downloads</a>'
            '<a class="quiet" href="%s">Source: <code>%s</code></a></p></aside></div>'
            '<section class="gallery" aria-label="Pictures"><h2 class="sr">Pictures</h2>%s</section>'
            '<div class="part-body"><div class="flow">'
            '<section id="what" class="prose"><h2>What it is for</h2>%s</section>'
            '%s%s%s%s%s'
            '</div><nav class="toc" aria-label="On this page"><ul>%s</ul><p><a class="button" href="#downloads">Downloads</a></p></nav></div>'
        ) % (root, root, fam["collection"], esc(fam["collection_title"]), root, fam["collection"], fam["id"], esc(fam["title"]), esc(m["title"]), esc(m["purpose"]), stage, "".join(blocks),
             esc(self.cat.gh(m["source"])), esc(m["source"]), gallery, markdown(m["description"], link),
             self.numbers(m), self.checks(m), self.printing(m), self.downloads(m, root), self.credits(m),
             "".join('<li><a href="#%s">%s</a></li>' % (a, t) for a, t in (
                 ("what", "What it is for"), ("numbers", "Numbers"), ("checks", "Checks it passes"),
                 ("print", "How to print it"), ("downloads", "Downloads"), ("credits", "Credits and licence"))))
        head = ('<script type="importmap">{"imports":{"three":"%s%s/build/three.module.min.js","three/addons/":"%s%s/examples/jsm/"}}</script>'
                '<script type="module" src="%s%s"></script>' % (root, THREE, root, THREE, root, self.v("assets/viewer.js")))
        self.page("parts/%s/index.html" % m["id"], "%s – %s" % (m["title"], self.cat.site["name"]), body, m["purpose"], "library", head,
                  image="img/%s/card.webp" % m["id"])

    def repo_link(self, u):
        if re.match(r"[a-z]+:", u) or u.startswith("#"):
            return u
        path = u.rstrip("/")
        return self.cat.gh(path, "tree" if (ROOT / path).is_dir() else "blob")

    def block_rows(self, m, v):
        rows = [("wide", "Size", esc(v["label"])),
                ("", "Cells", "%d × %d" % tuple(v["cells"]) + self.footprint(v["cells"], "fp inline")),
                ("", "Height", esc(v["height"])),
                ("wide", "Outside", "%s × %s × %s mm" % tuple(mm(x) for x in v["size"]))]
        if v["holds_text"]:
            rows.append(("wide", "Holds", esc(v["holds_text"])))
        rows.append(("", "Magnets", "%d, 6 × 2 mm" % v["magnet_count"] if v["magnet_count"] else "None"))
        rows.append(("", "Stacking fit", ("%s mm a side" % mm(v["fit"])) if v["lip"] else "No lip"))
        line = self.print_line(v)
        rows.append(("wide", "Print", esc(line) if line else "Not sliced yet: no time or weight to give"))
        n = len(v["report"].get("checks", []))
        ok = sum(c["ok"] for c in v["report"].get("checks", []))
        rows.append(("wide", "Checks", '<a href="#checks">%d of %d pass</a>' % (ok, n) if n else "None reported"))
        return rows

    def numbers(self, m):
        vs = m["variants"]
        rows = [("Cells", ["%d × %d" % tuple(v["cells"]) for v in vs]),
                ("Height", [esc(v["height"]) for v in vs]),
                ("Outside (mm)", ["%s × %s × %s" % tuple(mm(x) for x in v["size"]) for v in vs]),
                ("Holds", [esc(v["holds_text"]) or "–" for v in vs]),
                ("Magnets", [str(v["magnet_count"]) if v["magnet_count"] else "None" for v in vs]),
                ("Stacking fit", [("%s mm a side" % mm(v["fit"])) if v["lip"] else "No lip" for v in vs]),
                ("Print time", [duration(v["print"]["seconds"]) if v["print"] else "–" for v in vs]),
                ("Filament", ["%s g" % mm(round(v["print"]["grams"], 1)) if v["print"] else "–" for v in vs]),
                ("Solid volume", ["%s cm³" % mm(v["stl_info"]["volume_cm3"]) for v in vs])]
        rows = [(k, cells) for k, cells in rows if any(c not in ("–",) for c in cells)]
        notes = []
        for v in vs:
            if v["print"] and v["print"].get("note"):
                notes.append("%s: %s" % (v["label"], v["print"]["note"]))
            elif not v["print"] and m["plates"]:
                notes.append("%s: sliced only on a plate shared with other sizes; see How to print it." % v["label"])
        foot = "".join("<p>%s</p>" % esc(n) for n in notes)
        return ('<section id="numbers"><h2>Numbers</h2><div class="table"><table class="nums"><thead><tr><th scope="col"><span class="sr">Measure</span></th>%s</tr></thead>'
                "<tbody>%s</tbody></table></div><div class=\"note\"><p>Outside sizes and volumes are measured from the STL; print times and "
                "filament from the Bambu Studio projects, as sliced for the X2D in PLA.</p>%s</div></section>") % (
            "".join('<th scope="col">%s</th>' % esc(v["label"]) for v in vs),
            "".join('<tr><th scope="row">%s</th>%s</tr>' % (k, "".join("<td>%s</td>" % c for c in cells)) for k, cells in rows), foot)

    def checks(self, m):
        plain = "".join("<li>%s</li>" % inline(c) for c in m["checks"])
        reports = []
        total = passed = 0
        for label, checks in self.cat.checks(m):
            if not checks:
                continue
            total += len(checks)
            passed += sum(c["ok"] for c in checks)
            reports.append("<h3>%s</h3><ul class=\"raw\">%s</ul>" % (esc(label), "".join(
                '<li class="%s"><span class="mark" aria-label="%s"></span><span>%s</span>%s</li>' % (
                    "pass" if c["ok"] else "fail", "Passes" if c["ok"] else "Fails", esc(c["check"]),
                    '<span class="detail">%s</span>' % esc(c["detail"]) if c["detail"] else "") for c in checks)))
        raw = ('<details class="report"><summary>The builds\' own reports: %d of %d checks pass</summary>%s</details>' % (
            passed, total, "".join(reports))) if total else ""
        return ('<section id="checks"><h2>Checks it passes</h2><p>Its build checks every part before it writes the files, '
                'and stops if one fails. In plain words:</p><ul class="checks">%s</ul>%s</section>') % (plain, raw)

    def printing(self, m):
        p = m["print"]
        rows = [("Orientation", p["orientation"]), ("Supports", p["supports"]), ("Plate", p["plate"]),
                ("Material", p["material"]), ("Settings", p["settings"])]
        if p.get("magnets"):
            rows.append(("Magnets", p["magnets"]))
        dl = "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (k, inline(v)) for k, v in rows)
        first = ""
        coupons = [c for c in m["coupons"] if c["id"] not in ("electronics-coupons", "x2d-coupons")] or m["coupons"]
        if p.get("coupon_first"):
            c0, dv = coupons[0], m["default_variant"]
            if c0["plates"] and dv["print"]:
                cost = "It prints in %s with %s g of filament; the %s takes %s." % (
                    duration(c0["plates"][0]["seconds"]), mm(round(c0["plates"][0]["grams"], 1)), esc(dv["label"]), duration(dv["print"]["seconds"]))
            else:
                cost = "It is a small piece of the part, so it costs a fraction of the part's time and filament."
            first = ('<div class="callout"><p><strong>Print the coupon first.</strong> %s %s '
                     '<a href="#coupons">Get it below</a>.</p></div>') % (esc(c0["purpose"]), cost)
        notes = "".join("<li>%s</li>" % inline(n) for n in p.get("notes", []))
        plates = ""
        if m["plates"]:
            plates = ("<h3>The plates we sliced</h3><div class=\"table\"><table><thead><tr><th scope=\"col\">Project</th><th scope=\"col\">On the plate</th>"
                      "<th scope=\"col\">Time</th><th scope=\"col\">Filament</th></tr></thead><tbody>%s</tbody></table></div>") % "".join(
                "<tr><td><code>%s</code>%s</td><td>%s</td><td>%s</td><td>%s g %s</td></tr>" % (
                    esc(pathlib.Path(pl["file"]).name), '<span class="fine">%s</span>' % esc(pl["note"]) if pl.get("note") else "",
                    esc(", ".join("%d × %s" % (n, next(v["label"] for v in m["variants"] if v["id"] == vid)) for vid, n in pl["holds"].items())),
                    duration(pl["seconds"]), mm(round(pl["grams"], 1)),
                    esc(", ".join(f["type"] for f in pl["filament"]))) for pl in m["plates"])
        return '<section id="print"><h2>How to print it</h2>%s<dl class="spec">%s</dl>%s%s</section>' % (
            first, dl, "<ul>%s</ul>" % notes if notes else "", plates)

    def downloads(self, m, root):
        def a(path, kind):
            size = (ROOT / path).stat().st_size
            return '<a class="file" href="%sfiles/%s" download><span class="kind">%s</span><span class="size">%s</span></a>' % (
                root, esc(path), kind, human(size))
        rows = []
        for v in m["variants"]:
            projects = [p for p in m["plates"] if v["id"] in p["holds"]]
            rows.append("<tr><th scope=\"row\">%s</th><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                esc(v["label"]), a(v["stl"], "STL"), a(v["step"], "STEP"),
                " ".join(a(p["file"], "3MF" if len(p["holds"]) == 1 and p["count"] == 1 else "3MF, %d on the plate" % p["count"]) for p in projects) or "–"))
        coupons = ""
        if m["coupons"]:
            items = []
            for c in m["coupons"]:
                files = " ".join(a(f, f.rsplit(".", 1)[1].upper()) for f in c["files"])
                slc = ["%s, %s g" % (duration(p["seconds"]), mm(round(p["grams"], 1))) for p in c["plates"]]
                items.append('<li><h4>%s</h4><p>%s%s%s</p><p class="files">%s</p></li>' % (
                    esc(c["title"]), esc(c["purpose"]), (" Sliced: %s." % "; ".join(slc)) if slc else "",
                    " <em>%s</em>" % esc(c["note"]) if c.get("note") else "", files))
            coupons = '<h3 id="coupons">Coupons</h3><ul class="coupons">%s</ul>' % "".join(items)
        return ('<section id="downloads"><h2>Downloads</h2><p>STL and STEP for any slicer; 3MF projects open in Bambu Studio '
                "ready to print (X2D, Textured PEI, PLA).</p><div class=\"table\"><table class=\"files\"><thead><tr><th scope=\"col\">Size</th>"
                "<th scope=\"col\">Mesh</th><th scope=\"col\">CAD</th><th scope=\"col\">Bambu Studio project</th></tr></thead><tbody>%s</tbody></table></div>%s</section>") % (
            "".join(rows), coupons)

    def credits(self, m):
        items = []
        for key in m["credits"]:
            c = self.cat.credits[key]
            what = '<a href="%s">%s</a>' % (esc(c["url"]), esc(c["what"])) if c.get("url") else esc(c["what"])
            lic = " (%s)" % esc(c["licence"]) if c.get("licence") else ""
            by = esc(c["who"]) if c["who"] != c["what"] else ""
            items.append("<li>%s%s%s: %s.</li>" % (what, ", " + by if by else "", lic, esc(c["how"])))
        return ('<section id="credits"><h2>Credits and licence</h2><p>We designed and built it; it is MIT licensed, like the rest '
                'of the <a href="%s">repository</a>. It builds on:</p><ul>%s</ul>'
                '<p class="source">Its build: <a href="%s"><code>%s</code></a> (<code>%s</code>), and its notes: '
                '<a href="%s"><code>%s</code></a>.</p></section>') % (
            "https://github.com/" + self.cat.site["repo"], "".join(items), esc(self.cat.gh(m["source"])), esc(m["source"]),
            esc(m["make"]), esc(self.cat.gh(m["readme"])), esc(m["readme"]))

    # -- the other pages

    def standards(self):
        text = (ROOT / "STANDARDS.md").read_text(encoding="utf-8")
        title, _, rest = text.partition("\n")

        def link(u):
            fam = u.rstrip("/")
            if fam in {f["id"] for f in self.cat.families}:
                return "../#" + fam
            return self.repo_link(u)
        body = ('<article class="prose standards"><header class="part-head"><h1>%s</h1>'
                '<p class="purpose">Rendered from <a href="%s"><code>STANDARDS.md</code></a> when the site is built, so this page and the '
                "repository say the same thing.</p></header>%s</article>") % (
            inline(title.lstrip("# ")), esc(self.cat.gh("STANDARDS.md")), markdown(rest, link, shift=0))
        self.page("standards/index.html", "Standards – " + self.cat.site["name"], body, "What every part here follows: printing, magnets, and for Gridfinity the grid, the sizes we use and the stacking fit.", "standards")

    def about(self):
        body = string.Template((SITE / "templates" / "about.html").read_text(encoding="utf-8")).substitute(
            repo="https://github.com/" + self.cat.site["repo"], gh=self.cat.gh("site"), part=self.cat.look["part"],
            contents=self.cat.look["contents"])
        self.page("about/index.html", "About – " + self.cat.site["name"], body, "How the parts and this website are made.", "about")

    def notfound(self):
        body = ('<section class="lost"><h1>Nothing in this cell</h1><p>The page you asked for isn\'t here. It may have moved when the '
                'library was rebuilt.</p><p><a class="button" href="./">Open the library</a></p></section>')
        self.page("404.html", "Not found – " + self.cat.site["name"], body)

    def data(self):
        """The resolved catalog, for scripts and a future studio: words, parameters, sizes and every number."""
        def clean(m):
            out = {k: m[k] for k in ("id", "family", "title", "purpose", "source", "default", "viewer", "slots", "features", "parameters", "credits") if k in m}
            out["variants"] = [{"id": v["id"], "label": v["label"], "params": v["params"], "outside_mm": v["size"], "cells": v["cells"],
                                "height": v["height"], "holds": v["holds_text"], "magnets": v["magnet_count"],
                                "stack_z_mm": v.get("stack_z"), "glb": v["glb"], "stl": "files/" + v["stl"], "step": "files/" + v["step"],
                                "print": v["print"] and {"seconds": round(v["print"]["seconds"]), "grams": round(v["print"]["grams"], 2)},
                                "checks": {"pass": sum(c["ok"] for c in v["report"].get("checks", [])), "of": len(v["report"].get("checks", []))}}
                               for v in m["variants"]]
            out["plates"] = [{"file": "files/" + p["file"], "holds": p["holds"], "seconds": p["seconds"], "grams": p["grams"],
                              "filament": p["filament"]} for p in m["plates"]]
            out["coupons"] = [{"id": c["id"], "title": c["title"], "files": ["files/" + f for f in c["files"]]} for c in m["coupons"]]
            return out
        doc = {"site": self.cat.site, "look": self.cat.look, "collections": self.cat.collections, "families": self.cat.families,
               "credits": self.cat.credits,
               "models": [clean(m) for m in self.cat.models]}
        self.write("data/catalog.json", json.dumps(doc, indent=1, ensure_ascii=False) + "\n")

    # -- all of it

    def build(self):
        if self.out.exists():
            shutil.rmtree(self.out)
        self.out.mkdir(parents=True)
        for d in ("assets", "vendor", "img", "glb"):
            shutil.copytree(SITE / d, self.out / d)
        files = self.cat.files()
        held = tracked() | pinned()
        unheld = sorted(files - held)
        if unheld:
            sys.exit("build: the catalog lists files neither git nor the models lock holds: %s" % ", ".join(unheld))
        missing = sorted(f for f in files if not (ROOT / f).is_file())
        if missing:
            sys.exit("build: not here (make models-fetch, or make models): %s" % ", ".join(missing))
        for f in sorted(files):
            self.copy(ROOT / f, "files/" + f)
        self.index()
        for c in self.cat.collections:
            self.collection(c)
        for m in self.cat.models:
            self.model(m)
        self.standards()
        self.about()
        self.notfound()
        self.data()
        (self.out / "CNAME").write_text(self.cat.site["url"].split("//")[1].strip("/") + "\n")
        (self.out / ".nojekyll").write_text("")
        size = sum(p.stat().st_size for p in self.out.rglob("*") if p.is_file())
        print("site: %d models, %d files to download, %.1f MB in %s" % (
            len(self.cat.models), len(files), size / 1e6, self.out.relative_to(ROOT) if self.out.is_relative_to(ROOT) else self.out))


def human(n):
    return "%.0f KB" % (n / 1000) if n < 1e6 else "%.1f MB" % (n / 1e6)


VIEW_NAMES = {"34": "Three quarters, from the front", "top": "From straight above", "under": "Turned over",
              "lineup": "Every size"}
ICON_LEFT = ('<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
             'stroke-linejoin="round" aria-hidden="true"><path d="M15.5 12.5A6 6 0 1 1 15 6.5"/><path d="M16 2.5V7h-4.5"/></svg>')
ICON_RIGHT = ('<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
              'stroke-linejoin="round" aria-hidden="true"><path d="M4.5 12.5A6 6 0 1 0 5 6.5"/><path d="M4 2.5V7h4.5"/></svg>')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "_site"))
    Site(pathlib.Path(ap.parse_args().out).resolve()).build()


if __name__ == "__main__":
    main()
