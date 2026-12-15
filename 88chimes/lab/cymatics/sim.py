"""Deterministic 1,600-grain 3D Golden Chladni Plate simulation for cymatics/ ("what sound looks like at 432 Hz").

    ~/rifeenv/bin/python sim.py ~/88lab/cymatics/sim.npz

1,600 shimmering golden-champagne crystal sand grains dance across a brushed-gold & obsidian square
Chladni resonance plate (720 f = 12.00 s @ 60 fps), jumping off antinodes and snapping cleanly onto
exact analytical Chladni nodal curves across 4 pure fifth-ratio frequencies:
    144 Hz (1,2) -> 216 Hz (2,3) -> 324 Hz (3,5) -> 432 Hz (4,7) PURE RESONANCE!
Smoothly morphs back to exact frame-0 144 Hz geometry for a 0.00000 seamless loop!
"""
import colorsys
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
N_GRAINS = 1600
PLATE_HALF = 1.62                # Inner plate spans [-1.62, +1.62] in X & Y!

# 4 Iconic Chladni Plate Modes (n, m, freq_hz, start_t, lock_t)
# Pure Pythagorean Fifth ladder: 144 -> 216 (3/2) -> 324 (3/2) -> 432 (4/3 of 324)!
MODES = [
    (1, 2, 144),   # 0: Classic geometric cross-diamond
    (2, 3, 216),   # 1: 4-petal sacred rose
    (3, 5, 324),   # 2: Intricate royal rosette
    (4, 7, 432),   # 3: Dazzling 432 Hz cathedral mandala!
]
# Timeline:
# 0.00 -> 1.15 s: hold Mode 0 (144 Hz — instant hook on frame 0!)
# 1.15 -> 2.45 s: vibrate & snap to Mode 1 (216 Hz), hold until 3.85 s
# 3.85 -> 5.15 s: vibrate & snap to Mode 2 (324 Hz), hold until 6.55 s
# 6.55 -> 7.95 s: vibrate & snap to Mode 3 (432 Hz!), hold blazing until 10.35 s
# 10.35 -> 11.82 s: vibrate & morph seamlessly back to Mode 0 (144 Hz) -> exact 0.00000 loop!
SEGMENTS = [
    (0.00,  1.15, 0, 0),   # Hold 144 Hz
    (1.15,  2.45, 0, 1),   # Morph 144 -> 216 Hz
    (2.45,  3.85, 1, 1),   # Hold 216 Hz
    (3.85,  5.15, 1, 2),   # Morph 216 -> 324 Hz
    (5.15,  6.55, 2, 2),   # Hold 324 Hz
    (6.55,  7.95, 2, 3),   # Morph 324 -> 432 Hz!!
    (7.95, 10.35, 3, 3),   # Hold blazing 432 Hz!!
    (10.35, 11.82, 3, 0),  # Morph back 432 -> 144 Hz
    (11.82, 12.01, 0, 0),  # Exact settled seam!
]


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def sample_chladni(n, m, count, rng):
    """Sample `count` crisp 2D points directly along analytical Chladni nodal curves W(u,v)=0."""
    G = 260
    lin = np.linspace(-0.96, 0.96, G)
    uu, vv = np.meshgrid(lin, lin)
    # Classical square Chladni standing-wave eigenfunction (free edges):
    w = np.cos(n * math.pi * (uu + 1.0) * 0.5) * np.cos(m * math.pi * (vv + 1.0) * 0.5) \
      - np.cos(m * math.pi * (uu + 1.0) * 0.5) * np.cos(n * math.pi * (vv + 1.0) * 0.5)
    # Tight nodal band
    thresh = 0.055 if max(n, m) <= 3 else 0.085
    mask = np.abs(w) < thresh
    ys, xs = np.where(mask)
    cand_x = lin[xs] * PLATE_HALF
    cand_y = lin[ys] * PLATE_HALF

    # Pick well-distributed subset with subtle natural sand width jitter
    idx = rng.choice(len(cand_x), size=count, replace=(len(cand_x) < count))
    pts = np.stack([cand_x[idx], cand_y[idx]], axis=-1).astype(np.float32)
    pts += rng.normal(0.0, 0.012, size=pts.shape).astype(np.float32)
    pts = np.clip(pts, -PLATE_HALF * 0.97, PLATE_HALF * 0.97)
    # Sort spatially by Hilbert-like angle + radius so morph transitions flow like liquid silk!
    ang = np.arctan2(pts[:, 1], pts[:, 0])
    rad = np.hypot(pts[:, 0], pts[:, 1])
    key = np.floor((ang + math.pi) / (2 * math.pi) * 24) * 10.0 + rad
    return pts[np.argsort(key)]


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(432)

    targets = [sample_chladni(n, m, N_GRAINS, rng) for n, m, _ in MODES]

    # Per-grain random acoustic bounce jitter parameters for tactile vibrating-plate physics!
    hop_h = rng.uniform(0.06, 0.24, size=N_GRAINS).astype(np.float32)
    hop_ph = rng.uniform(0.0, 2.0 * math.pi, size=N_GRAINS).astype(np.float32)
    j_ang = rng.uniform(0.0, 2.0 * math.pi, size=N_GRAINS).astype(np.float32)
    j_amp = rng.uniform(0.04, 0.14, size=N_GRAINS).astype(np.float32)

    # Golden champagne / warm amber / pearl crystal sand palette!
    grain_rgb = np.zeros((N_GRAINS, 3), dtype=np.float32)
    for i in range(N_GRAINS):
        u = rng.uniform(0.0, 1.0)
        # Subtle warm champagne-gold to rose-gold to diamond-ivory shimmer!
        hue = 0.095 + 0.035 * u
        sat = 0.55 + 0.32 * (1.0 - u)
        rc, gc, bc = colorsys.hsv_to_rgb(hue, sat, 1.00)
        grain_rgb[i] = (rc, gc, bc)

    pos = np.zeros((TOTAL_F, N_GRAINS, 3), dtype=np.float32)
    rad = np.full((TOTAL_F, N_GRAINS), 0.021, dtype=np.float32)
    emit = np.zeros((TOTAL_F, N_GRAINS), dtype=np.float32)
    freq_disp = np.zeros(TOTAL_F, dtype=np.float32)
    mode_disp = np.zeros(TOTAL_F, dtype=np.int32)
    plate_glow = np.zeros(TOTAL_F, dtype=np.float32)

    for f in range(TOTAL_F):
        t = f / FPS
        for t0, t1, m0, m1 in SEGMENTS:
            if t0 <= t < t1:
                if m0 == m1:
                    xy = targets[m0]
                    # Subtle micro-shimmer on settled resonance curves
                    vib = 0.004 * np.sin(2 * math.pi * 14.0 * t + hop_ph)
                    z = np.full(N_GRAINS, 0.022, dtype=np.float32) + np.abs(vib)
                    pos[f, :, 0] = xy[:, 0]
                    pos[f, :, 1] = xy[:, 1]
                    pos[f, :, 2] = z
                    is_432 = (m0 == 3)
                    pulse = (0.5 + 0.5 * math.sin(2 * math.pi * 3.0 * (t - 7.95))) if is_432 else 0.0
                    emit[f] = (1.35 + 1.15 * pulse) if is_432 else 0.92
                    freq_disp[f] = float(MODES[m0][2])
                    mode_disp[f] = m0
                    plate_glow[f] = (1.0 + 0.5 * pulse) if is_432 else 0.35
                else:
                    u = (t - t0) / (t1 - t0)
                    s = smoothstep(u)
                    # Acoustic excitation envelope peaks mid-transition -> sand bounces visibly off plate!
                    exc = math.sin(math.pi * u)
                    xy = targets[m0] * (1.0 - s) + targets[m1] * s
                    # Chaotic horizontal scatter & vertical bouncing micro-arcs during frequency sweep!
                    jit_x = j_amp * exc * np.cos(j_ang + 12.0 * u)
                    jit_y = j_amp * exc * np.sin(j_ang + 12.0 * u)
                    bounce = hop_h * exc * np.abs(np.sin(3.5 * math.pi * u + hop_ph))
                    pos[f, :, 0] = np.clip(xy[:, 0] + jit_x, -PLATE_HALF * 0.97, PLATE_HALF * 0.97)
                    pos[f, :, 1] = np.clip(xy[:, 1] + jit_y, -PLATE_HALF * 0.97, PLATE_HALF * 0.97)
                    pos[f, :, 2] = 0.022 + bounce
                    emit[f] = 0.85 + 1.65 * exc
                    freq_disp[f] = float(MODES[m0][2] * (1.0 - s) + MODES[m1][2] * s)
                    mode_disp[f] = m1 if u > 0.55 else m0
                    plate_glow[f] = 0.35 + 0.85 * exc
                break

    seam_err = float(np.max(np.linalg.norm(pos[0] - pos[-1], axis=-1)))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        pos=pos,
        rad=rad,
        grain_rgb=grain_rgb,
        emit=emit,
        freq_disp=freq_disp,
        mode_disp=mode_disp,
        plate_glow=plate_glow,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_GRAINS} Chladni grains (144->216->324->432Hz), seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
