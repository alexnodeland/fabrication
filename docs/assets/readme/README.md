# The README's images

| File | What it is |
|---|---|
| `hero-light.svg`, `hero-dark.svg` | The banner: one part, a block with a hole, drawn five ways for design, check, render, slice and print, with the way back from print to design |

The README picks one with `<picture>` and `prefers-color-scheme`. Both are plain, static SVG: no scripts, no
animation, no external files, and text in the system's fonts, since an image can't load web fonts. They're original
line art, with no app's or company's logo in them. The colours keep to blue against orange, never red against green,
so they read the same to people with red-green colour blindness.

When the stages or their names change, redraw both together, and look at each, whole, in both themes before
committing.
