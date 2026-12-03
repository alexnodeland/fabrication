# X2D parts

Gridfinity parts for the Bambu Lab X2D and its spares, built and checked by `build.py`. More will join them here;
each follows [the standards](../STANDARDS.md).

## Hotend and sock holders

Two standard Gridfinity bins (2x1 footprint, 3U = 21 mm, with the standard 4.4 mm stacking lip) for the
Bambu Lab **X2D** quick-swap hotend (the same hotend family as H2D, H2S and P2S):

| File | What it holds |
|------|---------------|
| `out/x2d-hotend-bin-2x1x3u.stl` / `.step` | 2 hotends, labels up, head-to-tail, a finger scoop beside each heatsink |
| `out/x2d-sock-bin-2x1x3u.stl` / `.step` | 3 silicone socks, face up, in shaped pockets, with a finger strip across the dividers |
| `out/coupon-hotend-fit.stl` | one hotend pocket, cut down to axis height. **Print this first.** |
| `out/coupon-sock-fit.stl` | one sock pocket, 8 mm deep. **Print this first.** |
| `out/x2d-hotend-bin-2x1x3u-x1.3mf` / `out/x2d-sock-bin-2x1x3u-x1.3mf` | each holder sliced for the X2D in PLA: 52 min, 29.3 g (hotends); 53 min, 28.4 g (socks) |
| `out/coupons-plate.stl` / `.step` | both coupons on one plate (89.5 × 40.9 mm, 8 mm apart), so both print in one go |

Renders are in `render/`. `build.py` writes its checks to `out/report.json`.

### Print

Print flat on its feet with no supports. Every cavity is open from the top, and the feet are the standard chamfered profile.
PLA or PETG, 0.2 mm layers, 3 walls, 15 % infill. The hotend bin is plain-base (no magnet holes), per the brief.

### Fit: where the numbers come from (read before trusting it)

Nothing here was measured with calipers. All dimensions are scaled from Bambu Lab's own product photos.
Those photos are near-orthographic, on white backgrounds, and we measured them pixel-exact:

- **Hotend**: store photos FAH059 (front), FAH060 (side) and FAH061 (high-flow), scaled by the store's
  listed **Length 49.2 mm**. Inlet stub Ø4.7 × 3.3. Heatsink **17.6 wide (label face) × 21.8 deep (fins) × 15.9 long**.
  Neck Ø4.9. The steel sleeve is a flat bar, 9.9 × 5.7 × 21.6. A latch tab on the sleeve sticks out 5.0 mm from the axis.
  The high-flow hotend has the same envelope to within 0.5 mm.
  The layout and orientation follow Maxx Design's and Martin's MakerWorld holders (photos only, no files).
- **Sock (X2D/P2S)**: the outline proportions come from Bambu's P2S/X2D sock photo. The absolute size, **19.5 × 34.1 mm**, is
  triangulated from the X2D wiki toolhead photo and a 2x1 three-sock holder. **The thickness of 16.5 mm is an estimate.**
  No side view exists online.

Clearances: heatsink 1.2 mm per side, sleeve 0.5 mm, sock 1.0 mm per side. These are deliberately loose.
**The two photo methods disagree on heatsink width.** Bambu's orthographic product shots give 17.6 mm.
Maxx Design's tray photo scales to about 19–19.8 mm, partly from camera perspective. The 20.0 mm pocket takes either,
so **the coupon decides**. Lengthwise there is only 2 mm of slack. If the 49.2 mm length turns out to exclude the stub,
the hotend is about 7 % longer and will not fit, and the coupon will show that too.

### Geometry checks (`build.py` runs them on every build)

- The Gridfinity envelope is 83.5 × 41.5 × 25.4 mm. The foot profile is 0.8/1.8/2.15 and the lip profile is 0.7/1.8/1.9 going up from the rim (checked at four heights), from
  kennetek/gridfinity-rebuilt-openscad `standard.scad`. The lip keeps a 0.5 mm flat land so it prints.
- Both hotends seat with zero interference with the latch tab up or down, and lift straight out.
  They also clear each other. The hotend tops sit at **23.0 mm**: 2 mm above the 21 mm rim, 2.4 mm under the lip top.
- The socks seat and lift out. Their tops sit at 22.5 mm, which depends on the estimated thickness.
- Minimum walls: 1.2 mm under the heatsinks (inside the foot) and 1.25 mm over the gap between feet.
  The wall between the hotend channels is 2.0 mm and the sock dividers are 2.4 mm.
- Every STL is a single watertight solid.

Because the hotends stand 2 mm above the rim (still inside the lip), another bin can't stack on top while this one is loaded.
That's the price of labels-up in 3U. The heatsink is 21.8 mm through the fins.

### Change it

Every measured or estimated number is a named parameter at the top of `build.py` (`HS_W`, `HS_D`, `SOCK_T`,
`C_HS`, …). After printing a coupon, adjust the parameters and rebuild:

```sh
/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build.py   # ~8 s, rewrites out/ and report.json
/opt/homebrew/bin/blender -b -P render/render.py -- --samples 96      # ~3 min; add --preview for a fast pass
```
