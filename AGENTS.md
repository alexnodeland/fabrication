# make: context for coding agents

One public repository (MIT) for making things:

- the **fabrication plugin** and the Claude Code plugin marketplace it ships in, for 3D modeling and printing (18 skills, four MCP servers and a print guard);
- a **library of 3D models** we print: organizers, storage, holders, baseplates and printer parts, each built by a script that checks it;
- the **standards** those models follow;
- the **website** made from them (make.alexnodeland.com).

Projects with their own electronics, firmware, software, release cycle or licence (a game, a camera) stay in their
own repositories. People read the [README](README.md) and [`docs/`](docs/README.md); contributors read
[CONTRIBUTING.md](CONTRIBUTING.md); [ROADMAP.md](ROADMAP.md) says where this is going. This file is the short version
for agents.

## Map

| Path | What it is |
| --- | --- |
| `.claude-plugin/marketplace.json` | The marketplace: its own version, and the plugins under `plugins/` with theirs. |
| `plugins/fabrication/.claude-plugin/plugin.json` | The plugin's manifest and its options (`userConfig`). |
| `plugins/fabrication/.mcp.json` | Its MCP servers: `bambu-studio`, `freecad`, `cadcraft`, `blender`. |
| `plugins/fabrication/scripts/` | The MCP launchers (`run-*.sh`), the bambu-studio server's supervisor (`mcp-supervisor.mjs`) and the helper scripts the skills run (the models' `slice.sh` runs its preset scripts too). |
| `plugins/fabrication/hooks/` | `guard-print.sh`: refuses agent commands that skip a person's confirmation of a print. |
| `plugins/fabrication/skills/<name>/` | One skill each: `SKILL.md`, optional `references/` and `templates/`. |
| `plugins/fabrication/README.md` | The plugin's own short README; it travels with the installed plugin, so its links are absolute. |
| `models/<family>/` | The models, one folder per family. `models/gridfinity/`: bins, trays, electronics parts and X2D holders, with their own [notes](models/gridfinity/CLAUDE.md), Makefile and `lib/`. |
| `models/**/out/` | What builds make (STL, STEP, 3MF, reports). Not in git: see "Model files" below. |
| `STANDARDS.md` | The grid, the sizes we use, magnets, stacking, printing. A change is a dated decision. The website renders it. |
| `site/` | The website: `catalog.toml` (every model's words and grouping: collections, families, models), `build.py`, `test_site.py`, `render.py` (Blender: its pictures and 3D models), `reports.json` (the builds' checks), `models.lock.json` (the model files it serves). |
| `scripts/` | `check_skills.py` (the skills check), `models_release.py` (model files out of git), `scrub.sh` (nothing private in public files), `pin_step.py` (byte-stable STEP files). |
| `tests/` | Unit tests (stdlib unittest) for the hooks, launchers, the supervisor and helper scripts. |
| `docs/` | The plugin's user docs, plain Markdown read on GitHub. |
| `.claude/` | What Claude Code loads here: the plugin from this marketplace, permissions, and the `add-a-part` skill. |
| `.github/` | CI (`make check`), the website's Pages workflow, the issue forms and the pull request template. |

## Model files

Builds make the STL, STEP and 3MF files and the website's 3D models; git never holds them, so cloning this
marketplace stays light (a marketplace is cloned whole, and again on every update). After `make models` (FreeCAD) and
`make renders` (Blender), `make models-publish` scrubs the files the website offers, uploads them as a release's
assets and pins them in `site/models.lock.json`: commit the lock with the change. CI and the Pages build run
`make models-fetch` to get exactly the pinned files. `make models-check` fails when a file here differs from the lock.

## Rules

1. **`make check` before every commit.** It runs `claude plugin validate`, the skills check, ShellCheck and shfmt,
   ruff, actionlint, markdownlint, the tests, the scrub, the models check and the website's test. When a model
   changed, `make models` too (every build exits non-zero when a check fails), then publish its files.
2. **This repository is public.** No printer, account or people's names, device IDs or home folders in any file, model
   files and their 3MF and STEP headers included. `make scrub` checks home folders, and private names from a list kept
   outside the repository (`~/.config/make/scrub-words`). Captures of a real machine stay in `local/` (gitignored).
   Write "we".
3. **Only what we may share.** A model that started from someone else's file comes in only rebuilt from scratch
   (their ideas and layout, none of their geometry) or when its licence allows sharing a remix, credited in `NOTICE`.
4. **Printing needs a person.** No skill, script or hook may send a print without the person's go and their word
   that the bed is clear. Never weaken `guard-print.sh`. Printing goes through the plugin's `print-a-plate` skill.
5. **A model checks itself.** One valid solid of the right size, its standard profiles probed, walls, fits (stand-ins
   seated with no interference), printability (nothing flat wide over air, the bottom whole on the plate), a
   watertight STL. A new feature comes with a check that proves it, and a way to see the check fail.
6. **Every number sits beside its reason**, in a comment or the model's README, saying whether it was measured,
   scaled from a photo or estimated, and from where.
7. **Coupons when a failed print would waste something.** A bin that comes out loose still works, so we print the
   bin; a pocket for a part that must fit gets a coupon first.
8. **Renders** use colour pairs safe for red-green colour blindness (the `render-and-review` skill), saved as WebP.
9. **Versions move together.** A plugin's version in `plugin.json`, its entry in `marketplace.json` and the
   marketplace's own version change together; the skills check enforces the first two. People get a plugin change
   only when the version moves. Model changes don't move it.
10. **The docs follow the code, in the same commit.** A change to a skill, a server, an option, a launcher or a helper
    script updates the README's tables, `docs/skills.md`, `docs/servers.md`, `docs/getting-started.md`,
    `docs/helper-scripts.md`, and `NOTICE` for a server's source or license. The skills and servers counts appear in
    the README's badges and tables, `plugins/fabrication/README.md`, `docs/` and this file. A change to a model
    updates its README, its entry in `site/catalog.toml` and `site/reports.json`.
11. **Claims in the docs are checked against the files**, and against a third party's own source for its versions and
    licenses. What can't be verified stays out.
12. **Git:** Conventional Commit subjects, no attribution trailers, no force pushes.
