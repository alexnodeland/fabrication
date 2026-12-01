"""The lunchbox clasp's travel (exact) and spring (estimated): pure math, no CAD. From the pcie-box build.

    python3 -I clasp_math.py

With the pcie-box numbers below it prints: click climb 0.319 mm, 23.5 N/mm, a 4.7 N hold, a 12.2 N click and
0.21 % strain. Change the parameters to try a design before building it; in a FreeCAD build, paste the functions
and call them from main() (freecadcmd never runs an `if __name__ == "__main__"` block).
Profiles live in a (u, z) plane at the base's end face: u outward from the face, z up.
"""
import math

PIN_D = 5.0
PIN_PRESS, PIN_FREE = 5.1, 5.4
CLASP_W = 16.0
U_C, Z_C = 5.0, 9.0  # catch pin axis: out from the base's end face, height
U_H, Z_H, KNUCKLE_R = 6.5, 59.0, 5.5  # hinge axis; knuckle radius
CLASP_T, CLASP_BOW, CLASP_CLR = 2.2, 2.0, 0.6
NUB_R, NUB_IN = 1.0, 1.6
CLASP_PRELOAD = 0.4
FOOT_T, FOOT_CLR = 2.4, 1.2
E_PLA = 3000.0  # MPa

U_P = U_C + PIN_D / 2 + CLASP_CLR + CLASP_T / 2  # the plate's centre line
PLAY = (PIN_FREE - PIN_D) / 2  # under load the clasp hangs this much lower on its hinge pin
R_SUM = PIN_D / 2 + NUB_R


def clasp_geometry():
    """Nub centre as built (its resting contact with the catch pin, raised CLASP_PRELOAD toward the hinge),
    the foot's top, and the plate's end heights."""
    ru, rz = U_C - NUB_IN, Z_C - math.sqrt(R_SUM ** 2 - NUB_IN ** 2)
    du, dz = U_H - ru, Z_H - rz
    n = math.hypot(du, dz)
    nu, nz = ru + CLASP_PRELOAD * du / n, rz + CLASP_PRELOAD * dz / n
    foot_top = Z_C - PIN_D / 2 - FOOT_CLR
    return nu, nz, foot_top, Z_H - KNUCKLE_R / 2, foot_top - FOOT_T / 2


def clasp_travel(step_deg=0.02, to_deg=30.0, from_deg=0.0):
    """Swing the clasp shut about its hinge and find, at each angle, how far it must stretch for its nub to
    clear the catch pin. Returns (stretch at rest, peak stretch), both before the hinge's play."""
    nu, nz, *_ = clasp_geometry()
    du, dz = nu - U_H, nz - Z_H
    out = []
    for i in range(int((to_deg - from_deg) / step_deg) + 1):
        th = math.radians(from_deg + i * step_deg)  # 0 = shut; positive swings the foot outward
        pu, pz = U_H + du * math.cos(th) - dz * math.sin(th), Z_H + du * math.sin(th) + dz * math.cos(th)
        n = math.hypot(pu - U_H, pz - Z_H)
        ru, rz = (pu - U_H) / n, (pz - Z_H) / n
        d_u, d_z = pu - U_C, pz - Z_C
        dd = d_u * d_u + d_z * d_z
        e = 0.0
        if dd < R_SUM ** 2:
            b = d_u * ru + d_z * rz
            e = -b + math.sqrt(b * b - (dd - R_SUM ** 2))
        out.append(e)
    return out[0], max(out)


def clasp_spring(n=200):
    """Estimated stiffness along the line of pull (hinge axis to nub). The plate and foot run outboard of that
    line, so the pull bends them: stretch = F * sum(d^2 ds / EI), d = distance from the line.
    Returns (stiffness N/mm, strain per newton at the worst section)."""
    nu, nz, foot_top, z_top, z_bot = clasp_geometry()
    lu, lz = nu - U_H, nz - Z_H
    ln = math.hypot(lu, lz)

    def dist(u, z):
        return abs((u - U_H) * lz - (z - Z_H) * lu) / ln

    H, zm, h0 = (z_top - z_bot) / 2, (z_top + z_bot) / 2, CLASP_BOW  # the plate: a circular arc bowed h0
    a = (H * H - h0 * h0) / (2 * h0)
    R, cu, phi = a + h0, U_P - a, math.atan2(H, a)  # arc radius, centre u, half-angle
    ei_plate = E_PLA * CLASP_W * CLASP_T ** 3 / 12
    ei_foot = E_PLA * CLASP_W * FOOT_T ** 3 / 12
    comp, worst = 0.0, 0.0
    ds = 2 * phi * R / n
    for i in range(n):  # along the plate's arc
        t = phi - 2 * phi * (i + 0.5) / n
        d = dist(cu + R * math.cos(t), zm + R * math.sin(t))
        comp += d * d * ds / ei_plate
        worst = max(worst, d * (CLASP_T / 2) / ei_plate)  # strain per newton: d * c / (E I)
    zf = foot_top - FOOT_T / 2  # along the foot, at its mid-thickness, from the nub to the plate
    step = (U_P - nu) / n
    for i in range(n):
        d = dist(nu + step * (i + 0.5), zf)
        comp += d * d * step / ei_foot
    return 1.0 / comp, worst


if __name__ == "__main__":
    rest, peak = clasp_travel()
    inward, _ = clasp_travel(from_deg=-3.0, to_deg=-3.0)
    k, strain_per_n = clasp_spring()
    hold, click = k * (rest - PLAY), k * (peak - PLAY)
    print(f"stretch shut {rest:.3f} (after play {rest - PLAY:.3f}), peak {peak:.3f} (after play {peak - PLAY:.3f})")
    print(f"click climb {peak - rest:.3f} mm; 3 degrees further in {inward:.3f}")
    print(f"k {k:.1f} N/mm; hold {hold:.1f} N; click {click:.1f} N; strain at the click {click * strain_per_n * 100:.2f} %")
