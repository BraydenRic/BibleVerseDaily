"""8 jewel planets · wait for the grand alignment — Harmonic Solar Chime Orrery loop!

    ~/rifeenv/bin/python sim.py <out.npz>

8 luminous jewel planets orbit a glowing brushed-gold Sun on concentric hairline golden
rings with exact integer resonant frequencies (10, 9, 8, 7, 6, 5, 4, 3 orbits per 12.8s).
Every 12-o'clock meridian crossing rings its own celestial chime & flashes a golden sunbeam;
at t=12.30s all 8 planets snap into a blazing vertical Syzygy Grand Alignment (100%!) before
fanning smoothly back across the seamless 0.0000-error loop!
"""
import math
import sys

import numpy as np

FPS = 60
DUR = 12.80        # 768 frames @ 60 fps!
TOTAL = int(round(DUR * FPS))
SYNC_T = 12.25     # Grand 8-planet vertical alignment at 12.25s (never spoiled on frame 0!)
N_PLANETS = 8

# Integer orbits per full cycle -> guaranteed exact simultaneous alignment at t = SYNC_T!
CYCLES = np.array([10, 9, 8, 7, 6, 5, 4, 3], np.float64)
R_ORBITS = np.linspace(0.24, 0.98, N_PLANETS).astype(np.float32)
P_RADS = np.array([0.026, 0.032, 0.036, 0.030, 0.048, 0.044, 0.038, 0.036], np.float32)

# Luxury jewel planet palette (gold -> coral -> cyan -> ruby -> amber -> violet -> mint -> sapphire)
P_RGB = np.array([
    [1.00, 0.84, 0.36],  # Mercury - Gold
    [1.00, 0.56, 0.42],  # Venus - Peach Coral
    [0.24, 0.86, 1.00],  # Earth - Sapphire Cyan
    [1.00, 0.30, 0.48],  # Mars - Ruby Rose
    [1.00, 0.72, 0.32],  # Jupiter - Amber Topaz
    [0.78, 0.48, 1.00],  # Saturn - Amethyst
    [0.28, 0.96, 0.74],  # Uranus - Emerald Mint
    [0.34, 0.58, 1.00],  # Neptune - Deep Azure
], np.float32)


def build_orbit():
    # Angle phi=pi/2 is 12 o'clock (top vertical meridian!).
    # At t = SYNC_T, ALL 8 planets sit at exact phi = pi/2!
    t_arr = np.arange(TOTAL, dtype=np.float64) / FPS
    ang = np.zeros((TOTAL, N_PLANETS), np.float32)
    pos = np.zeros((TOTAL, N_PLANETS, 2), np.float32)
    pct = np.zeros(TOTAL, np.int32)

    for fr, t in enumerate(t_arr):
        # Clockwise orbital motion: at t == SYNC_T, (t - SYNC_T) == 0 -> exact pi/2!
        ph = math.pi * 0.5 - 2.0 * math.pi * CYCLES * ((t - SYNC_T) / DUR)
        ang[fr] = ph.astype(np.float32)
        pos[fr, :, 0] = (R_ORBITS * np.cos(ph)).astype(np.float32)
        pos[fr, :, 1] = (R_ORBITS * np.sin(ph)).astype(np.float32)
        # Clean countdown progress toward SYNC_T (wraps smoothly right after alignment!)
        if t <= SYNC_T + 0.05:
            u = t / SYNC_T
            pct[fr] = min(100, max(1, int(round(1 + 99 * u))))
        else:
            pct[fr] = 100

    # Exact meridian crossing times (when each planet crosses 12 o'clock phi == pi/2 mod 2pi!)
    crossings = []  # (t, planet_idx)
    for k in range(N_PLANETS):
        c_n = int(CYCLES[k])
        for m in range(c_n):
            tc = (SYNC_T - m * (DUR / c_n)) % DUR
            crossings.append((float(tc), k))
    crossings.sort(key=lambda x: x[0])

    return dict(
        fps=FPS, dur=np.float32(DUR), sync_t=np.float32(SYNC_T), n_planets=np.int32(N_PLANETS),
        cycles=CYCLES.astype(np.float32), r_orbits=R_ORBITS, p_rads=P_RADS, p_rgb=P_RGB,
        ang=ang, pos=pos, pct=pct, crossings=np.array(crossings, np.float32),
    )


if __name__ == "__main__":
    data = build_orbit()
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["pos"])
    err = float(np.max(np.linalg.norm(data["pos"][0] - data["pos"][-1], axis=1)))
    print(f"orbit sim: {fr} frames ({DUR:.2f}s), crossings={len(data['crossings'])}, "
          f"sync_t={SYNC_T:.2f}s, step_wrap={err:.4f}")
