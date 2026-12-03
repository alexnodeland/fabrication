# Gridfinity

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](../../LICENSE)
[![Built with FreeCAD](https://img.shields.io/badge/built%20with-FreeCAD%201.x-orange.svg)](https://www.freecad.org)
[![Gridfinity](https://img.shields.io/badge/system-Gridfinity-lightgrey.svg)](https://gridfinity.xyz)

![The X2D hotend and sock holders, loaded: three nozzle socks and two hotends](x2d/render/hotend-and-sock-bins.webp)

Gridfinity bins designed in code: each is a FreeCAD script that builds the part, checks it against the Gridfinity
standard and its own fits, and writes STL and STEP. Printed on a Bambu Lab X2D, sliced by Bambu Studio's command
line. Every number has a reason, written next to it.

| Project | What it is |
|---------|------------|
| [`bins/`](bins/) | Plain open bins of any size: 6 x 2 mm magnets pressed into the feet, and a stacking lip that grips the bin stacked on it |
| [`trays/`](trays/) | A stackable 6x5 project tray whose Gridfinity sockets take 3U bins and still stack, after the MakerTray's layout |
| [`electronics/`](electronics/) | An electronics bench: resistor bins with label shelves, a breadboard holder, jumper wire holders, a pin board |
| [`x2d/`](x2d/) | Gridfinity parts for the Bambu Lab X2D and its spares. So far: 2x1x3U holders for two quick-swap hotends and three silicone nozzle socks |
| [`STANDARDS.md`](../../STANDARDS.md) | What every bin here follows: the grid, the sizes we use, magnets, stacking, printing |
| [`site/`](../../site/) | The website, [workshop.alexnodeland.com](https://workshop.alexnodeland.com): a library of every model, with its pictures, a 3D view, its numbers, checks and downloads, built from [`site/catalog.toml`](../../site/catalog.toml) |

## Print one

Download them from each model's page on [workshop.alexnodeland.com](https://workshop.alexnodeland.com): `.stl` and `.step`
for any slicer, and `.3mf` projects ready for Bambu Studio (X2D, Textured PEI, PLA). Git doesn't hold them: they are
a release's assets, pinned by [`site/models.lock.json`](../../site/models.lock.json). Print flat on the feet, without supports: every cavity opens upward and every
overhang is 45 degrees or less.

## Build one

You need [FreeCAD](https://www.freecad.org) 1.x for the models, and [Bambu Studio](https://bambulab.com/en/download/studio)
for `bins/slice.sh`. From the repository's root:

```sh
make bins                                   # the default bin, 1x1x3U with magnets, and its checks
NX=3 NY=1 NU=3 LIP_FIT=0.05 make bins       # another size and stacking fit
make x2d                                    # the X2D parts
make trays                                  # the trays
make electronics                            # the electronics parts
make models                                 # every model we use, each with its checks
make check                                  # the repository's gates, the pinned model files and the website's test
make serve                                  # the website, built into _site/, on http://localhost:8000
```

Working on it with [Claude Code](https://claude.com/claude-code)? [`CLAUDE.md`](CLAUDE.md) and
[`.claude/`](../../.claude/) set it up: the workshop plugin, from this repository's marketplace, for modelling,
slicing and printing, and a skill for adding a part.

Each build writes its checks to `out/report.json` and exits non-zero if any fails: the outline and lip against the
standard, wall thicknesses, the magnet holes' grip, each STL one watertight body. `FREECADCMD` points at another
FreeCAD (macOS's is the default).

## Credits

[Gridfinity](https://gridfinity.xyz) is Zack Freedman's open storage system. The feet, stacking lip and magnet holes
follow kennetek's [gridfinity-rebuilt-openscad](https://github.com/kennetek/gridfinity-rebuilt-openscad). Both are
MIT. See [NOTICE](../../NOTICE).

## License

[MIT](../../LICENSE).
