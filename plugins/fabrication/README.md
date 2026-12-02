# fabrication

3D modeling and 3D printing with Claude, from a part's first dimension to its first layer:

- design parts in FreeCAD from code, and check their fits with test pieces;
- render and inspect them in Blender;
- slice them with Bambu Studio's command-line slicer;
- print them on a Bambu Lab printer through Bambu Studio, with a person's go for every print.

It has 18 skills in four stages (design, slice, print, run), four MCP servers (`bambu-studio`, `freecad`, `cadcraft`,
`blender`), and a hook that keeps an agent from sending a print without the person's confirmation.

Install it in one step, inside Claude Code 2.1.275 or later:

```text
/plugin install fabrication --marketplace alexnodeland/fabrication
```

Then run the `fabrication-doctor` skill (`/fabrication:fabrication-doctor`) to check your setup.

Read more:

- [The README](https://github.com/alexnodeland/fabrication#readme): what's inside, the options, updating.
- [Getting started](https://github.com/alexnodeland/fabrication/blob/main/docs/getting-started.md): what each server needs.
- [Printing safely](https://github.com/alexnodeland/fabrication/blob/main/docs/printing-safely.md): every check before a print.
- [All the docs](https://github.com/alexnodeland/fabrication/tree/main/docs).
