# Gridfinity

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Built with FreeCAD](https://img.shields.io/badge/built%20with-FreeCAD%201.x-orange.svg)](https://www.freecad.org)
[![Gridfinity](https://img.shields.io/badge/system-Gridfinity-lightgrey.svg)](https://gridfinity.xyz)

![The X2D holders, loaded: three nozzle socks and two hotends](x2d-holders/render/hotend-and-sock-bins.png)

Gridfinity bins designed in code: each is a FreeCAD script that builds the part, checks it against the Gridfinity
standard and its own fits, and writes STL and STEP. Printed on a Bambu Lab X2D, sliced by Bambu Studio's command
line. Every number has a reason, written next to it.

| Project | What it is |
|---------|------------|
| [`bins/`](bins/) | Plain open bins of any size: 6 x 2 mm magnets pressed into the feet, and a stacking lip that grips the bin stacked on it |
| [`x2d-holders/`](x2d-holders/) | Two 2x1x3U holders for Bambu Lab X2D spares: two quick-swap hotends, and three silicone nozzle socks |
| [`STANDARDS.md`](STANDARDS.md) | What every bin here follows: the grid, the sizes we use, magnets, stacking, printing |

## Print one

The models are in each project's `out/`: `.stl` and `.step` for any slicer, and `.3mf` projects ready for Bambu
Studio (X2D, Textured PEI, PLA). Print flat on the feet, without supports: every cavity opens upward and every
overhang is 45 degrees or less.

## Build one

You need [FreeCAD](https://www.freecad.org) 1.x for the models, and [Bambu Studio](https://bambulab.com/en/download/studio)
for `bins/slice.sh`.

```sh
make bins                                   # the default bin, 1x1x3U with magnets, and its checks
NX=3 NY=1 NU=3 LIP_FIT=0.10 make bins       # another size and stacking fit
make x2d                                    # the X2D holders
make check                                  # lint, then every build with its checks
```

Each build writes its checks to `out/report.json` and exits non-zero if any fails: the outline and lip against the
standard, wall thicknesses, the magnet holes' grip, each STL one watertight body. `FREECADCMD` points at another
FreeCAD (macOS's is the default).

## Credits

[Gridfinity](https://gridfinity.xyz) is Zack Freedman's open storage system. The feet, stacking lip and magnet holes
follow kennetek's [gridfinity-rebuilt-openscad](https://github.com/kennetek/gridfinity-rebuilt-openscad). Both are
MIT. See [NOTICE](NOTICE).

## License

[MIT](LICENSE).
