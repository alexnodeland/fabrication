# Fit table, with sources

Every number here was chosen for a real part. None had been confirmed by a print when this was written
(2026-12-01): the pcie-box's first test plate was stopped a few layers in, gridfinity-x2d's coupons and xiangqi's
coupons were not yet printed. Treat them as starting values and record the coupon's verdict next to them.

## Pins and hardware

| Fit | Number | Project, parameter | Notes |
|-----|--------|--------------------|-------|
| 5 mm dowel, press, horizontal hole | Ø5.1 | pcie-box `PIN_PRESS` | ears (base) and knuckles (cover); won't press: 5.2 or ream with a 5 mm drill |
| 5 mm dowel, free swing, vertical hole | Ø5.4 | pcie-box `PIN_FREE` | the clasp; 0.2 radial play, which the clasp's preload allows for |
| 4 × 6 mm magnet pocket | Ø4.1 | xiangqi `MAG_R` | needs at least 4.05; measured at the print pause |
| Board magnet pocket | Ø4.09 × 6.2 deep | xiangqi `MAG_D`, `MAG_POCKET` | |
| ½-inch (12.7 mm) steel disc pocket | Ø13.2 × 1.3–1.4 deep | xiangqi `WDISC_D`, `DISC_D` | needs at least 12.9; also takes 3/8-inch and 10 mm discs; slack on the hidden side |
| 6 × 2 mm Gridfinity magnet | Ø6.5 × 2.4 deep | kennetek `MAGNET_HOLE_RADIUS`, `MAGNET_HOLE_DEPTH` | depth = magnet 2 + two 0.2 layers |
| 6 × 2 mm magnet, press | crush ribs to Ø5.9, 8 ribs | kennetek `MAGNET_HOLE_CRUSH_RIB_*` | "experimentally chosen for a press fit"; 30 ribs don't print at 0.4 |
| 6 × 2 mm magnet, "refined" press | Ø5.86 × 1.9 | kennetek `REFINED_HOLE_*` | |
| Magnet in an enclosure | crush ribs | lynx | press-fit, ribs instead of a tight round hole |

## Lids, slots, pockets

| Fit | Number | Project, parameter | Notes |
|-----|--------|--------------------|-------|
| Lid over a lip, friction or locating | 0.20 per side | pcie-box `FIT` | tight 0.25, sloppy 0.15; once clasps hold the lid it only has to locate it |
| PCB in a slot | 1.621 for 1.57 | the source model's slot | coupon ladder +0.1, +0.2 |
| Stored chess piece in a well | Ø22 for Ø21.4 (0.3 per side) | xiangqi | 0.8 mm headroom over the pieces |
| Hotend heatsink, uncertain width | 1.2 per side | gridfinity-x2d `C_HS` | covers 17.6 (orthographic photos) and ~19.8 (a tray photo) |
| Hotend sleeve channel | 0.5 per side | gridfinity-x2d `C_SLV` | |
| Silicone sock outline | 1.0 offset | gridfinity-x2d `C_SOCK` | soft part, so loose |
| Gridfinity bin in a baseplate | 0.25 per side (41.5 bin on a 42 grid) | the standard | built into the profile |

## Print-in-place

| Fit | Number | Project | Notes |
|-----|--------|---------|-------|
| Cone pin in a cone socket, 45° | 0.45 clearance | xiangqi hinge | needs no support; the style of the source model's case hinge |
| Between knuckles | 0.5 | xiangqi `KN_GAP` | was 0.8; welded or stiff: raise it |
| Anywhere in the fold, 0° to 180° | ≥ 0.40 | xiangqi fold sweep check | the halves' closest point |

## Rules of thumb (not from these projects)

| Fit | Gap per side |
|-----|--------------|
| Press | 0 to 0.1 |
| Friction | 0.1 to 0.2 |
| Slip | 0.2 to 0.3 |
| Free | 0.3 to 0.5 |
| Print-in-place | 0.4 and up |

PETG strings and swells a little more than PLA: start one step looser. A 0.2 mm nozzle or 0.1 mm layers tighten what
the printer can hold; a 0.6 nozzle loosens it.
