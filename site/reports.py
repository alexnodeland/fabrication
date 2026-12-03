"""Collect the builds' reports into site/reports.json, the summary the website and its pictures read.

    python3 site/reports.py

Each build writes its checks and measurements to a report under its project's out/ (bins/out/report.json,
electronics/out/<script>.json, ...). Those are gitignored, and the website is built where FreeCAD isn't (GitHub's
runners), so this keeps what the site needs in one committed file: for every part the catalog lists, its checks
and the numbers its build measured. `make` runs it after each build, so a rebuild refreshes it, and the site test
fails when it no longer matches the STLs.

It merges: a part whose report isn't there now (bins/out/report.json holds only the last bin built) keeps its entry.
Parts the catalog no longer lists are dropped. The output is byte-stable (sorted keys, rounded numbers), so a rebuild
of the same parts leaves git clean.
"""

import json
import pathlib
import re

import tomllib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CATALOG = ROOT / "site" / "catalog.toml"
SUMMARY = ROOT / "site" / "reports.json"


def rounded(o):
    """Numbers to 4 places (FreeCAD's sums leave 6.699999999999999), recursively."""
    if isinstance(o, float):
        return round(o, 4)
    if isinstance(o, dict):
        return {k: rounded(v) for k, v in o.items()}
    if isinstance(o, list):
        return [rounded(v) for v in o]
    return o


def wanted(catalog):
    """(stem, report spec) for every variant and coupon whose catalog entry names a report, each part once (a
    coupon two models share is listed by both)."""
    seen = set()
    for m in catalog["models"]:
        for e in m["variants"] + m.get("coupons", []):
            stem = pathlib.Path(e["stl"]).stem if "report" in e else None
            if stem and stem not in seen:
                seen.add(stem)
                yield stem, e["report"]


def extract(report, stem, spec):
    """The checks and numbers for one part out of a build's report, or None when the report isn't about it."""
    match = spec.get("match") if isinstance(spec, dict) else None
    if match:  # one report for several parts, told apart by the checks' names (x2d/build.py)
        checks = [c for c in report["checks"] if re.search(match, c["check"])]
        dims = {}
    elif "parts" in report:  # electronics: each check starts with its part's name
        prefix = stem + ": "
        checks = [dict(c, check=c["check"][len(prefix):]) for c in report["checks"] if c["check"].startswith(prefix)]
        dims = dict(report["parts"].get(stem, {}))
        if "design" in report["parts"]:
            dims["design"] = report["parts"]["design"]
    else:  # one part a report (bins, trays): the report names it
        if (report.get("bin") or report.get("part")) != stem:
            return None
        checks, dims = report["checks"], report.get("dims", {})
    if not checks:
        return None
    return {"checks": [{"check": c["check"], "ok": bool(c["ok"]), "detail": c.get("detail", "")} for c in checks],
            "dims": dims}


def main():
    catalog = tomllib.loads(CATALOG.read_text(encoding="utf-8"))
    old = json.loads(SUMMARY.read_text(encoding="utf-8")) if SUMMARY.exists() else {}
    new, cache, updated = {}, {}, []
    for stem, spec in wanted(catalog):
        src = spec["file"] if isinstance(spec, dict) else spec
        path = ROOT / src
        if src not in cache:
            cache[src] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        got = extract(cache[src], stem, spec) if cache[src] else None
        if got:
            new[stem] = rounded(dict(got, source=src))
            updated.append(stem)
        elif stem in old:
            new[stem] = old[stem]
    text = json.dumps(new, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    if not SUMMARY.exists() or SUMMARY.read_text(encoding="utf-8") != text:
        SUMMARY.write_text(text, encoding="utf-8")
    print("reports: %d parts, %d from reports here now" % (len(new), len(updated)))


if __name__ == "__main__":
    main()
