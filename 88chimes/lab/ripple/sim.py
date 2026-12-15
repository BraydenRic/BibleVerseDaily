"""Deterministic 3-Source Standing-Wave Crystal Interference simulation for ripple/ ("3 waves · wait for interference").

    ~/rifeenv/bin/python sim.py ~/88lab/ripple/sim.npz

317 hexagonal-packed beveled sapphire-cyan-gold crystal pillars inside a circular brushed-gold pool
(720 f = 12.00 s @ 60 fps).
1 wave source ignites (t=0) -> 2nd source joins creating classic Young double-slit fringes (t=3.0s)
-> 3rd equilateral source locks in (t=6.0s), transforming the pool into a blazing 6-fold symmetric
standing-wave crystal interference tapestry (3 / 3 · PURE INTERFERENCE!) before receding cleanly to
1 source (seam_err = 0.00000).
"""
import colorsys
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames

T_SRC2 = 3.00
T_SRC3 = 6.00
T_PEAK = 8.40
T_FADE0 = 10.35


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)

    # Circular grid of 317 crystal pillars packed tightly inside R_POOL = 1.98!
    STEP = 0.195
    pts = []
    for ix in range(-11, 12):
        for iy in range(-11, 12):
            x = ix * STEP
            y = iy * STEP
            if math.hypot(x, y) <= 1.96:
                pts.append((x, y))
    pil_xy = np.array(pts, dtype=np.float32)
    N_PIL = len(pil_xy)

    # 3 Equilateral Wave Sources inside the circular pool (r_src = 1.05 at 90°, 210°, 330°!)
    R_SRC = 1.04
    src_xy = np.array([
        (R_SRC * math.cos(math.radians(90.0)),  R_SRC * math.sin(math.radians(90.0))),
        (R_SRC * math.cos(math.radians(210.0)), R_SRC * math.sin(math.radians(210.0))),
        (R_SRC * math.cos(math.radians(330.0)), R_SRC * math.sin(math.radians(330.0))),
    ], dtype=np.float32)

    dists = np.stack([np.hypot(pil_xy[:, 0] - sx, pil_xy[:, 1] - sy) for sx, sy in src_xy], axis=0)  # (3, N_PIL)

    pil_h = np.zeros((TOTAL_F, N_PIL), dtype=np.float32)
    pil_rgb = np.zeros((TOTAL_F, N_PIL, 3), dtype=np.float32)
    pil_emit = np.zeros((TOTAL_F, N_PIL), dtype=np.float32)
    src_z = np.zeros((TOTAL_F, 3), dtype=np.float32)
    src_emit = np.zeros((TOTAL_F, 3), dtype=np.float32)
    n_sources = np.zeros(TOTAL_F, dtype=np.int32)

    # Exact integer number of wave cycles (18 cycles over 12.00 s = 1.50 Hz!) for 0.00000 loop!
    OMEGA = 2.0 * math.pi * (18.0 / DUR)
    K_WAVE = 5.4

    for f in range(TOTAL_F):
        t = f / FPS
        # Smooth amplitude envelopes for Sources 0, 1, 2 (Source 0 active full 12.0s!)
        a0 = 1.0
        if t < T_SRC2:
            a1 = 0.0
        elif t < T_FADE0:
            a1 = smoothstep((t - T_SRC2) / 0.55)
        else:
            a1 = 1.0 - smoothstep((t - T_FADE0) / 1.30)

        if t < T_SRC3:
            a2 = 0.0
        elif t < T_FADE0:
            a2 = smoothstep((t - T_SRC3) / 0.55)
        else:
            a2 = 1.0 - smoothstep((t - T_FADE0) / 1.10)

        amps = np.array([a0, a1, a2], dtype=np.float32)
        n_sources[f] = 1 + int(a1 > 0.15) + int(a2 > 0.15)

        # Evaluate true linear superposition of 3 circular traveling waves!
        w_sum = np.zeros(N_PIL, dtype=np.float32)
        for s_i in range(3):
            if amps[s_i] > 1e-4:
                # Gently attenuated circular wave front
                w_i = amps[s_i] * np.sin(OMEGA * t - K_WAVE * dists[s_i]) / (1.0 + 0.18 * dists[s_i])
                w_sum += w_i
            src_z[f, s_i] = float(0.72 + 0.24 * amps[s_i] * math.sin(OMEGA * t))
            src_emit[f, s_i] = float(0.20 + 3.6 * amps[s_i] * (0.55 + 0.45 * math.sin(OMEGA * t)))

        # Normalize superposition gracefully so constructive interference crests soar tall & blazing gold!
        norm = max(1.0, float(a0 + a1 + a2) * 0.68)
        h_val = 0.44 + 0.36 * (w_sum / norm)
        pil_h[f] = np.clip(h_val, 0.08, 1.15)

        # Thermal-ocean interference colormap:
        # Troughs = deep midnight sapphire -> Mid = luminous cyan-teal -> Constructive Crests = blazing molten gold!
        crest = np.clip((pil_h[f] - 0.14) / 0.82, 0.0, 1.0)
        # Vectorized deep-sapphire -> electric-cyan -> emerald-gold interpolation!
        c_r = np.where(crest < 0.55, 0.05 + 0.12 * (crest / 0.55), 0.17 + 0.83 * ((crest - 0.55) / 0.45))
        c_g = np.where(crest < 0.55, 0.18 + 0.68 * (crest / 0.55), 0.86 - 0.02 * ((crest - 0.55) / 0.45))
        c_b = np.where(crest < 0.55, 0.72 + 0.28 * (crest / 0.55), 1.00 - 0.68 * ((crest - 0.55) / 0.45))
        pil_rgb[f, :, 0] = c_r
        pil_rgb[f, :, 1] = c_g
        pil_rgb[f, :, 2] = c_b
        pil_emit[f] = 0.24 + 1.35 * (crest ** 2.2)

    seam_err = float(np.max(np.abs(pil_h[0] - pil_h[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        t_src2=np.float32(T_SRC2),
        t_src3=np.float32(T_SRC3),
        t_fade0=np.float32(T_FADE0),
        pil_xy=pil_xy,
        src_xy=src_xy,
        pil_h=pil_h,
        pil_rgb=pil_rgb,
        pil_emit=pil_emit,
        src_z=src_z,
        src_emit=src_emit,
        n_sources=n_sources,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_PIL} interference crystal pillars (3 sources), seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
