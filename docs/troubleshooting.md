# Troubleshooting

Start with the doctor: `/fabrication:fabrication-doctor` in Claude Code, or ask it to check your fabrication setup.
It runs every check below that can be run read-only, and says what to fix first. This page is for what it finds, and
for what it can't.

## A server won't connect

Claude Code's `/mcp` lists the plugin's servers as `plugin:fabrication:<server>`, and marks the ones that failed.
Each launcher, when it can't start its server, says why on stderr and exits:

| Message | Fix |
|---|---|
| `bambu-studio-mcp: no build at <dir>/dist/bin.js` | Build that checkout, or clear the `bambu_studio_mcp_dir` option to use the published package |
| `bambu-studio-mcp: node not found` | Install [Node.js](https://nodejs.org) 20 or later |
| `freecad: uv not found` | Install [uv](https://docs.astral.sh/uv/) |
| `blender: uv not found` | Install [uv](https://docs.astral.sh/uv/) |
| `blender: no Blender at <path>` | Fix the `blender_path` option, or clear it |
| `blender: Blender not found` | Install Blender, or set `blender_path`. The server still starts; its `_for_cli` tools need Blender |
| `cadcraft: cadcraft-cli not found` | Install `cadcraft-cli`, or set the `cadcraft_cli` option |

The launchers look for uv on PATH, then in `~/.local/bin` and `/opt/homebrew/bin`. The `bambu-studio` server needs
`npx`, from Node.js 20 or later, unless you point it at a local build.

After you fix the cause, restart Claude Code, or reconnect the server: `/mcp`, the server, Reconnect.

## `uvx` runs the wrong thing

Check `uvx --version`. It should print `uvx` and a version. If it prints `uv` and a version, a version manager's shim is
running plain uv in place of uvx (found with proto's shims), and anything configured as `uvx <tool>` fails to start.

The plugin isn't affected: its servers run through `uv tool run`, and a test fails if one is ever started through
`uvx`. MCP servers in your own config that use `uvx` are affected: change them to `uv tool run <tool>`, or fix the
shim.

## The freecad tools fail

The `freecad` server reaches FreeCAD through the FreeCADMCP add-on. Check, in order:

1. FreeCAD is open.
2. The add-on is in FreeCAD's `Mod` folder, as `Mod/FreeCADMCP` (on macOS, for FreeCAD 1.1:
   `~/Library/Application Support/FreeCAD/v1-1/Mod/`). If the workbench is missing, FreeCAD's Report view shows why.
3. Its RPC server is running: the **MCP Addon** workbench, **Start RPC Server**, or turn on **Auto-Start Server**.
   This shows it listening:

   ```sh
   lsof -nP -iTCP:9875 -sTCP:LISTEN
   ```

4. The add-on matches the server: the plugin pins freecad-mcp 0.1.27, so take the add-on from its `v0.1.27` tag.

The headless builds (`freecadcmd build.py`) need none of this. And never run a `build.py` inside the FreeCAD window:
it ends with `os._exit`, which closes FreeCAD.

## The live Blender tools fail

The `blender` server's documentation search and its `_for_cli` tools work without Blender open. The tools that work on
the Blender you have open need its "MCP" add-on:

1. Blender is 5.1 or later: `blender --version`.
2. The add-on is installed and enabled: `blender --command extension list` shows `mcp`. To install it, see
   [getting started](getting-started.md#blender-blenders-own-mcp-server).
3. Blender is open, and the add-on's server is listening (it starts by itself a moment after Blender opens):

   ```sh
   lsof -nP -iTCP:9876 -sTCP:LISTEN
   ```

   If not, start it from the add-on's preferences, which also hold its port and its auto-start switch.

Never register `uvx blender-mcp` yourself: that's an unrelated server on PyPI with the same package name.

## Bambu Studio's tools fail, or refuse

`bambu_doctor` reports what it sees. The usual causes:

- **Permissions.** `permissions.accessibility` or `permissions.screenRecording` is false. Turn them on for the app that
  runs Claude Code (your terminal, or the Claude app) in System Settings > Privacy & Security > Accessibility, and
  Screen & System Audio Recording. Then restart that app.
- **Language.** Bambu Studio must be in English: the server reads its labels.
- **Several projects open.** Bambu Studio runs one process per project. With more than one, every call needs a `pid`
  or a `project`, or it refuses as `AMBIGUOUS`.
- **A dialog in the way.** If opening a file times out, Bambu Studio is probably asking something about it. Look at
  it yourself; the skills don't answer dialogs they haven't read.

The server's error codes:

| Code | Meaning | What to do |
|---|---|---|
| `NO_INSTANCE`, `AMBIGUOUS` | No Bambu Studio instance, or several | `bambu_instances`, then pass `pid` |
| `TIMEOUT` | A window, a slice or a dialog never came | Look at the screenshot; look at Bambu Studio |
| `STALE` | The preview is too old (10 minutes), used, or the dialog moved | Preview again |
| `MISMATCH` | The dialog changed, or differs from `expect` | Read it back; fix the project, or preview again. If the slot can't be read, sending without the slot check is your call alone (`print-a-plate`) |
| `PRINTER_BUSY` | A print is running, preparing or paused, or the state can't be read | Nothing can be sent: wait until the print is finished, then preview again |
| `NOT_READY` | A warning in the dialog, or Send is disabled | Read what the dialog says |
| `DECLINED` | You said no in the macOS dialog (sends from the shell) | Nothing was sent |
| `PERMISSION_*` | Accessibility or Screen Recording is missing | See permissions above |

## Every tool appears twice

The same server is registered by the plugin and by your own config, so its tools show under two prefixes. The doctor
lists the server names in `~/.claude.json` (only the names: the values can hold tokens), and you can check a project's
`.mcp.json` too. Keep one copy: remove yours (`claude mcp remove freecad -s user`, say), or keep it and turn the
plugin's off in `/mcp`.

## A server is behind after an update

`/reload-plugins` loads a new plugin version, but keeps the live connection of a server whose configuration didn't
change, and a running server keeps the version it started with. The `bambu-studio` server's configuration doesn't
change between its releases (it asks npx for any 0.x), so it runs under a supervisor that restarts it in place:

```sh
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/bambu_studio_mcp_update.py" --prepare
```

run from the session (the doctor does). It has npx fetch the new release, restarts the server, and says
`restarted 1 server: now <version>`. The `bambu_*` tools stay connected; Claude Code fetches their list again. Not
while a print is being sent. Right after a release, npm can answer "no matching version" for a minute; the script
retries.

It says to reconnect (`/mcp`, `plugin:fabrication:bambu-studio`, Reconnect) when it can't ask the supervisor:

- the server was started without the supervisor: by a plugin older than 0.7.0, or with `FABRICATION_MCP_SUPERVISOR=0`;
- the shell can't signal the supervisor, as a sandboxed shell may not.

Two other answers need no reconnect. If the new version didn't start, the old one keeps serving and the message says
why: a reconnect would only start the failing version again, so run the check later (npm may need a minute after a
release). If a call in flight holds the restart up, the restart finishes by itself when the call ends.

A reconnect is also what loads a changed option, or a plugin update that changes the launcher or the supervisor: the
supervisor keeps the environment and the code it started with.

## A bambu-studio call says its outcome is unknown

The server was restarted, or crashed, while the call ran. Before a restart, the supervisor lets calls in flight finish,
for up to 11 minutes, and answers one still running then with this error rather than leave it hanging. Check the
state before repeating anything that changes it: for a send, `bambu_status` first, then a fresh `bambu_preview`.

If the server keeps crashing, its own messages are in Claude Code's MCP logs, beside the supervisor's, which start
with `mcp-supervisor[bambu-studio]`. To rule the supervisor out, start Claude Code with `FABRICATION_MCP_SUPERVISOR=0`
in its environment: the launcher then runs the server directly, as before 0.7.0.

## The slicer's output went missing, or landed in the wrong place

- **A `result.json` appeared in your repository.** Bambu Studio's command-line slicer writes it into its working
  directory, even for `--help`. Run it in a subshell that changes into the output folder, never from a repository's
  root.
- **The exported 3MF isn't there**, though the log says it was exported and the exit code was 0: `--outputdir` must be
  an absolute path with `--export-3mf`. Check that both files exist.
- **The slice ran, but on the wrong settings.** Exit 0 isn't success: check `result.json` exists and its
  `return_code` is 0. Presets taken straight from Bambu Studio's system folder slice without error on the wrong
  settings; flatten them with [`bambu_presets.py`](helper-scripts.md#bambu_presetspy).
- **A 3MF from another tool crashes the slicer.** A plain mesh 3MF with no project block can make it exit 139. Export
  STLs and slice those.

## Bambu Studio dropped my settings

A project exported by the command-line slicer opens in the app on stock presets, unless it names its changes. Run
[`project_presets.py`](helper-scripts.md#project_presetspy) on it after every export (the `keep-project-settings`
skill).

## Still stuck

Open an issue with the doctor's output and your versions: the bug report form asks for both. Take out anything
private first: printer names and serial numbers, paths under your home folder, camera pictures.
