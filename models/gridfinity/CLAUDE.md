# Gridfinity: notes for Claude

A **public** repository (MIT): Gridfinity bins and Bambu Lab X2D parts, each modelled in code by a FreeCAD script
that builds the part, checks it and writes STL and STEP, then sliced and printed on an X2D. Read
[STANDARDS.md](STANDARDS.md) before changing any part: it is what every bin here follows, and why.

## Layout

| Path | What's there |
|------|--------------|
| `bins/` | `build.py`, the plain bin (`NX`, `NY`, `NU`, `MAGNETS`, `LIP_FIT`, `COUPON`, `MARK` in the environment); `slice.sh`, time, grams and plate projects through Bambu Studio's CLI; `out/` |
| `trays/` | `build.py`, the 6x5 project tray (Gridfinity feet under every cell; sockets that take 3U bins and still stack); `render/` |
| `electronics/` | One script per family (`resistors.py`, `breadboards.py`, ...), each importing `lib/gridfinity.py`; checks in `out/<script>.json` |
| `lib/` | `gridfinity.py`: the envelope, our lip, the pocket, corner magnets and the shared checks, for new builds (bins/ and trays/ keep their own copies) |
| `x2d/` | X2D parts. So far `build.py` builds the hotend and sock holders; `render/` has their Blender renders; `out/ref/` the stand-in models of the contents |
| `site/` | The website (gridfinity.alexnodeland.com): `catalog.toml`, every model's words and grouping; `build.py` makes `_site/` from it, the STLs, 3MFs and `reports.json` (the builds' checks, refreshed by `make`); `render.py` (Blender) its pictures and 3D models; `test_site.py` |
| `STANDARDS.md` | The grid, the sizes we use, magnets, stacking, printing. A change is a dated decision. The website renders it |
| `.claude/` | The fabrication plugin, permissions, and the `add-a-part` skill ([its README](.claude/README.md)) |

## Tools

The [fabrication plugin](https://github.com/alexnodeland/fabrication) is enabled for this repository: use its skills
(`gridfinity`, `freecad-build`, `fits-and-tolerances`, `design-for-fdm`, `bambu-cli-slicing`,
`keep-project-settings`, `print-a-plate`, `watch-a-print`, `render-and-review`) and its Bambu Studio server. Adding a
part here: the `add-a-part` skill.

```sh
make check    # ruff, shellcheck, the scrub, then every bin we use and the X2D parts, each with its checks
make bins     # one bin; NX=3 NY=1 NU=3 LIP_FIT=0.05 make bins for another
make x2d      # the X2D parts
make trays    # the trays
make electronics  # the electronics parts
make site     # the website into _site/; make serve to look at it on localhost; make renders for its pictures (Blender)
```

`freecadcmd` may print nothing when its output goes to a file: read the project's `out/report.json`. Each build exits
non-zero when a check fails, so `make` stops there.

## Rules

1. **The Gridfinity envelope never changes.** The feet stay standard so every part fits any baseplate. Stacking fit
   is the lip's job (`LIP_FIT`), never the feet's.
2. **Every number sits beside its reason**, in a comment or the project's README. Say whether a dimension was
   measured, scaled from a photo, or estimated, and where it came from.
3. **A part is checked by its build:** one valid solid of the right size, the envelope's profiles probed, walls,
   fits (the contents' stand-ins seat with no interference), a watertight STL. A new feature comes with a check that
   proves it.
4. **Coupons when a failed print would waste something.** A bin that comes out loose still works, so we print the
   bin; a pocket for a part that must fit gets a coupon first.
5. **Printing goes through the plugin's `print-a-plate` skill:** a person's go for each print and their word that
   the bed is clear, never a send while a print runs, and the last project's window closed when the next one opens.
6. **This repository is public.** No printer names, people's names, account names, device IDs or home folders in any
   file, `.3mf` projects and STEP headers included: `make scrub` checks for home folders; read the rest yourself.
   Write "we". Credit what we build on in `NOTICE`, and use nothing whose licence doesn't allow it.
7. **`out/` holds what people print:** current parts and the plates we printed. `bins/out` is an allowlist in
   `.gitignore`; slicer logs, flattened Bambu presets and old experiments stay out.
8. **Renders** use colour pairs that are safe for red-green colour blindness (the `render-and-review` skill).
9. **Git:** Conventional Commit subjects, no attribution trailers, `make check` green before anything lands on
   `main`, and no force pushes.
