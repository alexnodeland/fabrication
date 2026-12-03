# Gridfinity models: notes for Claude

Gridfinity bins, trays, electronics parts and X2D holders, each modelled in code by a FreeCAD script that builds the
part, checks it and writes STL and STEP, then sliced and printed on an X2D. The repository's rules are in
[AGENTS.md](../../AGENTS.md); read [STANDARDS.md](../../STANDARDS.md) before changing any part: it is what every bin
here follows, and why.

## Layout

| Path | What's there |
|------|--------------|
| `bins/` | `build.py`, the plain bin (`NX`, `NY`, `NU`, `MAGNETS`, `LIP_FIT`, `COUPON`, `MARK` in the environment); `slice.sh`, time, grams and plate projects through Bambu Studio's CLI (`trays/` uses it too) |
| `trays/` | `build.py`, the 6x5 project tray (Gridfinity feet under every cell; sockets that take 3U bins and still stack); `render/` |
| `electronics/` | One script per family (`resistors.py`, `breadboards.py`, ...), each importing `lib/gridfinity.py`; checks in `out/<script>.json` |
| `lib/` | `gridfinity.py`: the envelope, our lip, the pocket, corner magnets and the shared checks, for new builds (bins/ and trays/ keep their own copies) |
| `x2d/` | The X2D hotend and sock holders; `render/` has their Blender renders; `out/ref/` the stand-in models of the contents |
| `Makefile` | The builds; the repository's Makefile runs them (`make models`, `make bins`, ...) |

## Tools

The fabrication plugin is enabled in this repository: use its skills (`gridfinity`, `freecad-build`,
`fits-and-tolerances`, `design-for-fdm`, `bambu-cli-slicing`, `keep-project-settings`, `print-a-plate`,
`watch-a-print`, `render-and-review`) and its Bambu Studio server. Adding a part here: the `add-a-part` skill. From
the repository's root:

```sh
make models       # every bin we use, the X2D holders, the trays and the electronics parts, each with its checks
make bins         # one bin; NX=3 NY=1 NU=3 LIP_FIT=0.05 make bins for another
make x2d          # the X2D holders
make trays        # the trays
make electronics  # the electronics parts
```

`freecadcmd` may print nothing when its output goes to a file: read the project's `out/report.json`. Each build exits
non-zero when a check fails, so `make` stops there. freecadcmd also exits 0 on an uncaught exception: every build ends
in a guard that turns one into a failure (`gf.run`, or a `try` around `main()`).

## Rules for these models

1. **The Gridfinity envelope never changes.** The feet stay standard so every part fits any baseplate. Stacking fit
   is the lip's job (`LIP_FIT`), never the feet's.
2. **Feet are solid.** Nothing is hollowed from the plate side: a 39 mm ceiling over a hollow foot sagged into strings
   (the tray's v3, 2026-12-03). The tray's build checks the bottom is whole on the plate and nothing flat wider than
   8 mm prints over air.
3. **What a bin holds sets its pockets**, with stand-ins of the contents seated by boolean overlap in the build.
