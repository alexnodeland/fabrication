<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/hero-dark.svg">
  <img alt="fabrication: one part, a block with a hole, drawn five ways and joined by arrows: a dimensioned wireframe (design), a section with a pin and its 0.2 clearance (check), a shaded view (render), layer lines and a toolpath (slice), and a nozzle laying a layer (print), with a dashed line back to design" src="docs/assets/readme/hero-light.svg" width="100%">
</picture>

<p align="center">
  <a href="https://github.com/alexnodeland/make/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/alexnodeland/make/ci.yml?branch=main&label=CI&logo=githubactions&logoColor=white"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/github/license/alexnodeland/make?color=0A6F9A"></a>
  <a href="plugins/fabrication/.claude-plugin/plugin.json"><img alt="Plugin version" src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Falexnodeland%2Ffabrication%2Fmain%2Fplugins%2Ffabrication%2F.claude-plugin%2Fplugin.json&query=%24.version&prefix=v&label=plugin&color=0A6F9A"></a>
  <a href="docs/skills.md"><img alt="Skills: 18" src="https://img.shields.io/badge/skills-18-0A6F9A"></a>
  <a href="docs/servers.md"><img alt="MCP servers: 4" src="https://img.shields.io/badge/MCP%20servers-4-0A6F9A"></a>
  <a href="https://www.conventionalcommits.org"><img alt="Conventional Commits" src="https://img.shields.io/badge/commits-conventional-FE5196?logo=conventionalcommits&logoColor=white"></a>
</p>

<p align="center">
  <b><a href="#-quick-start">Quick start</a></b> ·
  <b><a href="#-whats-inside">What's inside</a></b> ·
  <b><a href="#-the-models">Models</a></b> ·
  <b><a href="#-how-it-fits-together">How it fits</a></b> ·
  <b><a href="docs/README.md">Docs</a></b> ·
  <b><a href="#-how-its-built">How it's built</a></b> ·
  <b><a href="CONTRIBUTING.md">Contributing</a></b>
</p>

---

**make** is where we keep what we make: a Claude Code plugin marketplace for **3D modeling and 3D printing with Claude**, the **library of 3D models** we print, the **standards** they follow, and a **[website](https://make.alexnodeland.com)** that shows each model with its numbers, checks and downloads. Its one plugin, `fabrication`, takes a part from its first measured number to its first printed layer.

- 📐 **Design in code.** A part is one parametric FreeCAD script, run headless. It checks itself and fails loudly.
- 🔩 **Fits that print.** Clearances, mechanisms, enclosures and Gridfinity bins, with small coupons printed before the big part.
- 🖼️ **Look before you print.** Headless Blender renders and section views, each one looked at before anyone is shown it.
- 🔪 **The real slicer's numbers.** Time and grams from Bambu Studio's own command-line slicer, on presets flattened the way the app reads them.
- 🖨️ **A person's go for every print.** Claude Code asks you before every send, and the server refuses while a print is running.
- 👀 **Watch it, and fix it.** The first layers through the printer's camera, and concrete fixes when a print fails.

> [!NOTE]
> **Early, and personal.** This was built while designing and printing real parts on one printer, a Bambu Lab X2D, and many of the skills' numbers come from it. The printing side runs on macOS only, because it drives Bambu Studio's window. Some tools have run on a real print and some haven't yet: [printing safely](docs/printing-safely.md#what-has-run-on-a-real-print) says which. Anything here may change.

## 🚀 Quick start

Add the marketplace and install the plugin:

```sh
claude plugin marketplace add alexnodeland/make
claude plugin install fabrication@fabrication
```

Or, inside Claude Code 2.1.275 or later, in one step: `/plugin install fabrication --marketplace alexnodeland/make`.

Then, in Claude Code, check the setup:

```text
/fabrication:fabrication-doctor
```

It checks Bambu Studio and its macOS permissions, FreeCAD, Blender and their MCP add-ons, each MCP server, the plugin's options, and servers registered twice. It changes nothing, and reports one line per check with the fix. Each server needs its own app; [getting started](docs/getting-started.md) lists what to install for each.

Then ask for something to make. "Let's make a holder for a 22 mm rod" starts a project folder (`maker-project`); the other skills take over as the work reaches them.

> [!TIP]
> You don't need all four servers. The design skills run FreeCAD and Blender headless from the shell, and slicing uses Bambu Studio's command-line slicer. Only printing, watching and the live app views need the servers.

## 🧭 How it fits together

```mermaid
flowchart LR
    you(["You"])
    cc["Claude Code<br/>with the 18 skills"]
    guard{{"print guard<br/>PreToolUse hook"}}
    shell["the shell: freecadcmd, blender -b,<br/>Bambu Studio's CLI slicer, helper scripts"]
    bs["bambu-studio"]
    fc["freecad"]
    bl["blender"]
    cad["cadcraft<br/>a headless CADCraft session"]
    studio["Bambu Studio"]
    freecad["FreeCAD<br/>with its MCP add-on"]
    blender["Blender, in the background<br/>or open with its MCP add-on"]
    printer[("your printer")]

    you <-->|"asks · approves each send"| cc
    cc --> guard --> shell
    cc --> bs & fc & bl & cad
    bs --> studio -->|"its own channel"| printer
    fc --> freecad
    bl --> blender
```

You work in Claude Code. The skills tell it how to do each step well: which checks a build needs, which settings to slice with, what to read back before a print. Most of the work runs in the shell: FreeCAD builds and Blender renders, headless, and Bambu Studio's command-line slicer. The plugin's hook reads every shell command first, and refuses one that would send a print without your confirmation. The four MCP servers drive the apps themselves. The bambu-studio server works through Bambu Studio's own window, so a job goes to the printer the way it does when you click Send.

<details>
<summary><b>🖨️ Follow one print, from the preview to the first layer</b></summary>

<br>

```mermaid
sequenceDiagram
    autonumber
    actor P as You
    participant C as Claude Code
    participant B as bambu-studio
    participant S as Bambu Studio
    C->>B: bambu_status
    B-->>C: idle (printing, preparing or paused: stop)
    C->>B: bambu_slice, then bambu_preview
    B->>S: slice, open the Send print job dialog, read it
    B-->>C: a token, the dialog's fields, a screenshot
    C-->>P: printer, plate, time, grams, slots: is the bed clear, and shall I send it?
    P->>C: yes, to this print
    C-->>P: Claude Code's prompt, showing the whole job
    P->>C: approve
    C->>B: bambu_send(token, expect)
    B->>S: read the dialog again, compare it with expect, click Send once
    B-->>C: started
    C->>B: bambu_status, bambu_snapshot
    C-->>P: what the first layers look like
```

The preview refuses with `PRINTER_BUSY` while a print is printing, preparing or paused, or when the printer's state can't be read, and a send takes only a token from a preview that found the printer free. The send refuses if the dialog changed since the preview or differs from what you agreed to. It clicks once and never retries. The tools can't pause or stop a print: that stays with you, on the printer or in Bambu Studio. [Printing safely](docs/printing-safely.md) has every layer of this.

</details>

## 🧩 What's inside

### MCP servers

| Server | What it does | Needs | Comes from |
|---|---|---|---|
| `bambu-studio` | Drives Bambu Studio's window: opens, slices, previews and sends a plate; reads the printer's status and camera | macOS; Bambu Studio in English, logged in; Accessibility and Screen Recording for the app running Claude Code; Node.js 20 or later | [bambu-studio-mcp](https://github.com/alexnodeland/bambu-studio-mcp), a 0.x release from npm, or a local build |
| `freecad` | Drives a running FreeCAD: creates, edits and inspects objects, runs Python, takes a view | FreeCAD open, with the FreeCADMCP add-on's RPC server started; uv | [freecad-mcp](https://github.com/neka-nat/freecad-mcp) 0.1.27, through `uv tool run` |
| `blender` | Searches Blender's Python API and manual; runs code on a `.blend` file in a background Blender; with Blender open, its scene, screenshots and renders | Blender 5.1 or later; uv; for the live tools, Blender's MCP add-on | Blender Lab's [MCP server](https://projects.blender.org/lab/blender_mcp) v1.0.3, pinned to its commit, run from source |
| `cadcraft` | 2D and 3D drafting with AutoCAD-style commands, in a headless CADCraft session | `cadcraft-cli`, installed separately | [CADCraft](https://github.com/storytold/cadcraft)'s command-line program |

[Servers](docs/servers.md) covers each one: its tools, where it comes from, its pin and how to update it.

### Skills

| Stage | Skill | What it's for |
|---|---|---|
| Design | `measure-from-photos` | Dimensions without calipers: from product photos, open models and spec drawings, each number marked measured, scaled or estimated |
| | `freecad-build` | One parametric FreeCAD script per part, run headless: named parameters, checks, STL and STEP, a non-zero exit on any failure |
| | `remix-a-model` | Someone else's 3MF or STL measured from a scratch copy (licence, parts, heights, sections), then rebuilt from scratch, or copied exactly for a private remix and proven solid for solid |
| | `design-for-fdm` | Printability: overhangs, holes, bridges, orientation, walls, elephant's foot, fitting the bed |
| | `fits-and-tolerances` | Clearances that print, and coupons with the same settings before the big print |
| | `mechanisms` | Clasps, snap fits, hinges, detents and magnet catches, with motion checks and strain estimates |
| | `boxes-and-enclosures` | Lids on a step, friction fits, clasps or magnets, sized from the real contents |
| | `gridfinity` | Gridfinity bins and baseplates to the standard, with pockets shaped to the contents, a snug stacking fit, magnets and keys that close compartments under a stacked bin |
| | `render-and-review` | Headless Blender renders and section views, colours safe for red-green colour blindness, each one looked at first |
| Slice | `bambu-cli-slicing` | Time and grams from Bambu Studio's command-line slicer, and one-plate projects to print |
| | `keep-project-settings` | A sliced project that keeps its tuned settings when Bambu Studio opens it |
| | `ams-and-colour` | Each filament on the right AMS slot, checked in the Send dialog |
| | `materials-and-plates` | Plate type, temperatures, filament, and when to dry it |
| Print | `print-a-plate` | Open, slice, preview, read back, the person's go, send, confirm it started |
| | `watch-a-print` | The start and first layers, through the printer's status and camera |
| | `fix-a-print` | Adhesion, stringing, warping, elephant's foot and spaghetti, with concrete settings |
| Run | `maker-project` | A project as a plain folder that rebuilds from code, coupons first |
| | `fabrication-doctor` | The whole setup checked: apps, permissions, servers, options |

[Skills](docs/skills.md) says when each one starts, what it produces, and which servers and scripts it uses.

### The print guard and the helper scripts

- **The print guard** is a PreToolUse hook on the shell. It refuses a command that would send a print without the person's confirmation: `send --yes`, or the server's confirmation settings. It's a backstop: the main safeguard is Claude Code's own prompt before every send.
- **`bambu_presets.py`** flattens Bambu Studio's system presets into the complete files its command-line slicer needs, with your overrides.
- **`project_presets.py`** makes a project exported by that slicer keep its tuned settings when the app opens it.
- **`bambu_studio_mcp_update.py`** tells whether the running bambu-studio server is behind the newest release, fetches it, and restarts the server onto it without a reconnect.
- **`measure_model.py`** reads someone else's 3MF (title, designer, licence, description), takes its parts out as STLs, and measures them: height maps, pockets, sections.
- **`quick_render.py`** renders STLs in Blender for a quick look: iso, top, underside, close-ups.

They're standard-library Python, run with `python3 -I`, except two of `measure_model.py`'s outputs (plots with matplotlib, a contact sheet with Pillow, fetched by uv) and `quick_render.py`, which runs in Blender. [Helper scripts](docs/helper-scripts.md) has their usage.

## ⚙️ Options

All five can stay blank.

| Option | What it is | Blank means |
|---|---|---|
| `bambu_studio_mcp_dir` | A local, built checkout of bambu-studio-mcp; its `dist/bin.js` runs | A 0.x release from npm, through npx |
| `printer_camera_host` | The printer's address on your network, for `bambu_camera`'s live frames from its own camera stream (X1, X2D or H2D class, LAN Only Liveview on) | No live camera; `bambu_snapshot` reads Bambu Studio's panel |
| `access_code_keychain` | The Keychain service holding the printer's access code | `bambu-studio-mcp.access-code` |
| `cadcraft_cli` | The `cadcraft-cli` binary | `cadcraft-cli` on PATH, then `~/.local/bin`; without one, the server doesn't start |
| `blender_path` | The Blender the `blender` server runs in the background | `blender` on PATH, then Homebrew's, then `/Applications/Blender.app` |

Set them with `/plugin configure fabrication` in Claude Code, or from the shell:

```sh
echo '{"blender_path": "/Applications/Blender.app/Contents/MacOS/Blender"}' | claude plugin configure fabrication --values-stdin
```

Restart Claude Code, or reconnect the server in `/mcp`, for the servers to see a change. A running server keeps the environment it started with, and the bambu-studio server's restarts in place (below) keep it too.

## 🔄 Updating

```sh
claude plugin marketplace update fabrication
claude plugin update fabrication@fabrication
```

The new version loads in your next session, or after `/reload-plugins` in a running one. A server that is already running keeps the version it started with: to restart it, run `/mcp`, pick it (`plugin:fabrication:freecad`, say), and choose Reconnect.

The bambu-studio server is the exception. It runs a 0.x release from npm, normally the newest, so its releases reach you without a plugin update, and it runs under a small supervisor that holds Claude Code's connection for the session. `fabrication-doctor` runs `bambu_studio_mcp_update.py`, which tells you when the server is behind; with `--prepare` it fetches the new release and restarts the server onto it in place. Its tools stay connected, and Claude Code fetches their list again. It still takes a reconnect after you change an option, after a plugin update that changes the server's launcher or its supervisor, and for a server started by a plugin older than 0.7.0, which had no supervisor.

## 🧱 The models

[`models/`](models/) holds organizers, storage, holders, baseplates and printer parts, one folder per family. Each model is a script that builds it, checks it (its standard profiles, its fits with stand-ins of what it holds, its walls, nothing flat printed over air, a watertight mesh) and fails the build when a check fails. [STANDARDS.md](STANDARDS.md) is what they all follow: the grid, the sizes we use, magnets, the stacking fit and printing.

| Family | What's there |
|---|---|
| [Gridfinity](models/gridfinity/) | Bins of any size with press-fit magnets and a snug stacking lip, a stackable 6x5 project tray, an electronics bench (resistor bins, breadboards, jumper wires, a pin board), and holders for the Bambu Lab X2D's hotends and nozzle socks |

Every model has a page on [make.alexnodeland.com](https://make.alexnodeland.com): pictures, a 3D view, its size, print time and grams, every check its build ran, and the STL, STEP and 3MF files. Those files are build outputs, kept out of git so that cloning this marketplace stays light: they are a [release](https://github.com/alexnodeland/make/releases)'s assets, pinned by [`site/models.lock.json`](site/models.lock.json). Projects with their own electronics, firmware or release cycle keep their own repositories. [ROADMAP.md](ROADMAP.md) says what comes next: more families, shared mechanisms (hinges, clasps), and builders on the website that make any size in your browser.

## 🧪 How it's built

| | What holds every change |
|:-:|---|
| ✅ | **Claude Code's own validation** (`claude plugin validate`) of the marketplace and the plugin |
| 📏 | **A skills check**: frontmatter, the name matching the folder, the description's length, at most 200 lines a skill, every file and sibling skill it names existing, and the plugin's version matching the marketplace's |
| 🧪 | **Unit tests** for the print guard, the four launchers, the bambu-studio server's supervisor (run by Node against a fake MCP server), the manifests, the preset scripts and the update check |
| 🐚 | **ShellCheck and shfmt** on every shell script, **ruff** on every Python file, **actionlint** on the workflow, **markdownlint** on every Markdown file |
| 📌 | **Pinned servers**: freecad-mcp at 0.1.27, and Blender's MCP server at the commit of its v1.0.3 release, never the unrelated `blender-mcp` on PyPI. bambu-studio-mcp follows its 0.x releases |
| 🚫 | **No `uvx`**: the servers run through `uv tool run`, because a version manager's `uvx` shim can run plain uv. A test fails on any server started through `uvx` |
| 🔐 | **A locked-down CI**: no default permissions, read-only contents, actions pinned to commit SHAs, no persisted credentials |
| 🪝 | **Git hooks**: whitespace and JSON/YAML checks, private keys and gitleaks, Conventional Commit messages, the skills check, ShellCheck |
| 🙈 | **Nothing private in git**: captures of a real machine (printer names, camera frames, paths) stay in a gitignored `local/` |

| 🧱 | **Every model checks itself** in its build, and the website's test holds each page to the files: every model file on a page, every number from the builds |

CI runs `make check`, the same command you run locally, on every push to `main` and every pull request. The models build where FreeCAD is (`make models`); CI fetches the pinned model files and tests the website with them.

## 💻 Development

You need Python 3, [uv](https://docs.astral.sh/uv/), ShellCheck, shfmt, actionlint, Node.js (for markdownlint, through npx) and the `claude` CLI; [FreeCAD](https://www.freecad.org) 1.x to build the models, and Blender for the website's pictures.

```sh
git clone https://github.com/alexnodeland/make.git
cd make
make models-fetch                         # the pinned model files, without building them
make check                                # everything CI runs
make models                               # build every model with its checks (FreeCAD)
make serve                                # the website on http://localhost:8000
make help                                 # every target
claude --plugin-dir plugins/fabrication   # load your working copy into a session
```

[CONTRIBUTING.md](CONTRIBUTING.md) has the rest: each check, the rules for a skill, and how a release is made.

## 📚 Documentation

[`docs/`](docs/README.md) is written to be read on GitHub:

- 🚀 [Getting started](docs/getting-started.md): install, what each server needs, the options, the doctor.
- 🧰 [Skills](docs/skills.md): all eighteen, when each starts, what it makes, what it uses.
- 🔌 [Servers](docs/servers.md): the four MCP servers, their tools, pins and updates.
- 🛡️ [Printing safely](docs/printing-safely.md): every check between a request and a running print.
- 🧱 [A first project](docs/a-first-project.md): from an idea to a printed part, step by step.
- 🛠️ [Helper scripts](docs/helper-scripts.md): presets for the command-line slicer, the update check, and measuring someone else's model.
- 🩺 [Troubleshooting](docs/troubleshooting.md): servers that won't connect, add-ons, permissions, updates.

## 🤝 Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) covers setup, the checks, the rules for skills and servers, and releases. Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).

## 🔒 Security

Report a vulnerability privately, as [SECURITY.md](SECURITY.md) describes, never in a public issue. Anything that could start a print without a person's go counts.

## 📄 License

[MIT](LICENSE): the plugin, the models and the website. The plugin launches third-party MCP servers that it doesn't bundle, and the models credit what they build on: [NOTICE](NOTICE) lists both.

FreeCAD, Blender, Bambu Lab and Bambu Studio are trademarks of their owners, as are the other product names here. This project is not affiliated with or endorsed by any of them.

<p align="center"><sub>One block with a hole, from its first dimension to its first layer.</sub></p>
