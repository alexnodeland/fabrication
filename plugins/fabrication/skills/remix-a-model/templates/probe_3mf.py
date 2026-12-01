"""Read the meshes out of a 3MF (Bambu Studio, Orca, PrusaSlicer or any other) and print what you need to rebuild them.

    python3 -I probe_3mf.py model.3mf                  # every object: name, size, volume, closed or not
    python3 -I probe_3mf.py model.3mf --values         # + the distinct X, Y and Z values of its vertices
    python3 -I probe_3mf.py model.3mf --stl outdir     # + one binary STL per object, in the probe's frame

Standard library only. Coordinates are in the object's own frame (component transforms applied, the plate
placement left out), shifted so the object's bounding-box minimum is 0,0,0. A flat-faced model's features sit
on a few planes, so the distinct values are its feature coordinates: slot edges, wall faces, floor heights.
"""

import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile

CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
PROD = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
IDENTITY = [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]


def matrix(s):
    return [float(x) for x in s.split()] if s else IDENTITY


def apply(t, v):
    """3MF transforms are row vectors: m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32."""
    x, y, z = v
    return (x * t[0] + y * t[3] + z * t[6] + t[9],
            x * t[1] + y * t[4] + z * t[7] + t[10],
            x * t[2] + y * t[5] + z * t[8] + t[11])


def compose(a, b):
    """The transform that applies a, then b."""
    rows = [apply(b, (a[0], a[1], a[2])), apply(b, (a[3], a[4], a[5])), apply(b, (a[6], a[7], a[8]))]
    origin = apply(b, (0.0, 0.0, 0.0))
    rows = [tuple(r[i] - origin[i] for i in range(3)) for r in rows]
    return [*rows[0], *rows[1], *rows[2], *apply(b, (a[9], a[10], a[11]))]


class Package:
    def __init__(self, path):
        self.zip = zipfile.ZipFile(path)
        self.roots = {}
        self.names, self.part_names = self._bambu_names()

    def root(self, part):
        part = part.lstrip("/")
        if part not in self.roots:
            self.roots[part] = ET.fromstring(self.zip.read(part))
        return self.roots[part]

    def objects(self, part):
        return {o.get("id"): o for o in self.root(part).iter(CORE + "object")}

    def _bambu_names(self):
        """Object and part names, from Bambu Studio's and Orca's Metadata/model_settings.config when present."""
        try:
            cfg = ET.fromstring(self.zip.read("Metadata/model_settings.config"))
        except KeyError:
            return {}, {}
        names, parts = {}, {}
        for o in cfg.findall("object"):
            meta = {m.get("key"): m.get("value") for m in o.findall("metadata")}
            names[o.get("id")] = meta.get("name")
            for p in o.findall("part"):
                pm = {m.get("key"): m.get("value") for m in p.findall("metadata")}
                parts[(o.get("id"), p.get("id"))] = pm.get("name")
        return names, parts

    def parts(self, part, oid):
        """An object's top-level parts as (name, triangles): one for a plain mesh, one per component otherwise."""
        obj = self.objects(part)[oid]
        comps = obj.find(CORE + "components")
        if obj.find(CORE + "mesh") is not None or comps is None:
            return [(None, self.flatten(part, oid))]
        out = []
        for c in comps:
            sub = c.get(PROD + "path") or "/" + part.lstrip("/")
            name = self.part_names.get((oid, c.get("objectid"))) or f"part {c.get('objectid')}"
            out.append((name, self.flatten(sub, c.get("objectid"), matrix(c.get("transform")))))
        return out

    def flatten(self, part, oid, t=IDENTITY, depth=0):
        """Every triangle of an object, its components followed into other model files, in the object's frame."""
        assert depth < 16, "component nesting too deep"
        obj = self.objects(part)[oid]
        mesh = obj.find(CORE + "mesh")
        if mesh is not None:
            vs = [apply(t, (float(v.get("x")), float(v.get("y")), float(v.get("z"))))
                  for v in mesh.find(CORE + "vertices")]
            return [(vs[int(tr.get("v1"))], vs[int(tr.get("v2"))], vs[int(tr.get("v3"))])
                    for tr in mesh.find(CORE + "triangles")]
        tris = []
        comps = obj.find(CORE + "components")
        for c in comps if comps is not None else []:
            sub = c.get(PROD + "path") or "/" + part.lstrip("/")
            tris += self.flatten(sub, c.get("objectid"), compose(matrix(c.get("transform")), t), depth + 1)
        return tris


def stats(tris):
    pts = [p for tri in tris for p in tri]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    vol = 0.0
    edges = {}
    for a, b, c in tris:
        vol += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
        for e in ((a, b), (b, c), (c, a)):
            key = tuple(sorted((tuple(round(x, 6) for x in e[0]), tuple(round(x, 6) for x in e[1]))))
            edges[key] = edges.get(key, 0) + 1
    closed = all(n == 2 for n in edges.values())
    return lo, hi, abs(vol), closed


def distinct(tris, lo, axis, places=4):
    counts = {}
    for tri in tris:
        for p in tri:
            v = round(p[axis] - lo[axis], places)
            counts[v] = counts.get(v, 0) + 1
    return sorted(counts.items())


def write_stl(path, tris, lo):
    with open(path, "wb") as fh:
        fh.write(b"probe_3mf".ljust(80, b"\0") + struct.pack("<I", len(tris)))
        for tri in tris:
            fh.write(struct.pack("<3f", 0, 0, 0))
            for p in tri:
                fh.write(struct.pack("<3f", *(p[i] - lo[i] for i in range(3))))
            fh.write(b"\0\0")


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    pkg = Package(argv[0])
    show_values = "--values" in argv
    stl_dir = argv[argv.index("--stl") + 1] if "--stl" in argv else None
    model = "3D/3dmodel.model"
    build = pkg.root(model).find(CORE + "build")
    for item in build.findall(CORE + "item"):
        oid = item.get("objectid")
        parts = pkg.parts(model, oid)
        tris = [t for _, ts in parts for t in ts]
        lo, hi, vol, closed = stats(tris)
        name = pkg.names.get(oid) or f"object_{oid}"
        if len(parts) == 1:
            print(f"object {oid} '{name}': {len(tris)} triangles, {'closed' if closed else 'NOT closed'}, "
                  f"{vol:.1f} mm3")
        else:
            print(f"object {oid} '{name}': {len(parts)} parts, {len(tris)} triangles")
            for pname, ts in parts:
                _, _, pvol, pclosed = stats(ts)
                print(f"  part '{pname}': {len(ts)} triangles, {'closed' if pclosed else 'NOT closed'}, {pvol:.1f} mm3")
        print(f"  size {hi[0] - lo[0]:.4f} x {hi[1] - lo[1]:.4f} x {hi[2] - lo[2]:.4f} mm; "
              f"its frame's minimum was {lo[0]:.4f}, {lo[1]:.4f}, {lo[2]:.4f}")
        print(f"  plate placement: {item.get('transform') or 'none'}")
        if show_values:
            for axis, label in enumerate("XYZ"):
                vals = distinct(tris, lo, axis)
                print(f"  {label}: {len(vals)} distinct values (value x vertices)")
                print("    " + ", ".join(f"{v:g}x{n}" for v, n in vals))
        if stl_dir:
            os.makedirs(stl_dir, exist_ok=True)
            safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", re.sub(r"(?i)\.stl$", "", name)).strip("_") or f"object_{oid}"
            path = os.path.join(stl_dir, f"{oid}-{safe}.stl")
            write_stl(path, tris, lo)
            print(f"  wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
