# The README's images

| File | What it is |
|---|---|
| `hero-light.svg`, `hero-dark.svg` | The banner: one part, a block with a hole, drawn five ways for design, check, render, slice and print, with the way back from print to design |
| `how-light.svg`, `how-dark.svg` | How it fits together: you, Claude Code and its skills, the print guard and the shell, the four MCP servers and their apps, the printer. An orange dot carries a print through your approval; a blue dot carries a build past the guard |
| `print-light.svg`, `print-dark.svg` | One print, from the preview to the first layer, in fourteen numbered steps; a highlight walks through them, and your two consents are orange |
| `diagrams.py` | Writes the four diagrams above, light and dark from one drawing. `make check` fails when they differ from what it writes |

The README picks one of each pair with `<picture>` and `prefers-color-scheme`. They are plain SVG: no scripts, no
external files, and text in the system's fonts, since an image can't load web fonts. The banner stands still; the
diagrams move with SMIL and CSS inside the file, and stand still when the reader's system asks for reduced motion.
They replace Mermaid, which GitHub's apps don't draw: tall and narrow, with large text, so a phone shows them at a
readable size. They're original
line art, with no app's or company's logo in them. The colours keep to blue against orange, never red against green,
so they read the same to people with red-green colour blindness.

When the stages or their names change, redraw both together, and look at each, whole, in both themes before
committing.
