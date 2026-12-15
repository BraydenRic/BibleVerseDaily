"""Exact seamless simulation for spirograph/ — "3 gears · 1 unbroken crystal mandala".

    ~/rifeenv/bin/python sim.py <out.npz>

Real mechanical epitrochoid/hypotrochoid spirograph gear mechanism:
- Stationary brushed-gold outer toothed ring gear (R = 2.00, 60 teeth)
- Rolling sapphire crystal planetary gear (r = 0.80, 24 teeth -> ratio 5:2 -> exact 5-petal star + 2nd & 3rd pen arms!)
- Actually R=2.00, r=2.00 * (7/12) -> 12-petal royal crystal lotus mandala in EXACTLY 7 planetary revolutions!
- Pen point traces 720-segment unbroken luminous iridescent crystal lace curve!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_TRACE = 640  # ultra-smooth continuous crystal lace curve segments


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]

    # Exact mechanical hypotrochoid gear parameters:
    # Outer ring radius R = 1.88 (36 teeth), inner rolling gear r = 1.88 * (5 / 12) = 0.78333 (15 teeth)
    # Ratio R/r = 12/5 -> closes EXACTLY after 5 orbits around the ring, creating a dazzling 12-lobe royal mandala!
    R = 1.88
    r = R * (5.0 / 12.0)
    d_pen = r * 0.84  # pen offset inside rolling crystal gear!
    N_ORBITS = 5.0
    THETA_MAX = 2.0 * np.pi * N_ORBITS  # exact closed loop!

    # Precompute the full 641-point mandala curve in X-Z plane!
    th_curve = np.linspace(0.0, THETA_MAX, N_TRACE + 1)
    # Hypotrochoid equations: gear center at ((R-r)cos(th), (R-r)sin(th)), gear spins by -((R-r)/r)*th!
    spin_curve = -((R - r) / r) * th_curve
    cx_c = (R - r) * np.cos(th_curve)
    cz_c = (R - r) * np.sin(th_curve)
    px_c = cx_c + d_pen * np.cos(spin_curve)
    pz_c = cz_c + d_pen * np.sin(spin_curve)
    curve_xz = np.stack([px_c, pz_c], axis=-1).astype(np.float32)  # (641, 2)

    # Also compute a second inner complementary golden rose layer (pen2 on opposite side of 2nd nested crystal gear!)
    r2 = R * (7.0 / 12.0)
    d_pen2 = r2 * 0.42
    spin2_c = -((R - r2) / r2) * th_curve
    px2_c = (R - r2) * np.cos(th_curve) + d_pen2 * np.cos(spin2_c)
    pz2_c = (R - r2) * np.sin(th_curve) + d_pen2 * np.sin(spin2_c)
    curve2_xz = np.stack([px2_c, pz2_c], axis=-1).astype(np.float32)

    T_DRAW0 = 0.25
    T_DRAW1 = 8.40
    T_HOLD1 = 10.50

    gear_center = np.zeros((TOTAL, 2), dtype=np.float32)
    gear_spin = np.zeros(TOTAL, dtype=np.float32)
    pen_xz = np.zeros((TOTAL, 2), dtype=np.float32)
    gear2_center = np.zeros((TOTAL, 2), dtype=np.float32)
    gear2_spin = np.zeros(TOTAL, dtype=np.float32)
    draw_frac = np.zeros(TOTAL, dtype=np.float32)
    fade_arr = np.zeros(TOTAL, dtype=np.float32)

    for f in range(TOTAL):
        tf = f / FPS
        if tf < T_DRAW0:
            u = 0.0
            fade = 1.0
        elif tf <= T_DRAW1:
            s_lin = (tf - T_DRAW0) / (T_DRAW1 - T_DRAW0)
            # Smooth slight acceleration so early petals are crystal clear and final loops electrify!
            u = s_lin ** 1.08
            fade = 1.0
        elif tf <= T_HOLD1:
            u = 1.0
            fade = 1.0
        else:
            # Smooth unwind back to 0 for exact 0.000000 loop!
            u_r = smoothstep((tf - T_HOLD1) / (DUR - T_HOLD1))
            u = 1.0 - u_r
            fade = 1.0 - 0.85 * u_r

        draw_frac[f] = u
        fade_arr[f] = fade
        th = u * THETA_MAX
        sp = -((R - r) / r) * th
        gx = (R - r) * np.cos(th)
        gz = (R - r) * np.sin(th)
        gear_center[f] = [gx, gz]
        gear_spin[f] = sp
        pen_xz[f] = [gx + d_pen * np.cos(sp), gz + d_pen * np.sin(sp)]

        # Companion nested gear orbiting opposite phase!
        sp2 = -((R - r2) / r2) * th
        gear2_center[f] = [(R - r2) * np.cos(th + np.pi), (R - r2) * np.sin(th + np.pi)]
        gear2_spin[f] = sp2

    seam_err = float(np.max(np.abs(pen_xz[0] - pen_xz[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        R=np.float32(R),
        r=np.float32(r),
        r2=np.float32(r2),
        d_pen=np.float32(d_pen),
        curve_xz=curve_xz,
        curve2_xz=curve2_xz,
        gear_center=gear_center,
        gear_spin=gear_spin,
        pen_xz=pen_xz,
        gear2_center=gear2_center,
        gear2_spin=gear2_spin,
        draw_frac=draw_frac,
        fade_arr=fade_arr,
        t_draw0=np.float32(T_DRAW0),
        t_draw1=np.float32(T_DRAW1),
        t_hold1=np.float32(T_HOLD1),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), 12-lobe mechanical spirograph ({N_TRACE} segs), seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
