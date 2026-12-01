"""Measure an object's silhouette in a product photo on a plain light background, scaled by one known length.

    python3 -I silhouette.py photo.png --known-mm 49.2                 # the object's full extent along X is 49.2 mm
    python3 -I silhouette.py photo.png --known-mm 49.2 --along y       # ... along Y instead
    python3 -I silhouette.py photo.png --known-px 812 --known-mm 49.2  # scale from a length you measured yourself
    options: --threshold 200 (grey level, 0-255: darker is object) --crop x0,y0,x1,y1 --tol 3 (px) --min-run 4 (px)

Needs Pillow (`uv run --with pillow python silhouette.py ...` if python3 lacks it).
It prints the scale, the object's box in mm, and the silhouette as segments along the axis, counted from the
image's left edge (--along x) or top edge (--along y). Where the width across changes by more than --tol
pixels, a new segment starts. A turned or stepped part (a hotend, a pin, a knob) reads straight off it: each
segment's length and width are a length and a diameter.
Every number it prints is an estimate: say so next to the parameter it becomes.
"""

import sys

from PIL import Image


def arg(argv, name, default=None, cast=str):
    return cast(argv[argv.index(name) + 1]) if name in argv else default


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    img = Image.open(argv[0]).convert("L")
    crop = arg(argv, "--crop")
    if crop:
        img = img.crop(tuple(int(v) for v in crop.split(",")))
    threshold = arg(argv, "--threshold", 200, int)
    along = arg(argv, "--along", "x")
    tol = arg(argv, "--tol", 3, int)
    min_run = arg(argv, "--min-run", 4, int)
    w, h = img.size
    px = img.load()
    if along == "y":  # measure along Y by reading the image transposed
        get, n_along, n_across = (lambda a, c: px[c, a]), h, w
    else:
        get, n_along, n_across = (lambda a, c: px[a, c]), w, h

    spans = []  # per station along the axis: (first, last) dark pixel across, or None
    for a in range(n_along):
        dark = [c for c in range(n_across) if get(a, c) < threshold]
        spans.append((dark[0], dark[-1]) if dark else None)
    hit = [i for i, s in enumerate(spans) if s]
    if not hit:
        print("no pixel darker than the threshold: raise --threshold or check the crop")
        return 1
    a0, a1 = hit[0], hit[-1]
    length_px = a1 - a0 + 1
    c0 = min(s[0] for s in spans if s)
    c1 = max(s[1] for s in spans if s)
    known_mm = arg(argv, "--known-mm", None, float)
    known_px = arg(argv, "--known-px", length_px, float)
    if known_mm is None:
        print("give --known-mm: a length you know, along the axis")
        return 2
    mm = known_mm / known_px
    print(f"image {w} x {h} px; object spans {length_px} px along {along}, {c1 - c0 + 1} px across")
    print(f"scale {mm:.5f} mm/px ({1 / mm:.2f} px/mm); one pixel is the resolution of every number below")
    print(f"object box: {length_px * mm:.2f} mm along {along} x {(c1 - c0 + 1) * mm:.2f} mm across")

    def across(span):
        return span[1] - span[0] + 1 if span else 0

    segs = []
    start = a0
    for a in range(a0 + 1, a1 + 2):
        cur = spans[a] if a <= a1 else None
        if cur is None or abs(across(cur) - across(spans[a - 1])) > tol:
            segs.append((start, a - 1))
            start = a
    print(f"\nsegments (runs of at least {min_run} px; widths change by more than {tol} px between them):")
    print(f"{'from mm':>8} {'to mm':>8} {'length':>8} {'width':>8} {'w start':>8} {'w end':>8} {'centre':>8}")
    for s, e in segs:
        if e - s + 1 < min_run:
            continue
        ws = [spans[a][1] - spans[a][0] + 1 for a in range(s, e + 1) if spans[a]]
        cs = [(spans[a][0] + spans[a][1]) / 2 for a in range(s, e + 1) if spans[a]]
        if not ws:
            continue
        width = sorted(ws)[len(ws) // 2]
        centre = sorted(cs)[len(cs) // 2] - c0
        print(f"{(s - a0) * mm:8.2f} {(e - a0 + 1) * mm:8.2f} {(e - s + 1) * mm:8.2f} {width * mm:8.2f} "
              f"{ws[0] * mm:8.2f} {ws[-1] * mm:8.2f} {centre * mm:8.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
