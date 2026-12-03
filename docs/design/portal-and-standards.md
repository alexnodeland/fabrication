# Design: the portal and the standards

Decided 2026-12-03. The website becomes the documentation portal for the whole workshop, and our standards become
data that every part of it reads. This page is the plan; [ROADMAP.md](../../ROADMAP.md) tracks where it stands.

## What the workshop is

A holistic workshop for 3D modeling and 3D printing, in three layers:

| Layer | What's in it | Who it's for |
|---|---|---|
| **The framework** | The plugin (skills, MCP launchers, the print guard, helper scripts), the standards format and its validator, default standards (printing, fits, magnets, Gridfinity), the portal | Public and opinionated: anyone can install it and use it as it is |
| **A workshop** | Its models, its own standards decisions (where it departs from the defaults, and why), its collections | This repository is one; someone else's is another |
| **A machine** | The printer and its plates, the AMS, the camera host, Keychain item names, private words for the scrub, tuned filament settings | Never committed: config files outside the repository, from templates in it |

## Standards as data

Today a standard is prose in STANDARDS.md and its numbers are copied into builds, skills, scripts and the catalog;
two of those copies disagree (the stacking fit, the bed temperature). Instead:

- **One file per standard**, `standards/<scope>/<name>.md`: YAML frontmatter for the data, Markdown for the reasons,
  so it reads on GitHub and in Obsidian as STANDARDS.md does now.

  ```yaml
  ---
  id: gridfinity.stacking-fit
  title: Stacking fit
  scope: gridfinity
  status: provisional        # proposed, adopted, provisional (with what settles it), superseded (with what replaced it)
  since: 2026-12-02
  values:
    lip_fit: {value: 0.05, unit: mm, why: snug; the standard 0.25 is loose}
  settled_by: a pair of our bins stacked at 0.05
  checked_by: [models/gridfinity/bins/build.py, models/gridfinity/trays/build.py]
  history:
    - {date: 2026-12-02, change: 0.25 to 0.10, why: grip the bin above}
    - {date: 2026-12-02, change: 0.10 to 0.05, why: the first pair could be snugger}
  ---
  ```

- **One compiled source:** `make standards` writes `standards/standards.json`, committed and checked current like the
  README's diagrams. FreeCAD builds read it through a small library, the in-browser builders import it, skills and
  scripts look values up with `scripts/standards.py get gridfinity.stacking-fit.lip_fit`.
- **Precedence:** a framework default, then this workshop's standard, then a model's declared deviation (in its catalog
  entry, with its reason). Machine-local settings never change a design standard; they choose a profile (printer,
  plate, material).
- **A gate:** `make check` validates every standard against its schema, finds a value defined twice in one scope, a
  deviation without a reason, a provisional standard without what settles it, a superseded one without its successor,
  and a build constant that differs from the standard it names.
- **Maintained through a skill:** the plugin's `standards` skill looks standards up, proposes and changes them (a
  dated history line, the evidence, the checks to update), retires them, and resolves a conflict by asking which value
  wins and recording why. Other skills cite a standard by its id instead of copying its number.

## Local configuration

- `config/workshop.example.toml` in the repository: a template for `~/.config/workshop/config.toml` (the printer, its
  plates and AMS, the camera host, Keychain item names, the scrub's private words file).
- `config/profiles/*.toml`: printing profiles, for example our X2D with PLA on Textured PEI (210/215 °C, the bed at
  65 °C); a machine's config names the one it uses, and `slice.sh` and the skills read it.
- The plugin's `userConfig` stays for what launches its servers.

## The portal (Astro + Starlight)

`site/` becomes an Astro project with Starlight for the docs, built to the same GitHub Pages site:

- **Content collections, each with a schema checked at build time:** models (the catalog, the builds' reports and the
  pinned files), standards (`standards/`), skills (each `SKILL.md`), servers (the plugin's `.mcp.json` and
  bambu-studio-mcp's tool reference at a pinned release), and the docs (`docs/`).
- **Sections:** Library (collections, families, models, the 3D view), Standards, the workshop plugin (getting started,
  skills, servers, the print guard, helper scripts), Processes (design, check, render, slice, print, watch, fix; adding
  a model; publishing its files), Tooling (make targets, the model release, CI), Roadmap.
- **Search** with Pagefind, which Starlight builds in. The 3D viewer, and later the builders (Manifold), as client
  islands. The Python data steps stay (`reports.py`, `models_release.py`), and the site's test keeps checking the
  built pages.

## Order

Each step lands as its own change, with `make check` green:

1. **Converge today's conflicts:** bins default to our 0.05 fit and the 1x1 bins are republished at it;
   `fix-a-print` gives our tuned bed temperature, 65 °C throughout.
2. **One standard end to end:** the format, `make standards`, the validator, and the stacking fit read by the builds
   from `standards.json`, its page beside today's standards page.
3. **Every standard moved:** STANDARDS.md becomes the generated index; builds import the values; the duplicates go;
   the plugin's skills cite ids; the `standards` skill; a plugin release.
4. **Local configuration:** the templates and their loader; `slice.sh` and the skills read the printing profile.
5. **The portal:** the Astro + Starlight site, the current pages ported, then the docs, standards, skills, servers,
   processes and tooling.
6. **The library on Manifold, and builders** (ROADMAP step 3).
