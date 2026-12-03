# Getting started

This page installs the plugin, sets up what each part of it needs, and checks the result. You don't need everything
at once: set up what the work in front of you uses, and add the rest later.

## What each part needs

| To | You need |
|---|---|
| Design parts in code (`freecad-build` and the design skills) | FreeCAD, for its headless `freecadcmd` |
| Render them (`render-and-review`) | Blender |
| Slice them (`bambu-cli-slicing`, `keep-project-settings`) | Bambu Studio, for its command-line slicer, and Python 3 |
| Print and watch (`print-a-plate`, `watch-a-print`) | macOS, Bambu Studio, Node.js 20 or later, and two macOS permissions: the `bambu-studio` server |
| Drive a running FreeCAD | the `freecad` server: uv, and FreeCAD's MCP add-on |
| Search Blender's API, work in a background Blender, drive a running one | the `blender` server: uv, Blender 5.1 or later, and for the live tools Blender's MCP add-on |
| Draft in 2D | the `cadcraft` server: `cadcraft-cli` |

The skills and the paths they use were written on macOS: FreeCAD, Blender and Bambu Studio in `/Applications`, or
Blender from Homebrew. The printing side runs only on macOS, because the `bambu-studio` server drives Bambu Studio's
window.

## 1. Install the plugin

Add the marketplace, then install the plugin from it:

```sh
claude plugin marketplace add alexnodeland/fabrication
claude plugin install fabrication@fabrication
```

Or in one step. Inside Claude Code 2.1.275 or later:

```text
/plugin install fabrication --marketplace alexnodeland/fabrication
```

From the shell, with Claude Code 2.1.292 or later: `claude plugin install fabrication --marketplace alexnodeland/fabrication`.

`claude plugin install` installs for your user by default; `--scope project` or `--scope local` installs it for one
project instead.

## 2. Set up the servers

Each MCP server starts through a launcher in the plugin's `scripts/` folder. A launcher that can't find what it needs
says so and exits, and that server shows as failed in Claude Code's `/mcp`. The others carry on.

### bambu-studio: Bambu Studio on macOS

1. Install [Bambu Studio](https://github.com/bambulab/BambuStudio/releases) in `/Applications`, log in, and select
   your printer.
2. Set its language to **English**: the server reads its labels.
3. Install [Node.js](https://nodejs.org) 20 or later. The server runs from npm through `npx`, under a small Node
   supervisor that lets it be restarted onto a new release without a reconnect.
4. Give the app that runs Claude Code (your terminal, or the Claude app) two permissions, in System Settings >
   Privacy & Security:
   - **Accessibility**, to press keys and click;
   - **Screen & System Audio Recording**, to read Bambu Studio's window.

   Then restart that app.

bambu-studio-mcp's own README says it was tested on Bambu Studio 02.09.02.62 and macOS 27.2.1, with a Bambu Lab X2D.
Other versions may work; its `bambu_doctor` tool warns about what it sees.

To run a local build of bambu-studio-mcp instead of the published package, set the `bambu_studio_mcp_dir` option to
its checkout, built so that `dist/bin.js` exists.

### freecad: a running FreeCAD

The headless builds don't need this server. It's for looking at a model in a running FreeCAD, and probing it.

1. Install [FreeCAD](https://www.freecad.org). The `freecad-build` skill's template was run on FreeCAD 1.1.4.
2. Install [uv](https://docs.astral.sh/uv/). The launcher runs `freecad-mcp==0.1.27` with `uv tool run`, and uv
   supplies the Python 3.12 the server needs.
3. Install the FreeCADMCP add-on from freecad-mcp's repository, at the version the plugin pins:

   ```sh
   git clone --branch v0.1.27 https://github.com/neka-nat/freecad-mcp.git
   mkdir -p ~/Library/Application\ Support/FreeCAD/v1-1/Mod
   cp -R freecad-mcp/addon/FreeCADMCP ~/Library/Application\ Support/FreeCAD/v1-1/Mod/
   ```

   That folder is FreeCAD 1.1's on macOS. For other versions and systems, see freecad-mcp's
   [installation guide](https://github.com/neka-nat/freecad-mcp/blob/v0.1.27/docs/installation.md).
4. Restart FreeCAD, pick the **MCP Addon** workbench, and click **Start RPC Server**. Its **Auto-Start Server**
   option starts it with FreeCAD from then on. It listens on port 9875, on localhost.

### blender: Blender's own MCP server

1. Install [Blender](https://www.blender.org) 5.1 or later.
2. Install [uv](https://docs.astral.sh/uv/). The launcher runs Blender Lab's server from its source, pinned to the
   commit of its v1.0.3 release.
3. If the launcher doesn't find Blender, set the `blender_path` option. It looks for `blender` on PATH, then
   `/opt/homebrew/bin/blender`, then `/Applications/Blender.app`.

That's enough for the API and manual search, and for the tools that work on a `.blend` file in a background Blender
(their names end in `_for_cli`). The tools that work on the Blender you have open need its MCP add-on:

1. Download `mcp-1.0.3.zip` from the [v1.0.3 release](https://projects.blender.org/lab/blender_mcp/releases).
2. With Blender closed, install and enable it:

   ```sh
   blender --command extension install-file -r user_default -e mcp-1.0.3.zip
   ```

3. Open Blender. The add-on, named "MCP", starts its server on `localhost:9876` by itself, a moment after Blender
   starts. Its preferences hold the host, the port and the auto-start switch.

### cadcraft: 2D drafting

1. Download `cadcraft-cli` for macOS from [CADCraft's releases](https://github.com/storytold/cadcraft/releases)
   (`cadcraft-cli-<version>-macos-universal.zip`).
2. Put it on your PATH or in `~/.local/bin`, or set the `cadcraft_cli` option to where it is.

Nothing else depends on this server. Without `cadcraft-cli` it doesn't start, and the rest of the plugin works.

### The slicer and the helper scripts

The `bambu-cli-slicing` skill runs Bambu Studio's own command-line slicer, which is the app's binary:
`/Applications/BambuStudio.app/Contents/MacOS/BambuStudio`. The preset scripts are Python 3, standard library only,
and read the presets Bambu Studio keeps in `~/Library/Application Support/BambuStudio/system/`. Nothing else to
install.

The `remix-a-model` skill's measuring script is standard-library Python too. Its plots and contact sheets run
through [uv](https://docs.astral.sh/uv/), which fetches matplotlib or Pillow for the run, and its quick renders run in
Blender.

## 3. Set the options

| Option | What it is | Blank means |
|---|---|---|
| `bambu_studio_mcp_dir` | A local, built checkout of bambu-studio-mcp; its `dist/bin.js` runs | A 0.x release from npm, normally the newest, through `npx` |
| `cadcraft_cli` | The `cadcraft-cli` binary | `cadcraft-cli` on PATH, then `~/.local/bin` |
| `blender_path` | The Blender the `blender` server runs in the background | `blender` on PATH, then `/opt/homebrew/bin/blender`, then `/Applications/Blender.app` |

All three can stay blank. To set them, run `/plugin configure fabrication` inside Claude Code, or pipe a JSON object
to the CLI (options you leave out keep their values):

```sh
echo '{"cadcraft_cli": "~/bin/cadcraft-cli"}' | claude plugin configure fabrication --values-stdin
```

A leading `~` is expanded by the launchers. Restart Claude Code, or reconnect the server in `/mcp`, for the servers to
pick up a change: a running server keeps the environment it started with, through the `bambu-studio` server's
restarts in place too.

## 4. Run the doctor

In Claude Code:

```text
/fabrication:fabrication-doctor
```

Or ask in words: "check my fabrication setup". The `fabrication-doctor` skill checks, in order: Bambu Studio and its
permissions, the `bambu-studio` server and whether it is the newest release, the command-line slicer, FreeCAD, the
`freecad` server and its add-on, Blender and the `blender` server with its add-on, `cadcraft-cli`, MCP servers
registered twice, and the print guard. Every check is read-only. It ends with a table and the one thing to fix
first, for example:

| Check | Result | Fix |
|---|---|---|
| Bambu Studio | installed, Accessibility and Screen Recording ok | none |
| freecad MCP | fails to connect: nothing on port 9875 | Open FreeCAD, MCP Addon workbench, Start RPC Server |
| MCP duplicates | `freecad` also in `~/.claude.json` | Remove one copy (your call) |

It never opens anything in Bambu Studio to test it, and never sends a print.

## 5. Keep it current

```sh
claude plugin marketplace update fabrication
claude plugin update fabrication@fabrication
```

The new version loads in your next session, or after `/reload-plugins` in a running one. A server that is already
running keeps the version it started with until you restart it: `/mcp`, pick the server, Reconnect. The
`bambu-studio` server is the exception: the doctor restarts it onto a new release in place.
[Servers](servers.md#updating-a-server) has the details for each one.

## Next

- [A first project](a-first-project.md): from an idea to a printed part.
- [Printing safely](printing-safely.md): read it before your first print.
- [Troubleshooting](troubleshooting.md): when a check above fails.
