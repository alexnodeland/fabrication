# Printing safely

Sending a job starts a real machine: a hot nozzle and a heated bed, moving on their own. So the plugin puts a person
between every request and every print, and several checks around that person. None of them is enough alone. This page
goes through each, in the order a print meets them, and ends with what has and hasn't run on a real print yet.

## The rule

**Every print needs the person's explicit go for that print, and their word that the bed is clear.** A go for an
earlier plate doesn't carry over, a reprint is a new print, and "looks good" about the numbers isn't a go.

## The layers

```mermaid
flowchart TD
    ask["You ask for a print"]
    skill["The print-a-plate skill:<br/>status, slice, preview"]
    busy{"Printer idle?"}
    read["Claude reads the job back:<br/>printer, plate, time, grams, slots"]
    go{"Your go, and the bed is clear?"}
    prompt{"Claude Code's prompt:<br/>approve this send?"}
    send["bambu_send: reads the dialog again,<br/>compares it with what you agreed, clicks once"]
    watch["watch-a-print: the first layers"]
    stop(["Nothing is sent"])

    ask --> skill --> busy
    busy -->|"no: PRINTER_BUSY"| stop
    busy -->|"yes"| read --> go
    go -->|"no"| stop
    go -->|"yes"| prompt
    prompt -->|"declined, or nobody to answer"| stop
    prompt -->|"approved"| send --> watch
```

### 1. The skill asks first

The `print-a-plate` skill runs the steps in order, and stops for the person:

1. `bambu_doctor`: permissions, versions, open Bambu Studio instances. Projects that are done are closed
   (`bambu_close`), so their windows don't stack up.
2. `bambu_open`, then `bambu_status`. The printer must be idle, finished or canceled. Printing, preparing or paused
   means stop: a job is never queued behind another. After a finished or canceled job, its parts may still be on the
   bed.
3. `bambu_slice`, and a look at its screenshot.
4. `bambu_preview`, which opens Bambu Studio's Send print job dialog and reads it.
5. A read-back, in one short message: printer, plate, time, grams, filaments and slots, and every notice the dialog
   shows, word for word. Then the question: is the bed clear, and shall I send it?
6. Wait for a yes to this print, and a yes that the bed is clear.

The skill never calls `bambu_send` while the printer is printing, not even as a test that would be refused: an
approval prompt during a print teaches approving sends without looking.

### 2. The preview refuses while a print runs

`bambu_preview` reads the printer's Device tab before it opens anything. While the printer is printing, preparing or
paused, or when its state can't be read, it refuses with `PRINTER_BUSY`: it fails closed. Then it opens nothing and
returns no token. Bambu Studio's own "printer is busy" notice in the dialog is one more refusal.

### 3. Claude Code asks you, every time

`bambu_send` is marked `anthropic/requiresUserInteraction`. So Claude Code asks you before every call:

- in every permission mode, with no "don't ask again";
- on Remote Control too, so you can approve from your phone;
- and a run with nobody to answer is denied.

The prompt shows the whole job the send expects: job, printer, plate, time, grams, slots and materials. No agent can
answer it. In this plugin, that prompt is the confirmation: the plugin sets `BAMBU_STUDIO_MCP_CONFIRM=client`, so the
server doesn't also ask in a macOS dialog.

### 4. The send checks again, and clicks once

`bambu_send` takes the preview's token and an `expect`: the job you agreed to, copied from the preview. It reads the
dialog again and refuses when:

- the dialog moved or closed, or changed since the preview (job, printer, plate, time, weight, or which AMS slot feeds
  which filament);
- it differs from `expect` (when the dialog's AMS slot can't be read at all, `expect.slots` refuses too: nothing is
  sent, and whether to send without the slot check, or press Send yourself, is your call alone);
- it shows a problem, or Bambu Studio has disabled its Send button.

The token lasts 10 minutes. The send clicks Send once and never retries. Its result is one of:

| Result | Meaning | What happens next |
|---|---|---|
| `started` | The Device tab shows the job printing or preparing | Watch the first layers |
| `unconfirmed` | The dialog closed, but the Device tab doesn't show the job yet, or shows it "Downloading" | Wait, check `bambu_status`: a download is the print starting. **Never send again**: a second send can start a second job |
| `not-sent` | The dialog stayed open; its text is in the result | Fix the cause, preview again, and get a new go |

### 5. The print guard

The plugin's PreToolUse hook, [`guard-print.sh`](../plugins/fabrication/hooks/scripts/guard-print.sh), reads every
shell command Claude Code is about to run. It refuses one that would skip a person's confirmation:

- `bambu-studio-mcp ... send ... --yes`, or the same through a local build's `bin.js`;
- anything that sets `BAMBU_STUDIO_MCP_ALLOW_UNCONFIRMED` or `BAMBU_STUDIO_MCP_CONFIRM`.

Those switches are for a person to set in their own config, never for an agent. From the shell without them,
`bambu-studio-mcp send` asks in a macOS dialog, with Cancel as the default, and takes no answer within two minutes as a
no.

The guard matches the command's text. It's a backstop for an agent that reaches for the shell, not a sandbox, and on
input it can't read it lets the command through. The prompt in layer 3 is the safeguard that counts.

### 6. Nobody but you stops a print

The tools have no pause, stop, home or move, by design. While a print runs, `watch-a-print` looks at the first layers
through `bambu_status` and `bambu_snapshot`, and says what it sees and how sure it is. Stopping is your call, on the
printer's screen or in Bambu Studio's Device tab.

### 7. No driving around the tools

The skills never click, type or press Return in Bambu Studio themselves, and stop at any dialog they don't recognise.
The `fabrication-doctor` skill never opens anything in Bambu Studio to test it, and never sends a print.

## What you can do

- Read the read-back before you say yes, and the prompt before you approve it. They should say the same thing.
- Say the bed is clear only when you've seen it.
- Decline anything you didn't ask for. A declined send is simply not sent.
- Keep `BAMBU_STUDIO_MCP_CONFIRM` and `--yes` out of anything an agent can run.

## What has run on a real print

This is an early project, and the `print-a-plate` skill says plainly what had been proven as of 2026-12-01:

- `bambu_status` and `bambu_snapshot` had been proven on a real print.
- One send had been done by hand-run scripts.
- Opening, slicing, previewing, canceling and sending through the tools had not yet run on a real print.

So watch the first prints through the tools closely. bambu-studio-mcp's README says it was tested on Bambu Studio
02.09.02.62 and macOS 27.2.1, with a Bambu Lab X2D; on other versions its `bambu_doctor` warns about what it sees.

## Reporting a way around this

If you find a way for a print to start without a person's go, report it privately, as [SECURITY.md](../SECURITY.md)
describes. It counts as a vulnerability.
