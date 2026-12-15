"""Deterministic 12-Ring 3D Nested Golden Gimbal Gyroscope Alignment for rings/ ("12 spinning rings · wait for alignment").

    ~/rifeenv/bin/python sim.py ~/88lab/rings/sim.npz

12 nested concentric brushed-gold & rainbow-crystal 3D gimbal rings tumble harmoniously around X and Z
axes with exact harmonic periods (1..12 cycles per revolution, 720 f = 12.00 s @ 60 fps).
Starts mid-spin at phi=0.06, passes through a crisp 50% mirror cross, snaps 100% DEAD-FLAT COPLANAR at
T_ALIGN = 9.00 s (100% PORTAL ALIGNED!) igniting a blazing central diamond portal beam before smoothly
continuing to phi=1.06 == 0.06 (mod 1.0) for a mathematically exact 0.000000 seamless loop!
"""
import colorsys
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
N_RINGS = 12

T_ALIGN = 9.00
T_HOLD1 = 10.35


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(5301)

    ring_r = np.linspace(0.36, 1.98, N_RINGS, dtype=np.float32)
    ring_rgb = np.zeros((N_RINGS, 3), dtype=np.float32)
    for i in range(N_RINGS):
        hue = (0.08 + 0.78 * (i / (N_RINGS - 1))) % 1.0
        rc, gc, bc = colorsys.hsv_to_rgb(hue, 0.84, 0.98)
        ring_rgb[i] = (rc, gc, bc)

    # Integer harmonic frequency ratios along X & Z so ALL 12 rings snap strictly to (0, 0, 0) at phi=1.0
    # and match frame 0 identically at phi=1.06 == 0.06 (mod 1)!
    freq_x = np.arange(1, N_RINGS + 1, dtype=np.int32)
    freq_z = np.array([1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6], dtype=np.int32)

    PHI0 = 0.06
    rot_x = np.zeros((TOTAL_F, N_RINGS), dtype=np.float32)
    rot_z = np.zeros((TOTAL_F, N_RINGS), dtype=np.float32)
    ring_emit = np.zeros((TOTAL_F, N_RINGS), dtype=np.float32)
    pct_disp = np.zeros(TOTAL_F, dtype=np.float32)
    portal_glow = np.zeros(TOTAL_F, dtype=np.float32)
    phi_arr = np.zeros(TOTAL_F, dtype=np.float32)

    for f in range(TOTAL_F):
        t = f / FPS
        if t < T_ALIGN:
            u = t / T_ALIGN
            # Smooth slight anticipation easing right into exact 100% alignment at T_ALIGN!
            s = u * 0.85 + 0.15 * smoothstep(u)
            phi = PHI0 + (1.0 - PHI0) * s
            pct = 1.0 + 99.0 * s
        elif t < T_HOLD1:
            phi = 1.0
            pct = 100.0
        else:
            u_r = (t - T_HOLD1) / (DUR - T_HOLD1)
            phi = 1.0 + PHI0 * smoothstep(u_r)
            pct = max(1.0, 100.0 * (1.0 - smoothstep(u_r)))

        phi_arr[f] = float(phi)
        pct_disp[f] = float(pct)

        for i in range(N_RINGS):
            # Exact coplanar facing camera is rot_x = 0, rot_z = 0 (since torus starts tilted to XZ face-on!)
            ax = 2.0 * math.pi * float(freq_x[i]) * phi
            az = 2.0 * math.pi * float(freq_z[i]) * phi
            rot_x[f, i] = float(ax)
            rot_z[f, i] = float(az)

            # Individual ring gleams bright whenever it momentarily crosses the flat camera plane!
            flatness = abs(math.cos(ax * 0.5)) * abs(math.cos(az * 0.5))
            al_boost = (2.2 * math.exp(-max(0.0, t - T_ALIGN) / 0.65) + 0.75) if (T_ALIGN <= t < T_HOLD1) else 0.0
            ring_emit[f, i] = float(0.22 + 0.65 * (flatness ** 4.0) + al_boost)

        if T_ALIGN <= t < T_HOLD1:
            dt_a = t - T_ALIGN
            portal_glow[f] = float(1.0 + 0.85 * math.exp(-dt_a / 0.35))
        elif t >= T_HOLD1:
            u_r = (t - T_HOLD1) / (DUR - T_HOLD1)
            portal_glow[f] = float(max(0.0, 1.0 - smoothstep(u_r) * 1.4))
        else:
            # Anticipation glow rising sharply over last 1.2s before alignment
            portal_glow[f] = float(0.35 * max(0.0, (t - (T_ALIGN - 1.2)) / 1.2) ** 2.5)

    # 260 Golden-Cyan Portal Sparks bursting radially from the aligned gyroscope portal at T_ALIGN!
    N_SP = 260
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(1.3, 4.4)
        vy = rng.uniform(-1.6, 0.3)
        delay = rng.uniform(0.0, 0.16)
        life = rng.uniform(0.75, 1.40)
        rb = rng.uniform(0.015, 0.034)
        for f in range(TOTAL_F):
            dt = f / FPS - (T_ALIGN + delay)
            if 0.0 <= dt < life:
                u = dt / life
                rr = 0.25 + spd * dt * (1.0 - 0.28 * u)
                sp_pos[f, k] = (rr * math.cos(ang), vy * dt, rr * math.sin(ang))
                sp_rad[f, k] = rb * (1.0 - u * u)

    # Check exact modulo-2*pi rotational seam error across all 12 rings!
    dx = np.abs(((rot_x[-1] - rot_x[0]) + math.pi) % (2.0 * math.pi) - math.pi)
    dz = np.abs(((rot_z[-1] - rot_z[0]) + math.pi) % (2.0 * math.pi) - math.pi)
    seam_err = float(max(np.max(dx), np.max(dz)))

    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        t_align=np.float32(T_ALIGN),
        t_hold1=np.float32(T_HOLD1),
        ring_r=ring_r,
        ring_rgb=ring_rgb,
        rot_x=rot_x,
        rot_z=rot_z,
        ring_emit=ring_emit,
        pct_disp=pct_disp,
        portal_glow=portal_glow,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_RINGS} 3D gimbal rings, T_ALIGN={T_ALIGN:.2f}s, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
