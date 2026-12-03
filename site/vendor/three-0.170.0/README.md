# three.js r170, vendored

The files the website's 3D view needs, copied unchanged from the `three@0.170.0` npm package (as jsDelivr serves it),
so the 3D view loads nothing from another origin (the pages' only outside request is Google Fonts): the library, its OrbitControls, GLTFLoader (with the
BufferGeometryUtils it imports), DRACOLoader, RoomEnvironment, and the Draco glTF decoder (WebAssembly).

- three.js: MIT License, see `LICENSE` (Copyright 2010-2024 three.js authors).
- The Draco decoder under `examples/jsm/libs/draco/`: Google's Draco, Apache License 2.0
  (<https://github.com/google/draco>); see `examples/jsm/libs/draco/README.md`.

To update: fetch the same paths from `https://cdn.jsdelivr.net/npm/three@<version>/` into a new folder named for the
version, point `THREE` in `site/build.py` at it, and delete this one.
