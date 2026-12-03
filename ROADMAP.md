# Roadmap

Where this repository is going, in the order we mean to do it. Each step lands as its own change.

## What belongs here

Passive printed parts built to our standards: organizers, storage boxes, holders, baseplates, printer accessories,
covers and plugs. The mechanisms we reuse across them: hinges, clasps, the friction stacking lip, magnets, lattices.
The standards themselves, the workshop plugin, and the website.

What doesn't: projects with their own electronics, firmware or software, their own release cycle, or a different
licence (a chess set, a camera). They keep their own repositories, and the website can link to them.

Every model here is ours to share: built from scratch, or from a model whose licence allows sharing a remix, and
credited in [NOTICE](NOTICE). A model that started from someone else's file is rebuilt from scratch first: their
ideas and layout, none of their geometry.

## 1. One repository (done, 2026-12-03)

The plugin's repository, once called `workshop`, became `workshop`, and the Gridfinity models, their standards and their website moved
in with their history. Model files (STL, STEP, 3MF) left git for release assets, so the marketplace stays light to
clone. The website moves to workshop.alexnodeland.com.

## 2. A CAD kernel in the browser (decided, 2026-12-03)

Builders on the website that make any size, any option, in the visitor's browser, from the same code CI checks. We
ported the plain bin and the whole 6x5 tray (826 clipped lattice holes, 22 ribbed magnet holes) to two kernels and
measured them against the FreeCAD builds:

| | Manifold (WASM) | replicad (OpenCascade in WASM) |
|---|---|---|
| The tray, warm build | about 0.6 s | about 7.6 s |
| A bin, warm build | about 60 ms | about 0.46 s |
| Download, gzip | 0.2 MB | 7.2 MB |
| Memory, the tray | about 100 MB | about 0.9 to 1.1 GB |
| Against FreeCAD | volume within 0.008 %, sections within 0.07 %, same bounding box | face for face |
| Today's checks (lattice section, a bin seated, the plate, bridges) | all four, same results, 0.3 s | all four, same results, about 17 s |
| STEP | no | yes |

**Manifold builds the library and the builders, and runs the checks.** A "Download STEP" button loads replicad only
when pressed (about 1 s for a bin, about 10 s and 1 GB for the tray, desktop browsers), from a second port of the
model that shares its numbers, held to it by a parity test. With Manifold we keep the mesh clean ourselves: the same
segment count on every circle that must fit another, faces that meet pushed 0.01 mm into each other, and collapsed
triangles dropped before an STL is written. Until a model matches, its FreeCAD build stays the reference.

## The portal and the standards (decided, 2026-12-03)

The website becomes the documentation portal for the whole workshop, built with Astro and Starlight, and our
standards become data every build, skill and page reads, with local settings in config files templated here. The
plan, and the order it lands in: [docs/design/portal-and-standards.md](docs/design/portal-and-standards.md).

## 3. The library, ported, and builders on the website

The shared shapes first: the Gridfinity envelope and our lip, magnet holes with crush ribs, the window-clipped
lattice. Then each model, with its checks. The standard numbers get one source, used by every model and the
plugin's skills (today they sit in several build scripts and the `gridfinity` skill). Then a builder page per model:
its parameters, a live 3D view, its checks, and STL or 3MF to download.

## 4. Mechanisms, and the PCIe card box

The PCIe card box (a closed tub for six full-height cards, a lift-off cover, two swing clasps on dowel pins) comes in,
its card tray redrawn in our own code with the numbers that grip the cards. Its clasp and pin hinge become library
parts with their checks and coupons, for any box.

## 5. More families

- Storage boxes: RAM modules, SFP transceivers.
- X2D accessories: a poop chute, desiccant holders, covers and plugs.
- Milwaukee Packout organizers.
- Gridfinity baseplates: for a Kobalt mini toolbox, and baseplates of any size in general.
