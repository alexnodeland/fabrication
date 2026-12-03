# The lunchbox clasp (pcie-box), worked through

Two clasps hold the pcie-box cover on its base, one at the middle of each end. The build checks the geometry
exactly and estimates the forces. Everything below is from its `build.py` (`clasp_geometry`, `clasp_travel`,
`clasp_spring` and the swing and toe-stop checks) and README. Nothing had been printed when this was written.

`templates/clasp_math.py` holds the three functions whole, with these parameters; it needs only `math`.

## How it works

- **Hinge:** the clasp hangs from a 5 mm dowel pin through two knuckles on the cover (`PIN_PRESS` 5.1 there) and the
  clasp (`PIN_FREE` 5.4, so it swings).
- **Bow:** the clasp's plate is a circular arc bowed 2 mm outward (`CLASP_BOW`), 2.2 mm thick (`CLASP_T`), 16 wide.
- **Catch:** a second dowel pin through two ears on the base. A printed catch would face down and print badly.
- **Closing:** the nub on the clasp's foot passes under the catch pin's lowest point, so the clasp must stretch: the
  bow straightens a little. Then the nub rises into the pin's inner side. That's the click. Opening needs the same
  climb back, so it can't fall open.
- **Toe stop:** the foot's toe lands on the base's end face, which fixes the shut position. Without it the pin would
  keep pushing the clasp inward until its pull was gone.
- **Hold:** shut, it stays stretched 0.2 mm after the hinge's 0.2 mm of play, which keeps the cover pulled down on its
  step.
- **Parking:** flipped up, it swings 180° before touching the cover, so it stays clear while the cover goes on.

## Parameters

Profiles are drawn in a (u, z) plane at the end face (u outward from the base's end face, z up) and extruded along X.

| Parameter | Value | What |
|-----------|-------|------|
| `PIN_D`, `PIN_L` | 5.0, 30.0 | the dowels; the length sets the ears' width |
| `PIN_PRESS`, `PIN_FREE` | 5.1, 5.4 | press in the printed ears and knuckles, free in the clasp |
| `CLASP_W`, `GAP_X` | 16.0, 0.5 | clasp width, gap to the ears beside it |
| `U_C`, `Z_C`, `EAR_R` | 5.0, 9.0, 4.5 | catch pin axis and ear radius |
| `U_H`, `Z_H`, `KNUCKLE_R` | 6.5, 59.0, 5.5 | hinge axis and knuckle radius |
| `CLASP_T`, `CLASP_BOW`, `CLASP_CLR` | 2.2, 2.0, 0.6 | plate thickness, bow, clearance past the catch pin |
| `NUB_R`, `NUB_IN` | 1.0, 1.6 | the nub, and how far inside the pin's lowest point it rests |
| `CLASP_PRELOAD` | 0.4 | how far the clasp must stretch at rest, before the hinge's play |
| `FOOT_T`, `FOOT_CLR`, `TAB` | 2.4, 1.2, 4.0 | foot thickness, clearance under the pin, finger tab |
| `E_PLA` | 3000 MPa | printed PLA, for the force estimate only |

Derived: each ear is `(PIN_L - CLASP_W) / 2 - GAP_X` = 6.5 wide; the hinge's play is `(PIN_FREE - PIN_D) / 2` = 0.2.

## Geometry: where the nub is built

The nub's resting place is its contact with the catch pin, `NUB_IN` inside the pin's lowest point. It is then built
`CLASP_PRELOAD` closer to the hinge, along the hinge-to-nub line. So the clasp as printed is too short by the preload,
and has to stretch that much to sit shut.

```python
R_SUM = PIN_D / 2 + NUB_R
ru, rz = U_C - NUB_IN, Z_C - math.sqrt(R_SUM ** 2 - NUB_IN ** 2)     # resting contact
du, dz = U_H - ru, Z_H - rz
n = math.hypot(du, dz)
nu, nz = ru + CLASP_PRELOAD * du / n, rz + CLASP_PRELOAD * dz / n     # nub centre as built
```

## Travel: the stretch along the swing (exact)

Swing the clasp about the hinge in 0.02° steps. At each angle, if the nub's centre is closer to the catch pin's centre
than `R_SUM`, find how far it must move outward along the hinge-to-nub direction r to clear: solve
`|p + e·r - c| = R_SUM` for e.

That is `clasp_travel()` in `templates/clasp_math.py`.

The stretch shut is `rest`; the largest over the swing is `peak`. Subtract the hinge's play from both.

| Result | Value | Gate |
|--------|-------|------|
| Stretch at rest, after play | 0.20 mm | gives the hold |
| Peak stretch, after play | 0.519 mm | gives the click |
| Click climb, `peak - rest` | 0.319 mm | ≥ 0.25 mm |
| Stretch shut, before play | 0.40 mm | the preload |
| Stretch 3° further in | 0.0 | must be below the stretch shut: proves the toe stop matters |

## Stiffness: the pull bends the clasp

The catch pin pulls the nub along the line from the hinge axis to the nub. That line runs **inside** the bowed plate,
not along it, so the pull bends the plate and the foot: at a point of the clasp a distance d from that line, the
bending moment is `M = F·d`. The complementary energy is `U = ∫ M² / (2EI) ds`, and by Castigliano the stretch along
the line is

```text
δ = ∂U/∂F = F ∫ d² / (E I) ds        so        k = 1 / ∫ d² / (E I) ds
```

summed along the plate (`I = w·t³/12` with `CLASP_T`) and along the foot to the nub (with `FOOT_T`). Axial stretch
and shear are tiny beside the bending and left out. The strain at a section is `ε = M·c / (E I) = F·d·(t/2) / (E I)`,
largest where d is largest.

That is `clasp_spring()` in `templates/clasp_math.py`: 200 midpoints along the plate's arc (its radius and
centre from the bow's height and chord) and 200 along the foot at its mid-thickness. Run it with
`python3 -I`; with the parameters above it reproduces every number in the next table.

| Estimate | Value | Gate |
|----------|-------|------|
| Stiffness along the pull | ≈ 23.5 N/mm | |
| Hold, shut (`k × 0.20`) | ≈ 4.7 N per clasp | ≥ 3 N |
| Click (`k × 0.519`) | ≈ 12.2 N | 8 to 30 N: firm, thumb-closable |
| Plate strain at the click | ≈ 0.21 % | ≤ 1 % |
| Foot bottom at the peak | 2.38 mm | ≥ 1 mm off the table |

**The first model was wrong by about 5×.** It treated the bow as an arch stretched along its length (an axial bow)
and overstated the stiffness about five times. An eccentric pull bends the arm; estimate it as `EI / ∫d²`. Don't go
back to the axial model.

## Swing checks (exact)

Rotate copies about the hinge axis; cut the base and cover down to the region near the clasp first.

1. **Toe stop:** half a degree past shut, the clasp's body must interfere with the base's end face (> 0.001 mm³;
   it was 18.4 mm³).
2. **Swing clear:** from shut to 180° in 2° steps, the body clears the base, the ears and both pins, and the nub meets
   only the catch pin.
3. **Parks clear:** the first angle at which the clasp touches the cover is at least 120°. It is 180°.

## Tuning knobs

| Knob | Effect |
|------|--------|
| `CLASP_T` | force goes with its cube: 2.0 is about 25 % softer than 2.2, 2.4 about 30 % stiffer |
| `CLASP_PRELOAD` | how far it stretches shut: 0.3 for a lighter click, 0.5 for a firmer one |
| `PIN_PRESS` | a pin that won't press in: 5.2, or ream with a 5 mm drill |

The clasp coupon is one clasp's whole mechanism: 50 mm slices of the base and cover ends with their ears and
knuckles, two pins and a clasp. Its slices are free-edged; on the box the knuckles sit mid-panel on a 1.2 mm wall,
so expect to retune once after the first full cover.
