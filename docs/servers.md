# Servers

The plugin declares four MCP servers in [`plugins/fabrication/.mcp.json`](../plugins/fabrication/.mcp.json). It bundles
none of them: each is started by a short launcher in [`plugins/fabrication/scripts/`](../plugins/fabrication/scripts/)
that finds or fetches the server, pinned where it can be, and says on stderr what's missing when it can't start.
Claude Code's `/mcp` lists them as `plugin:fabrication:<server>`.

| Server | Launcher | Comes from | Version | License |
|---|---|---|---|---|
| [`bambu-studio`](#bambu-studio) | `run-bambu-studio-mcp.sh` | npm, or a local build | a 0.x release, normally the newest | MIT |
| [`freecad`](#freecad) | `run-freecad-mcp.sh` | PyPI, through `uv tool run` | 0.1.27 | MIT |
| [`blender`](#blender) | `run-blender-mcp.sh` | Blender Lab's source, through `uv tool run` | v1.0.3, pinned to its commit | GPL-3.0-or-later |
| [`cadcraft`](#cadcraft) | `run-cadcraft-mcp.sh` | the `cadcraft-cli` you install | whatever you install | MIT OR Apache-2.0 |

The skills don't need every server. Design, rendering and slicing run FreeCAD, Blender and Bambu Studio's slicer
headless from the shell; the servers are for printing and for working in the apps while they're open.

## bambu-studio

Drives Bambu Studio on macOS through its own window: it presses the app's own keys and buttons, takes screenshots and
reads them with macOS's text recognition. The printer stays on Bambu Cloud, and jobs go out through Bambu Studio's own
channel.

| Tool | What it does |
|---|---|
| `bambu_doctor` | Versions, permissions, open instances and warnings. Read-only |
| `bambu_instances` | The running Bambu Studio instances (one per open project) and their windows. Read-only |
| `bambu_open` | Opens a `.3mf` and waits for its window, or uses an instance that already shows it |
| `bambu_slice` | Slices the plate and waits until it can be printed. Returns a screenshot |
| `bambu_status` | State, job, progress, layer and finish time from the Device tab. Read-only |
| `bambu_snapshot` | The printer camera's picture. Restarts the live view if Bambu Studio paused it |
| `bambu_preview` | Opens and reads the Send print job dialog, and returns a token. Sends nothing |
| `bambu_send` | Sends the previewed job, after its checks and the person's confirmation |
| `bambu_cancel` | Closes the Send print job dialog without sending |
| `bambu_close` | Closes a project's window, which ends its Bambu Studio instance. Stops at any question, such as whether to save |

There is no pause, stop, home or move. [Printing safely](printing-safely.md) explains how a send is guarded.

- **Needs:** macOS; Bambu Studio in `/Applications`, in English, logged in and showing your printer; Node.js 20 or
  later; Accessibility and Screen & System Audio Recording for the app that runs Claude Code.
- **Comes from:** [bambu-studio-mcp](https://github.com/alexnodeland/bambu-studio-mcp), by this plugin's author. The
  launcher runs `npx -y bambu-studio-mcp@0 serve`: a 0.x release from npm, normally the newest, though npx can hold on
  to an older one; the update check says when it has. With the `bambu_studio_mcp_dir`
  option set, it runs that checkout's `dist/bin.js` instead, and refuses to start if the checkout isn't built.
- **Configured:** `BAMBU_STUDIO_MCP_CONFIRM=client`. The server then relies on Claude Code's approval prompt, which
  comes before every `bambu_send`, instead of also asking in a macOS dialog.
- **Tested on:** Bambu Studio 02.09.02.62 and macOS 27.2.1, with a Bambu Lab X2D, according to its README.

## freecad

Drives a running FreeCAD through its MCP add-on: creates and edits objects (`create_object`, `edit_object`), lists and
reads them (`get_objects`), runs Python in FreeCAD (`execute_code`), and takes a screenshot of the view (`get_view`).
The `freecad-build` skill uses it for quick looks at a model, never for the build itself: anything that must be
reproducible goes in `build.py`.

- **Needs:** FreeCAD open, with the FreeCADMCP add-on installed and its RPC server started (port 9875, on localhost);
  [uv](https://docs.astral.sh/uv/). [Getting started](getting-started.md#freecad-a-running-freecad) installs the
  add-on.
- **Comes from:** [freecad-mcp](https://github.com/neka-nat/freecad-mcp) on PyPI. The launcher runs
  `uv tool run freecad-mcp==0.1.27`; it looks for uv on PATH, then in `~/.local/bin` and `/opt/homebrew/bin`.
- **Pinned:** to 0.1.27. Upstream has newer releases; the pin moves in a plugin release, with the add-on to match.

Without FreeCAD open and its RPC server running, the tools can't reach FreeCAD. The server runs through `uv tool run`
rather than `uvx`: a version manager's `uvx` shim can run plain uv, which rejects uvx's arguments.

## blender

Blender Lab's official MCP server. It has three kinds of tools:

- **Documentation:** `search_api_docs`, `get_python_api_docs` and `search_manual_docs` search the Blender Python API
  reference and manual bundled with the server. They work without Blender.
- **A background Blender:** the tools whose names end in `_for_cli` run `blender --background` on a `.blend` file:
  `execute_blender_code_for_cli`, and summaries of a file's data, linked libraries, paths and missing files.
- **A running Blender:** `get_objects_summary`, `get_object_detail_summary`, screenshots of a window or an area,
  jumping to an object or a tab, `render_thumbnail_to_path`, `render_viewport_to_path`, and `execute_blender_code`,
  which runs any Python in your session. The `render-and-review` skill asks before changing your scene, and never
  saves over your file.

- **Needs:** Blender 5.1 or later, and [uv](https://docs.astral.sh/uv/). The live tools need Blender open with its
  "MCP" add-on, which serves on `localhost:9876`.
  [Getting started](getting-started.md#blender-blenders-own-mcp-server) installs it.
- **Comes from:** [projects.blender.org/lab/blender_mcp](https://projects.blender.org/lab/blender_mcp), run from
  source: `uv tool run --from git+https://projects.blender.org/lab/blender_mcp.git@<commit>#subdirectory=mcp blender-mcp`.
  Its Python package is named `blender-mcp`, like an unrelated server on PyPI, so the launcher never runs it by name.
- **Pinned:** to commit `2cea8d566dde07fbac28a61d698909d69724e853`, the v1.0.3 release of 2026-09-11.
- **Finds Blender:** the `blender_path` option, then `blender` on PATH, then `/opt/homebrew/bin/blender`, then
  `/Applications/Blender.app`. Without one, the server still starts, says so on stderr, and the `_for_cli` tools fail.

The skill records that the live tools had not yet been tried in this plugin. The documentation and background tools
had: an STL's size checked in a background Blender in under a second.

## cadcraft

2D and 3D drafting with AutoCAD-style commands, in a headless CADCraft session: `command_line` takes commands such as
`line 0,0 10,0`, `execute` takes a command by id with JSON parameters (`list_commands` lists them), `inspect_drawing`
and `query_entities` read the drawing back, and `render` draws it to an image. The `render-and-review` skill uses it
for a dimensioned 2D drawing when someone wants one.

- **Needs:** `cadcraft-cli`. The launcher runs `cadcraft-cli mcp`, from the `cadcraft_cli` option, else `cadcraft-cli`
  on PATH, else `~/.local/bin/cadcraft-cli`.
- **Comes from:** [CADCraft](https://github.com/storytold/cadcraft), whose releases include
  `cadcraft-cli-<version>-macos-universal.zip`. You install it; the plugin never downloads it.
- **Pinned:** no. It runs whichever `cadcraft-cli` you installed.

`cadcraft-cli mcp --connect` drives a running CADCraft app instead. That's a different server, which the plugin doesn't
start; if you've registered it yourself, it isn't a duplicate of this one.

## Updating a server

A server keeps running the version it started with. `/reload-plugins` loads a new plugin version, but keeps the live
connection of any server whose configuration didn't change. To restart one: `/mcp` in Claude Code, pick the server
(`plugin:fabrication:bambu-studio`, say), then Reconnect. Only you can: for `bambu-studio` it was checked that
stopping the server's process from inside the session only takes its tools away until you reconnect.

| Server | A new version arrives | Then |
|---|---|---|
| `bambu-studio` | when bambu-studio-mcp publishes a 0.x release; no plugin update needed | `bambu_studio_mcp_update.py --prepare`, then Reconnect |
| `freecad` | in a plugin release that moves the pin | Update the plugin and the add-on, then Reconnect |
| `blender` | in a plugin release that moves the commit | Update the plugin and the add-on, then Reconnect |
| `cadcraft` | when you install a new `cadcraft-cli` | Reconnect |

For `bambu-studio`, [`bambu_studio_mcp_update.py`](helper-scripts.md#bambu_studio_mcp_updatepy) tells whether the
session's server is behind the newest release, and with `--prepare` has npx fetch it first, so the reconnect starts
it at once. The `fabrication-doctor` skill runs it. Never reconnect it while a print is being sent.

## Servers registered twice

If your own Claude Code config also registers `freecad`, `cadcraft`, `blender` or `bambu-studio`, their tools appear
twice under two prefixes, and the model has to guess between them. The `fabrication-doctor` skill lists the names it
finds in `~/.claude.json` (never their values, which may hold tokens). Removing one copy is your call, for example
`claude mcp remove freecad -s user`.
