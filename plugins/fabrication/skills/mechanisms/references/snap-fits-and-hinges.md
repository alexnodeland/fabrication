# Snap fits, hinges, detents, living hinges

The formulas here are standard beam theory (the same as in the plastics makers' snap-fit design guides). The
strain limits are rules of thumb for printed parts, not measurements: the coupon decides.

## Cantilever snap: how far it can bend

A straight arm of constant section, length L (root to hook), thickness t in the bending direction, width b, material
stiffness E, allowed strain ε at the root:

```text
deflection at the hook   y = (2/3) · ε · L² / t
force to get it there    P = b · t² · E · ε / (6 · L)
push-in force            W = P · (μ + tan α) / (1 − μ · tan α)      α: the hook's lead-in angle, μ ≈ 0.3 to 0.5
```

The hook's undercut must not exceed y. Worked: a PLA arm L 10, t 1.5, b 6, E 3000 MPa, ε 1 %: y = 0.44 mm,
P ≈ 6.8 N. Double the length and y goes up four times: make snap arms long, not thick.

- **Lead-in** about 30° for assembly; **retention** near 90° holds for good, about 45° lets it come apart.
- **Taper the arm** toward the hook (to about half the root thickness) to spread the strain along it.
- **Fillet the root** (radius at least half the thickness): the strain peaks there.
- **Orientation:** the arm must bend within its layers. Lay it flat on the bed so it flexes parallel to the bed; an
  arm standing up bends across its layers and snaps between them.

## Strain limits for printed parts

| Material | E, printed | Repeated flexing | One-time snap |
|----------|-----------|------------------|---------------|
| PLA | ≈ 3000 MPa (pcie-box `E_PLA`) | ≤ 1 % (the pcie-box gate) | ≈ 2 % |
| PETG | ≈ 2000 MPa | ≈ 2 % | ≈ 3 to 4 % |

Rules of thumb, along the layers. Across the layers, much less: don't design a flexure that bends across them.

- **PLA creeps and softens.** A clasp held stretched slowly relaxes and loses its pull, faster when warm (PLA softens
  around 55 to 60 °C: a car in summer). Keep the held strain small (the pcie-box clasp: 0.21 % at the click, less
  shut).
- **PETG** tolerates more strain and heat, strings more, and wants slightly looser fits.

## Pin hinges with hardware (pcie-box)

- The pin is pressed into the fixed side (5.1 hole for a 5 mm dowel) and free in the moving side (5.4). Horizontal
  holes print small, which is why the press hole is over 5.0.
- The pin's length sets the knuckles: with a 30 mm pin and a 16 mm clasp, each outer knuckle is
  `(30 - 16) / 2 - 0.5` = 6.5 mm wide, 0.5 mm off the clasp.
- Knuckles that print hanging get a 45° gusset (`design-for-fdm`).
- Sweep the moving part through its whole swing in the build and check it hits nothing (`freecad-build` checks).

## Print-in-place hinges (xiangqi)

- **Cone pins:** short 45° cone pins in cone sockets, like the source model's case hinge. A cone prints without
  support in either orientation; a cylinder pin's crown would sag into its socket.
- **Clearances:** 0.45 mm in the cone, 0.5 mm between knuckles (`KN_GAP`, down from 0.8), and at least 0.40 mm between
  the halves anywhere in a fold sweep from 0° to 180°, which the build checks.
- **Stops are geometry:** the halves' edges stop it flat when opened (`flat_open_stop`).
- **Coupon:** the middle 80 mm of the hinge, both halves, printed in place. It must fold a full 180° by hand without
  force or clicking. Welded or stiff: raise `KN_GAP`.
- Unprinted when written: the coupon decides.

## Detents

A detent is a bump that has to climb over something. The height of the climb sets the click; the spring behind it
sets the force. The lunchbox clasp's nub climbing 0.32 mm past the catch pin is one. Others:

- a nub on a flexing arm into a dimple (size the arm as a snap above);
- a ball (a steel BB or a printed bump) on a ring of dimples, for indexed rotation.

Make the climb at least 0.25 mm (the pcie-box gate): less is lost in the print's own roughness. Check the climb
exactly in the build by sweeping the motion.

## Living hinges

A thin strip that folds. In FDM they are short-lived, so:

- **PLA:** avoid; it cracks after a few folds. **PETG:** fine for occasional folding. **TPU, PP:** best.
- Print flat, two or three layers thick (0.3 to 0.6 mm), with the lines running across the fold line so the fold
  bends the strands, not the bonds between them.
- Wide, with rounded transitions into the thick parts.

Rules of thumb, untested in these projects. Coupon first.

## Magnets as latches (xiangqi)

- Magnets lose force fast with distance: the board's piece magnets sat about 5 mm from the lid's steel when packed and
  gave only about 20 gf. Dedicated catch magnets (4 × 6 mm) near the edge do the latching.
- Magnets on both halves of a folding case repel when closed (about 1.5 kg there): use steel discs on one side.
- Polarity is a check, not a hope: press each magnet's leading end to a finished part first.
- Sealed in at a print pause, they need a pocket measured at the pause on a coupon.
