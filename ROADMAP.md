# Roadmap

Where this repository is going, in the order we mean to do it. Each step lands as its own change.

## What belongs here

Passive printed parts built to our standards: organizers, storage boxes, holders, baseplates, printer accessories,
covers and plugs. The mechanisms we reuse across them: hinges, clasps, the friction stacking lip, magnets, lattices.
The standards themselves, the fabrication plugin, and the website.

What doesn't: projects with their own electronics, firmware or software, their own release cycle, or a different
licence (a chess set, a camera). They keep their own repositories, and the website can link to them.

Every model here is ours to share: built from scratch, or from a model whose licence allows sharing a remix, and
credited in [NOTICE](NOTICE). A model that started from someone else's file is rebuilt from scratch first: their
ideas and layout, none of their geometry.

## 1. One repository (done, 2026-12-03)

The fabrication plugin's repository became `make`, and the Gridfinity models, their standards and their website moved
in with their history. Model files (STL, STEP, 3MF) left git for release assets, so the marketplace stays light to
clone. The website moves to make.alexnodeland.com.

## 2. A CAD kernel in the browser

Builders on the website that make any size, any option, in the visitor's browser, from the same code CI checks. We
are trying two kernels on the plain bin and the 6x5 tray before choosing:

- **Manifold** (WASM): mesh booleans, fast and always watertight, no STEP export;
- **replicad** (OpenCascade in WASM): solids with lofts and fillets, STEP export, slower.

The choice comes with numbers: build time in Node and in a browser, the download size, agreement with the FreeCAD
builds (bounding box, volume, sections), and whether every check we run today can be written in it. Until a model
matches, its FreeCAD build stays the reference.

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
