"""256 crystal pillars · wait for the harmony — 3D Kinetic Crystal Wave Sculpture loop!

    ~/rifeenv/bin/python sim.py <out.npz>

A gleaming 16x16 grid of 256 beveled crystal pillars resting on a reflective dark obsidian
stage. Starts in choppy disorganized phase noise (0% harmony), locks progressively through
interfering standing ripples into a breathtaking synchronized 3D spiral ocean wave (100%
HARMONY!) before smoothly dissolving back into frame 0 (0.0000 exact seamless loop!).
"""
import colorsys
import math
import sys

import numpy as np

FPS = 60
DUR = 12.00     # 720 frames @ 60 fps!
TOTAL = int(round(DUR * FPS))
GRID = 16
N_PIL = GRID * GRID   # 256 crystal pillars!


def build_wave(seed=256):
    rng = np.random.default_rng(seed)
    xs = np.linspace(-1.02, 1.02, GRID, dtype=np.float32)
    ys = np.linspace(-1.02, 1.02, GRID, dtype=np.float32)
    gx, gy = np.meshgrid(xs, ys)
    px = gx.ravel()
    py = gy.ravel()
    rr = np.hypot(px, py)
    ang = np.arctan2(py, px)

    # Random initial phase & frequency offsets per pillar (all integer cycles over DUR -> EXACT 0.0000 loop!)
    rand_ph = rng.uniform(0.0, 2.0 * math.pi, N_PIL)
    rand_k = rng.choice([2, 3, 4, 5], size=N_PIL).astype(np.float64)

    # Lush aurora jewel palette ordered radially from warm gold core -> coral -> rose -> violet -> cyan rim!
    base_rgb = np.zeros((N_PIL, 3), np.float32)
    rmax = float(rr.max())
    for i in range(N_PIL):
        u = float(rr[i]) / max(1e-6, rmax)
        hue = (0.10 - 0.56 * u) % 1.0
        base_rgb[i] = colorsys.hsv_to_rgb(hue, 0.86, 0.98)

    # Per-frame pillar height & harmony meter (0% -> 100% HARMONY at t=9.2s -> smooth loop!)
    heights = np.zeros((TOTAL, N_PIL), np.float32)
    glows = np.zeros((TOTAL, N_PIL), np.float32)
    pct = np.zeros(TOTAL, np.int32)

    for fr in range(TOTAL):
        t = fr / FPS
        u_cyc = t / DUR
        # Harmony envelope H(t): climbs smoothly 0 -> 1 from t=0..8.8s, holds 1.0 during 8.8..10.6s, eases cleanly back to 0!
        if t < 8.8:
            h_env = (t / 8.8) ** 1.35
            h_env = 3 * h_env**2 - 2 * h_env**3
        elif t < 10.5:
            h_env = 1.0
        else:
            ur = (t - 10.5) / (DUR - 10.5)
            h_env = 1.0 - (3 * ur**2 - 2 * ur**3)

        pct[fr] = min(100, max(1, int(round(h_env * 100.0))))

        # Chaotic component (exact integer cycles over DUR -> exact loop!)
        w_chaos = 0.5 + 0.5 * np.sin(2.0 * math.pi * rand_k * u_cyc + rand_ph)

        # Harmonious 3D double-arm spiral ocean ripple wave (exact 4 cycles over DUR!)
        w_harm = 0.5 + 0.5 * np.sin(2.0 * math.pi * 4.0 * u_cyc - rr * 4.8 + ang * 2.0)

        # Blend chaos -> mesmerizing crystalline harmony!
        h_val = w_chaos * (1.0 - h_env) + w_harm * h_env
        # Sculpt sleek vertical amplitude (0.08m .. 0.62m)
        heights[fr] = (0.08 + 0.54 * (h_val ** 1.25)).astype(np.float32)
        # Luminous wave crests blaze softly at the tops of every wave!
        glows[fr] = (0.28 + 1.65 * (h_val ** 2.2) * (0.45 + 0.55 * h_env)).astype(np.float32)

    return dict(
        fps=FPS, dur=np.float32(DUR), grid=np.int32(GRID), n_pil=np.int32(N_PIL),
        px=px, py=py, rr=rr, base_rgb=base_rgb, heights=heights, glows=glows, pct=pct,
    )


if __name__ == "__main__":
    data = build_wave(seed=256)
    np.savez_compressed(sys.argv[1], **data)
    err = float(np.max(np.abs(data["heights"][0] - data["heights"][-1])))
    print(f"wave sim: {TOTAL} frames ({DUR:.2f}s), pillars={N_PIL}, loop_err={err:.4f}")
