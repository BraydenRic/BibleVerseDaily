"""Deterministic 1,000-Star 3D Spiral Galaxy Formation simulation for galaxy/ ("watch 1,000 stars form a galaxy").

    ~/rifeenv/bin/python sim.py ~/88lab/galaxy/sim.npz

Milestone #60 crown jewel (720 f = 12.00 s @ 60 fps):
- Opens at 0% STAR CLOUD: 1,000 scattered crystalline newborn diamond stars hovering in a 3D spherical nebula
- Gravity ignites a blazing golden galactic core, pulling & winding all 1,000 stars through differential
  Keplerian rotation into a monumental tilted 2-Arm Barred-Spiral Milky Way Galaxy (100% GALAXY BORN!!)
  with sapphire spiral arms, rose-magenta nebulae, and molten-gold core!
- Smoothly disperses back to the exact frame-0 3D star cloud for a 0.000000 seamless loop!
"""
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
N_STARS = 1000

T_BORN = 8.45
T_DISP0 = 10.35
T_DISP1 = 11.84


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(6000)  # Milestone #60!

    # 1. Exact frame-0 scattered 3D spherical newborn star cloud (radius in [0.35, 2.05])
    u_r0 = rng.uniform(0.0, 1.0, size=N_STARS)
    r_cloud = 0.32 + 1.72 * (u_r0 ** 0.42)
    th_cloud = rng.uniform(0.0, 2.0 * math.pi, size=N_STARS)
    phi_cloud = np.arccos(rng.uniform(-1.0, 1.0, size=N_STARS))
    p_cloud = np.stack([
        r_cloud * np.sin(phi_cloud) * np.cos(th_cloud),
        r_cloud * np.sin(phi_cloud) * np.sin(th_cloud),
        r_cloud * np.cos(phi_cloud) * 0.82,
    ], axis=-1).astype(np.float32)

    # 2. Target 2-Arm Logarithmic Spiral Galaxy disk coordinates (radius r_gal in [0.16, 2.15])
    # 22% dense golden galactic bulge + 78% sweeping twin logarithmic spiral arms!
    r_gal = np.zeros(N_STARS, dtype=np.float32)
    th_gal0 = np.zeros(N_STARS, dtype=np.float32)
    z_gal = np.zeros(N_STARS, dtype=np.float32)
    star_rgb = np.zeros((N_STARS, 3), dtype=np.float32)
    star_r_base = np.zeros(N_STARS, dtype=np.float32)

    for i in range(N_STARS):
        if i < 220:
            # Blazing golden galactic core & barred bulge
            rr = 0.14 + 0.56 * (rng.uniform(0.0, 1.0) ** 0.72)
            th = rng.uniform(0.0, 2.0 * math.pi)
            zz = rng.normal(0.0, 0.11 * (1.0 - 0.5 * rr))
            star_rgb[i] = (1.00, rng.uniform(0.76, 0.90), rng.uniform(0.32, 0.54))
            star_r_base[i] = rng.uniform(0.020, 0.036)
        else:
            # 2 sweeping logarithmic spiral arms (arm 0 and arm 1 offset by pi!)
            arm = i % 2
            u_a = rng.uniform(0.0, 1.0) ** 0.82
            rr = 0.42 + 1.72 * u_a
            # Tight iconic Milky Way spiral wind angle (2.45 radians per unit radius!)
            spiral_th = arm * math.pi + 2.35 * rr + rng.normal(0.0, 0.24 * (0.45 + 0.55 * u_a))
            th = spiral_th
            zz = rng.normal(0.0, 0.045 * (1.15 - 0.35 * u_a))
            # Gorgeous Hubble thermal palette: golden inner arm -> rose-nebula mid-arm -> sapphire-cyan outer arm!
            if u_a < 0.28:
                star_rgb[i] = (1.00, 0.74, 0.44)
            elif u_a < 0.58 and (i % 3 == 0):
                star_rgb[i] = (1.00, 0.38, 0.72)   # Rose-magenta star-forming H-II nebulae!
            else:
                star_rgb[i] = (0.38, 0.78, 1.00)   # Hot blue-sapphire young spiral stars!
            star_r_base[i] = rng.uniform(0.015, 0.032)
        r_gal[i] = rr
        th_gal0[i] = th
        z_gal[i] = zz

    # Tilt the entire 3D galactic plane cleanly toward the camera (38° inclination!) so spiral arms dazzle!
    TILT_X = math.radians(-42.0)
    TILT_Y = math.radians(14.0)
    cx_t, sx_t = math.cos(TILT_X), math.sin(TILT_X)
    cy_t, sy_t = math.cos(TILT_Y), math.sin(TILT_Y)

    pos = np.zeros((TOTAL_F, N_STARS, 3), dtype=np.float32)
    rad = np.zeros((TOTAL_F, N_STARS), dtype=np.float32)
    emit = np.zeros((TOTAL_F, N_STARS), dtype=np.float32)
    pct_disp = np.zeros(TOTAL_F, dtype=np.float32)
    core_glow = np.zeros(TOTAL_F, dtype=np.float32)

    for f in range(TOTAL_F):
        t = f / FPS
        if t < T_BORN:
            u = t / T_BORN
            form = smoothstep(u)
            pct = 100.0 * form
        elif t < T_DISP0:
            form = 1.0
            pct = 100.0
        elif t < T_DISP1:
            u_d = (t - T_DISP0) / (T_DISP1 - T_DISP0)
            form = 1.0 - smoothstep(u_d)
            pct = 100.0 * form
        else:
            form = 0.0
            pct = 0.0

        pct_disp[f] = float(pct)

        # Differential galactic swirl rotation (inner stars swirl faster during formation -> solid spiral spin!)
        gal_rot = 1.45 * t
        th_now = th_gal0 + gal_rot
        gx = r_gal * np.cos(th_now)
        gy = r_gal * np.sin(th_now)
        gz = z_gal

        # Apply galactic tilt (Rx then Ry)
        ty1 = gy * cx_t - gz * sx_t
        tz1 = gy * sx_t + gz * cx_t
        tx2 = gx * cy_t + tz1 * sy_t
        tz2 = -gx * sy_t + tz1 * cy_t
        p_gal = np.stack([tx2, ty1, tz2], axis=-1).astype(np.float32)

        # Smooth swirl blend from exact frame-0 cloud -> tilted 3D Milky Way spiral galaxy -> exact frame-0 cloud!
        swirl_ang = 2.6 * math.sin(math.pi * form) * (1.0 / (0.65 + r_gal))
        cs_s, sn_s = np.cos(swirl_ang), np.sin(swirl_ang)
        p_mix = p_cloud * (1.0 - form) + p_gal * form
        # Gentle helical inflow swirl only when 0 < form < 1 (vanishes identically at form=0 and form=1!)
        if 1e-4 < form < 1.0 - 1e-4:
            px_s = p_mix[:, 0] * cs_s - p_mix[:, 2] * sn_s
            pz_s = p_mix[:, 0] * sn_s + p_mix[:, 2] * cs_s
            p_mix[:, 0] = px_s
            p_mix[:, 2] = pz_s

        pos[f] = p_mix
        rad[f] = star_r_base * (0.85 + 0.30 * form)

        # Luminosity swells as stars lock into the glowing Milky Way arms & blazes at T_BORN!
        born_fl = 1.45 * math.exp(-max(0.0, t - T_BORN) / 0.50) if (T_BORN <= t < T_DISP0) else 0.0
        emit[f] = 0.72 + 1.35 * form + born_fl
        core_glow[f] = float(0.25 + 4.4 * (form ** 1.6) + 2.8 * born_fl)

    seam_err = float(np.max(np.linalg.norm(pos[0] - pos[-1], axis=-1)))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        t_born=np.float32(T_BORN),
        t_disp0=np.float32(T_DISP0),
        pos=pos,
        rad=rad,
        star_rgb=star_rgb,
        emit=emit,
        pct_disp=pct_disp,
        core_glow=core_glow,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_STARS} spiral galaxy stars, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
