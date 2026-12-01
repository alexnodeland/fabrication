# Worked examples

## The X2D hotend (gridfinity-x2d, 2026-11-25)

The brief: hold two Bambu Lab X2D quick-swap hotends in a Gridfinity bin; use other people's holders for the sizes,
not calipers.

- **Scale:** the Bambu store lists "Length 49.2 mm". Its product shots FAH059 (front), FAH060 (side) and FAH061
  (high-flow) are near-orthographic on white. Each was measured pixel-exact and scaled by that length.
- **What the photos gave**, with u along the axis from the top of the inlet stub:

  | Feature | Number |
  |---------|--------|
  | Inlet stub | Ø4.7 × 3.3 long |
  | Heatsink | 17.6 wide (label face) × 21.8 deep (fins) × 15.9 long, u 3.3 to 19.2 |
  | Neck | Ø4.9, to u 22.0 |
  | Steel sleeve | a flat bar 9.9 × 5.7 × 21.6 |
  | Latch tab | sticks out 5.0 from the axis, u 22.1 to 23.5 |
  | Tip | Ø2.95 to Ø1.25 |

  The high-flow hotend has the same envelope to within 0.5 mm.
- **Layout and orientation** came from Maxx Design's and Martin's MakerWorld holders: their photos only, no files.
- **The disagreement:** a tray photo scaled the heatsink to about 19–19.8 mm wide, partly from perspective. The
  pocket clearance became 1.2 mm a side (a 20.0 pocket), which takes either. The coupon decides.
- **The clearances:** heatsink 1.2 a side, sleeve 0.5, sock 1.0. Deliberately loose, because a storage pocket loses
  nothing by it.

## The silicone sock (same project)

- The outline's **proportions** came from Bambu's P2S/X2D sock photo: traced in pixels (135 × 236 px for the sock),
  then scaled so its width is the sock's width.
- The **absolute size, 19.5 × 34.1 mm**, was triangulated from two other photos: the X2D wiki's toolhead photo and a
  2x1 three-sock holder (a Gridfinity 2x1 bin is 83.5 mm long: a known length in the shot).
- The **thickness, 16.5 mm, is an estimate**: no side view exists online. It sets how high the socks stand (22.5 mm,
  under the 25.4 mm lip top). The sock coupon is 8 mm deep: it tests the outline, not the thickness.

## The PCIe cards (pcie-box, 2026-12-01)

- **From the spec:** board 1.57 thick, full-height 111.15, half-length 167.65, bracket 18.42 wide and 1.0 thick,
  component heights 14.47 and 2.67 for a single-slot card.
- **From the person:** tallest card "about 5 in", longest "about 6.5 in". 127 mm was taken as measured from the bottom
  of the gold fingers, the worst reading, since the bracket reaches below them. The longest fits under the half-length
  number, with a 15 mm bay for margin.
- **Not measured, and said so:** where the gold-finger tab starts past the bracket (likely 20–30 mm, from the source
  model's slot positions), and the bracket edge behind the board's centre line (3.2, an estimate). The rails were made
  long enough to grip a tab starting anywhere up to 30 mm out, and a check holds that.
- **What the checks can't know:** the box's fit checks are "only as good as the dummy's numbers". The README says so.

## Silhouette script, checked

`templates/silhouette.py` was run on a synthetic stepped part drawn at 20 px/mm (stub Ø4.7, heatsink 21.8 × 15.9,
neck Ø4.9, sleeve 5.7, a taper, a tip 2.95 to 1.25). Sharp, it read every segment exactly. Blurred by 1.2 px with the
threshold halfway, the widths came out within 0.1 mm (2 px), and the gentle taper merged into the sleeve's segment:
its start and end widths (5.6 and 1.15) still show it.
