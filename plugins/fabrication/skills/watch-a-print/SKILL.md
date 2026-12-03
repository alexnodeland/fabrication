---
name: watch-a-print
description: Watch a running Bambu Lab print's start and first layers through the printer camera and status (bambu_camera, bambu_snapshot, bambu_status), and report what good or bad looks like so the person can decide whether to stop it. Use right after a print starts, or when someone asks "how's the print going", "is the first layer OK", "check the printer", "is it stringing".
---

# Watch a print

The first layers decide most prints. Watch them, say plainly what you see, and leave every decision to stop
to the person.

## The tools

- `bambu_status {pid}`: `state` (`preparing`, `printing`, `paused`, `finished`, `canceled`, `failed`), `stage`
  ("Homing toolhead"), `percent`, `layer` `{current, total}`, `remaining`, `finish`, and a screenshot of the
  Device tab.
- `bambu_camera {frames?, seconds?}`, **first choice when the plugin's `printer_camera_host` option is set**: live
  frames straight from the printer's own camera stream on the LAN, each stamped with this Mac's time. No Bambu
  Studio window, no clicks. `frames: 4, seconds: 60` gives four frames over a minute, good for a first layer. Its
  access code comes from the Keychain only; never ask the person for it in chat. `CAMERA_NOT_CONFIGURED` or
  `CAMERA_NO_ACCESS_CODE`: say how to set it up (README, Options) and fall back to the snapshot.
- `bambu_snapshot {pid}`: Bambu Studio's camera panel, cropped, and `capturedAt`. Bambu Studio closes its live view by
  itself after a while and then shows an old still ("Temporarily closed", "Non-live image"). Snapshot then
  presses the view's play button and waits 6 s for the stream. Check `capturedAt` is within the last minute;
  if not, call it again.
- **A still from before the print** can come back too: a non-live picture whose `capturedAt` predates the print's
  start (2026-12-02). Check the time against when the print started before judging a first layer from it. If it
  stays stale, say so, and ask the person to look at the printer, or go by the status: the layer count and the
  temperatures on its screenshot.
- Both switch Bambu Studio to its Device tab. Tell the person if they are working in the app.
- With several Bambu Studio instances open, pass `pid`. Every instance's Device tab shows the same printer.

## Cadence

1. **Start sequence:** `bambu_status` every minute or two. The stage moves through homing, heating, levelling
   and calibration. On the X2D this takes about 5 minutes before any plastic goes down.
2. **First layer:** a frame about every minute (`bambu_camera`, or a snapshot), with the status for the layer number, until layer 2 starts.
   A slowed first layer is a big share of the job. On the PCIe test plate, with a 30 mm/s first layer and a
   5 mm brim, it was about 18 %: the G-code's progress reads 21 % when layer 2 begins, start sequence
   included. Don't read early progress as the rate for the whole print.
3. **Layers 2, 3 and 4:** one look each. Parts lift and strings start here.
4. **After that:** every 15 to 30 minutes, or when the person asks. Tall, thin parts deserve a look when they
   pass half height.

## What good looks like

- Lines continuous, flat and even in width, touching their neighbours with no gaps.
- The brim complete, flat, and attached all the way round. Corners down.
- Every part's outline complete, and each part where the plate put it.
- Clean travel between parts: no threads across the gaps.

## What bad looks like

- **Spaghetti:** loose, curly strands or a nest, often near the nozzle. Something came loose or never stuck.
- **Lifted corners or edges:** a corner curling up, a brim peeling, light under an edge.
- **Strings between parts:** fine threads across the gaps between parts. They get worse with every layer.
- **A loose loop:** a line of extrusion that didn't stick and is being dragged round by the nozzle.
- **A moved part:** a part shifted or knocked over. Everything printed on top of it fails.
- **Gaps or thin lines:** under-extrusion: a clog, an empty or tangled spool, wet filament.
- **Ridges or a scraped look:** the nozzle too close.
- **Nothing coming out** while the head moves.

## Report and let the person decide

1. Say what you see, which layer, and how sure you are. The camera is small and far away: "a corner of the
   left rim half looks lifted, about 2 mm, layer 3 of 254; not certain from this angle".
2. If it looks bad, say what it usually means and what happens next if it runs on.
3. Stopping is the person's call, on the printer's screen or in Bambu Studio's Device tab. The tools have no
   pause or stop, by design. Don't look for another way to stop it.
4. If it was stopped, write down what happened and at which layer, with a snapshot, then go to `fix-a-print`.

## Real case: the PCIe box test plate, 2026-12-01

The status right after the send read "Layer: 0/254", "Homing toolhead", 1h26min48s, 56.50 g. A few layers in,
strings ran between the parts and the first layer wasn't sticking, so the person stopped it. The fixes are in
`fix-a-print`.
