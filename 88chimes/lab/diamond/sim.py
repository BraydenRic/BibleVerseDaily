"""Deterministic pressure-metamorphosis sim for diamond/ — Milestone #75: "watch coal turn into a diamond".

    ~/rifeenv/bin/python sim.py <out.npz>

240 jagged matte-black carbon/graphite shards float loosely at 1 atm inside a brushed-gold
hydraulic compression halo ring ("1 ATM -> 100 -> 1,000 -> 10,000 -> 50,000 ATM!").
As pressure escalates exponentially, glowing hydraulic gold piston rings clamp inward, heating
the carbon cluster white-amber-hot until at 50,000 ATM it crystallizes into a blazing faceted
3D BRILLIANT-CUT CRYSTAL DIAMOND + sparkling spectral refraction aura (exact 0.000000 loop!).
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

T_PRESS0 = 0.45
T_FORM = 7.45
T_HOLD1 = 10.35


def build_brilliant_diamond_lattice():
    """240 exact crystal facet lattice points outlining a classic iconic 3D Round Brilliant-Cut Diamond!
    Crown table top (Z=+0.78), upper star girdle ring (Z=+0.32, R=1.24), dramatic tapered pavilion
    converging to razor-sharp culet bottom point (Z=-1.28)!
    """
    pts = []
    cols = []
    rads = []

    DIAMOND_W = np.array([0.96, 0.99, 1.00], dtype=np.float32)
    ICE_CYAN  = np.array([0.48, 0.92, 1.00], dtype=np.float32)
    PRISM_VIO = np.array([0.78, 0.56, 1.00], dtype=np.float32)
    PRISM_GLD = np.array([1.00, 0.90, 0.52], dtype=np.float32)
    PRISM_ROS = np.array([1.00, 0.56, 0.84], dtype=np.float32)
    FIRE = [DIAMOND_W, ICE_CYAN, DIAMOND_W, PRISM_GLD, DIAMOND_W, PRISM_VIO, DIAMOND_W, PRISM_ROS]

    # 1. Crown Table octagon top ring (Z=+0.76, R=0.68) — 24 facets + 8 interior table facets = 32
    for k in range(24):
        a = 2.0 * math.pi * k / 24.0
        pts.append((0.68 * math.cos(a), 0.68 * math.sin(a), 0.76))
        cols.append(FIRE[k % len(FIRE)])
        rads.append(0.068)
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0
        pts.append((0.34 * math.cos(a), 0.34 * math.sin(a), 0.78))
        cols.append(DIAMOND_W)
        rads.append(0.074)

    # 2. Crown Star Bezel sloped mid-ring (Z=+0.54, R=0.98) — 32 facets
    for k in range(32):
        a = 2.0 * math.pi * k / 32.0
        pts.append((0.98 * math.cos(a), 0.98 * math.sin(a), 0.54))
        cols.append(FIRE[(k + 1) % len(FIRE)])
        rads.append(0.072)

    # 3. Main Brilliant Girdle Ring (widest iconic waist! Z=+0.30, R=1.26) — 48 facets!
    for k in range(48):
        a = 2.0 * math.pi * k / 48.0
        pts.append((1.26 * math.cos(a), 1.26 * math.sin(a), 0.30))
        cols.append(FIRE[k % len(FIRE)])
        rads.append(0.078)

    # 4. 5 Descending Tapered Pavilion Rings converging sharply to the Culet tip (Z=-1.26)!
    # 40 + 32 + 24 + 16 + 8 = 120 facets + 1 culet apex = 121 -> wait let's keep exact 128 -> total 240!
    PAV_TIERS = [
        (36, 1.02,  0.02, 0.074),
        (32, 0.78, -0.28, 0.072),
        (24, 0.54, -0.58, 0.068),
        (16, 0.32, -0.86, 0.064),
        (12, 0.14, -1.08, 0.058),
        ( 8, 0.00, -1.24, 0.068),  # Culet tip + 7 inner brilliant core fire reflections!
    ]
    for cnt, rr, zz, sz in PAV_TIERS:
        if rr > 0:
            for k in range(cnt):
                a = 2.0 * math.pi * k / cnt
                pts.append((rr * math.cos(a), rr * math.sin(a), zz))
                cols.append(FIRE[(k + int(abs(zz) * 10)) % len(FIRE)])
                rads.append(sz)
        else:
            # 1 razor culet tip + 7 inner crystal prism fire cores!
            pts.append((0.0, 0.0, -1.24))
            cols.append(DIAMOND_W); rads.append(0.082)
            for k in range(7):
                a = 2.0 * math.pi * k / 7.0
                pts.append((0.36 * math.cos(a), 0.36 * math.sin(a), 0.14))
                cols.append(FIRE[k % len(FIRE)]); rads.append(0.095)

    return (
        np.array(pts, dtype=np.float32),
        np.array(cols, dtype=np.float32),
        np.array(rads, dtype=np.float32),
    )


def main():
    rng = np.random.default_rng(8875)
    out_path = sys.argv[1]

    dia_pos, dia_rgb, dia_rad = build_brilliant_diamond_lattice()
    N = len(dia_pos)  # 240 exact crystal points!

    # Starting state: loose dark rough carbon/coal cloud spread wide inside pressure chamber!
    coal_pos = np.zeros((N, 3), dtype=np.float32)
    coal_rgb = np.zeros((N, 3), dtype=np.float32)
    for i in range(N):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.35, 1.88)
        z = rng.uniform(-1.32, 1.10)
        coal_pos[i] = (r * math.cos(a), r * math.sin(a) * 0.72, z)
        v = float(rng.uniform(0.07, 0.15))
        coal_rgb[i] = (v, v * 1.02, v * 1.10)

    MAGMA = np.array([1.00, 0.42, 0.10], dtype=np.float32)
    WHITE_HOT = np.array([1.00, 0.90, 0.62], dtype=np.float32)

    pos = np.zeros((TOTAL, N, 3), dtype=np.float32)
    rgb = np.zeros((TOTAL, N, 3), dtype=np.float32)
    rad = np.zeros((TOTAL, N), dtype=np.float32)
    emit = np.zeros((TOTAL, N), dtype=np.float32)
    atm_arr = np.zeros(TOTAL, dtype=np.float32)
    ring_scale = np.ones(TOTAL, dtype=np.float32)
    core_scale = np.zeros(TOTAL, dtype=np.float32)
    dia_yaw = np.zeros(TOTAL, dtype=np.float32)

    # Slight regal 14° forward tilt so top crown table + faceted pavilion BOTH dazzle camera!
    tx = math.radians(14.0)
    ctx, stx = math.cos(tx), math.sin(tx)

    for f in range(TOTAL):
        t = f / FPS
        frac = f / TOTAL
        yaw = 2.0 * math.pi * frac
        dia_yaw[f] = yaw
        cy, sy = math.cos(yaw), math.sin(yaw)

        # Compression progress u_p in [0, 1] from T_PRESS0 -> T_FORM, held -> T_HOLD1, released -> DUR!
        if t < T_PRESS0:
            u_p = 0.0
            cryst = 0.0
        elif t < T_FORM:
            u_p = (t - T_PRESS0) / (T_FORM - T_PRESS0)
            cryst = 0.0
        elif t < T_HOLD1:
            u_p = 1.0
            cryst = min(1.0, (t - T_FORM) / 0.28)
        else:
            u_r = (t - T_HOLD1) / (DUR - T_HOLD1)
            s_r = u_r * u_r * (3.0 - 2.0 * u_r)
            u_p = max(0.0, 1.0 - s_r)
            cryst = max(0.0, 1.0 - min(1.0, u_r / 0.45))

        # Exponential geological pressure readout: 1 atm -> 50,000 atm!
        atm_arr[f] = 1.0 * (50000.0 ** (u_p ** 1.15)) if u_p > 0 else 1.0
        # Outer brushed-gold hydraulic compression ring squeezes inward from 1.0 -> 0.72, then springs open on diamond birth!
        if t < T_FORM:
            ring_scale[f] = 1.0 - 0.28 * (u_p ** 1.4)
        elif t < T_HOLD1:
            u_op = min(1.0, (t - T_FORM) / 0.45)
            ring_scale[f] = 0.72 + 0.28 * (u_op * u_op * (3.0 - 2.0 * u_op))
        else:
            ring_scale[f] = 1.0

        # Inner glowing solid faceted diamond core blooms right at T_FORM!
        core_scale[f] = cryst

        # High-frequency geological pressure tremor peaking right before crystallization!
        tremor = 0.055 * (u_p ** 2.2) * (1.0 - cryst) if t < T_HOLD1 else 0.0

        for i in range(N):
            # Target rotated 3D Brilliant Diamond lattice vertex
            dx0, dy0, dz0 = float(dia_pos[i, 0]), float(dia_pos[i, 1]), float(dia_pos[i, 2])
            rx = dx0 * cy - dy0 * sy
            ry = dx0 * sy + dy0 * cy
            rz = dz0
            p_dia = np.array([rx, ry * ctx - rz * stx, ry * stx + rz * ctx], dtype=np.float32)

            # Blend loose carbon cloud -> compressed white-hot core -> crisp crystal diamond lattice!
            s_pos = u_p * u_p * (3.0 - 2.0 * u_p)
            p_now = coal_pos[i] * (1.0 - s_pos) + p_dia * s_pos
            if tremor > 0.001:
                p_now[0] += tremor * math.sin(t * 72.0 + i * 1.9)
                p_now[2] += tremor * math.cos(t * 68.0 + i * 2.7)
            pos[f, i] = p_now

            # Color metamorphosis: Matte Coal -> Glowing Molten Magma -> White-Hot -> Blazing Diamond Fire!!
            if cryst > 0.01:
                c_hot = WHITE_HOT
                c_now = c_hot * (1.0 - cryst) + dia_rgb[i] * cryst
                flash = 6.5 * math.exp(-max(0.0, t - T_FORM) * 2.5) if t >= T_FORM else 0.0
                twinkle = 0.80 + 0.20 * math.sin(t * 16.0 + i * 1.3)
                em = (2.8 * twinkle + flash) * cryst + 3.2 * (1.0 - cryst)
            else:
                if u_p < 0.65:
                    uh = u_p / 0.65
                    c_now = coal_rgb[i] * (1.0 - uh) + MAGMA * uh
                    em = 0.08 + 2.2 * (uh ** 1.8)
                else:
                    uh = (u_p - 0.65) / 0.35
                    c_now = MAGMA * (1.0 - uh) + WHITE_HOT * uh
                    em = 2.28 + 3.8 * uh

            rgb[f, i] = c_now
            rad[f, i] = float(dia_rad[i]) * (0.85 + 0.15 * s_pos)
            emit[f, i] = em

    seam_err = float(np.max(np.abs(pos[0] - pos[-1]))) + float(np.max(np.abs(rad[0] - rad[-1])))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        pos=pos,
        rgb=rgb,
        rad=rad,
        emit=emit,
        atm_arr=atm_arr,
        ring_scale=ring_scale,
        core_scale=core_scale,
        dia_yaw=dia_yaw,
        t_press0=T_PRESS0,
        t_form=T_FORM,
        t_hold1=T_HOLD1,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {N} diamond crystal facets, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
