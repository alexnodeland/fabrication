# fabrication

3D modeling and 3D printing with Claude, from the part's first dimension to watching its first layer:

- design parts in FreeCAD from code;
- check their fits with test pieces;
- render and inspect them in Blender;
- slice them with Bambu Studio;
- print them on a Bambu Lab printer, with a person's go for every print.

It bundles four MCP servers: `bambu-studio`, `freecad`, `cadcraft` and `blender`. It has eighteen skills across
four stages:

- **design:** measuring, FreeCAD builds, remixing, design for FDM, fits, mechanisms, enclosures,
  Gridfinity, renders;
- **slice:** the command-line slicer, keeping a project's settings, AMS colours, materials and plates;
- **print:** printing a plate, watching it, fixing it;
- **run:** starting a project, checking the setup.

A hook keeps an agent from sending a print without the person's confirmation.

Setup: run the `fabrication-doctor` skill. It checks Bambu Studio, FreeCAD, Blender, the macOS
permissions, and each MCP server. See the marketplace's [README](../../README.md) for the full list and
the options.
