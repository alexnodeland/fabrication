---
name: print-a-plate
description: Print a plate on a Bambu Lab printer through Bambu Studio with the bambu-studio MCP tools - open, slice, preview, read back, get the person's go, send, confirm it started. Use when someone says "print this", "send it to the printer", "start the print", "print the test plate", or hands over a .3mf to print.
---

# Print a plate

Sending starts a real machine. Every print needs the person's explicit go **for this print**, and their word
that the bed is clear. Nothing else stands in for either.

## Before you start

- A `.3mf` project to print: one saved by the app, or one from the CLI that has been through
  `keep-project-settings`. Never print the CLI's own G-code; the app slices it again in step 4.
- The plate, material and slots settled (`materials-and-plates`, `ams-and-colour`).
- Bambu Studio in English, logged in, showing the printer.

## Steps

1. **`bambu_doctor`.** Both permissions true, Bambu Studio installed, and read the warnings. It lists the open
   instances: Bambu Studio runs one process per project, so with more than one open, pass `pid` or `project`
   (the window title, the file name without `.3mf`) to every call. Without it the tools refuse as AMBIGUOUS.
   Close the projects you're done with (`bambu_close`) before opening the next, such as the last plate once its
   print has started: their windows stack at one spot, where a focus change can catch a click. Closing never touches the printer,
   and any open project reads its status.
2. **`bambu_open {file}`** with an absolute path. It returns the instance's `pid`; use it from here on. An
   instance that already shows this project, opened from the file as it is now, is used again
   (`reused: true`); one older than the file is closed first and the file opened anew. If it times out, Bambu Studio is probably asking something about the file. Ask the person to look; don't
   answer dialogs you haven't read.
3. **`bambu_status {pid}`.** It needs an open project, so it comes after the open. The printer must be
   `idle`, `finished` or `canceled`. If it is `printing`, `preparing` or `paused`, stop: never queue a job
   behind another. On `finished` or `canceled`, the last job's parts may still be on the bed; the person must
   clear it.
4. **`bambu_slice {pid}`.** It presses ⌘R and waits until Print plate turns on, then returns a screenshot.
   Look at it: the right parts on the plate, no error banner. If it times out, look at the screenshot before
   trying again: slicing may have failed, or only the wait may have.
5. **`bambu_preview {pid}`.** It opens the Send print job dialog and reads it. It returns a `token`, the
   dialog's fields (`job`, `duration`, `grams`, `printer`, `model`, `plate`, `filaments`, `notices`) and a
   screenshot. Look at the screenshot as well as the fields.
6. **Read it back to the person**, in one short message:

   > "Workshop X2D, Textured PEI plate, 1h27m, 56.5 g, white PLA from A2 on the main nozzle. No warnings.
   > Is the bed clear, and shall I send it?"

   Use the printer's real name from the dialog. Say any `notices` word for word. If the numbers differ from
   the CLI's by more than a minute or two or a few tenths of a gram, say so (`keep-project-settings`).
7. **Wait for the go.** It must be a yes to this print, and a yes that the bed is clear. A go for an earlier
   plate doesn't carry over. "Looks good" about the numbers isn't a go; ask. If they want a change:
   `bambu_cancel`, change it, then slice and preview again.
8. **`bambu_send {token, expect}`** with the whole job they agreed to, copied from the preview's dialog:
   `expect: {job, printer, plate, duration: "3h37m", grams: 176.09, slots: ["A1"], materials: ["PLA"]}`.
   Claude Code asks the person before it runs, showing these arguments, in the terminal or on their phone
   through Remote Control. Tell them it's waiting for them, and that only they can approve it.
   - The tool is marked `anthropic/requiresUserInteraction`: Claude Code prompts on every call, in every
     permission mode, and denies it when nobody can answer. Nothing you do approves it.
   - It reads the dialog again and refuses if it moved or closed, changed since the preview, doesn't meet
     `expect`, shows a problem, or its Send button is disabled (the printer can't take the job).
   - In this plugin the server relies on that prompt (`BAMBU_STUDIO_MCP_CONFIRM=client` in its config), so
     no Mac dialog follows. From the shell, `bambu-studio-mcp send` still asks in a macOS dialog, which
     gives up after 2 minutes as a no.
   - The token lasts 10 minutes. After that, preview again. If anything in the new reading differs, read it
     back and get the go again.
   - **If the dialog's slot can't be read,** a send with `expect.slots` refuses as `MISMATCH`. That is safe:
     nothing was sent. Look at the preview's screenshot. If it plainly shows the slot you expect, say so, and the
     person may choose either way: approve a send with `slots` and `materials` left empty (the job, printer,
     plate, time and grams still checked), or press Send in the dialog themselves. Never drop a field from
     `expect` without their say. (A fix to the dialog's parser is coming in bambu-studio-mcp; until then, this.)
9. **Read the result.** The tool clicks Send once and never retries.
   - `started`: the Device tab shows the job printing or preparing.
   - `unconfirmed`: the dialog closed but the Device tab didn't show the job yet. Wait 30 s and call
     `bambu_status`. **Never send again**: a second send can start a second job. A Device tab reading
     "Downloading...(100%)" means the printer has the file and the print is starting (2026-12-02).
   - `not-sent`: the dialog stayed open; its text is in `notices`. Tell the person, fix the cause, and start
     again from step 5, with a new go.
   - The person declined Claude Code's prompt, or (from the shell) the Mac dialog: stop and ask.
10. **Confirm it started.** `bambu_status`: state `printing` or `preparing`, the right job, a layer count
    (`0/254`), a stage such as "Homing toolhead", and the finish time. Tell the person.
11. **Watch the first layers:** `watch-a-print`.

## Rules

- Never skip the person's go. Never pass `--yes` or set `BAMBU_STUDIO_MCP_ALLOW_UNCONFIRMED` or
  `BAMBU_STUDIO_MCP_CONFIRM`: those are a person's to set. The plugin's hook refuses them from an agent.
- One go, one send. A reprint is a new print and needs a new go.
- **Never call `bambu_send` while the printer is printing**, not even a test with a made-up token that would
  be refused: check `bambu_status` first. An approval prompt during a print teaches approving sends without
  looking (a person declined exactly that, 2026-12-01).
- Never drive Bambu Studio around the tools: no clicks, keystrokes or Return presses of your own. Stop at any
  dialog you don't recognise and ask.
- Pausing and stopping are the person's, on the printer or in Bambu Studio. The tools have no stop.
- `bambu_close` stops with `DIALOG` when Bambu Studio asks something on the way out, such as whether to save.
  That question is the person's: ask them to answer it in Bambu Studio.

## Errors

| Code | Meaning | Do |
|------|---------|----|
| `DIALOG` (from `bambu_close`) | Bambu Studio asks something before closing | The person answers it in Bambu Studio |
| `NO_INSTANCE`, `AMBIGUOUS` | No instance, or several | `bambu_instances`, then pass `pid` |
| `TIMEOUT` | Window, slice or dialog never came | Look at the screenshot; ask the person |
| `STALE` | Preview too old, used, or the dialog moved | `bambu_preview` again |
| `MISMATCH` | Dialog changed, or differs from `expect` | Read it back; fix the project, or preview again. A slot it can't read: step 8, the person decides |
| `PRINTER_BUSY` | A print is running, preparing or paused, or the state can't be read | Nothing can be sent: wait for `bambu_status` to say finished, then preview again |
| `NOT_READY` | A warning in the dialog, or Send disabled | Tell the person what it says |
| `DECLINED` | The person said no in the macOS dialog (shell sends) | Stop and ask |
| `PERMISSION_*` | Accessibility or Screen Recording missing | `fabrication-doctor` |

As of 2026-12-02, open, status, slice, preview and send had all run through the tools on real prints
(bambu-studio-mcp 0.3.3, the first full send approved in Claude Code), and `bambu_close` (0.4.0) had closed
projects without a question. Watch a new version's first runs closely.
