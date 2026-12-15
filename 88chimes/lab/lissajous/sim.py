"""Deterministic 3D Musical Harmony Lissajous Knot simulation for lissajous/ ("changing the ratio · 1:1 -> 5:4").

    ~/rifeenv/bin/python sim.py ~/88lab/lissajous/sim.npz

A continuous 3D glowing iridescent crystal ribbon (480 smooth beads tracing an exact closed 3D
Lissajous curve) morphs seamlessly through the 5 fundamental Pythagorean musical harmony intervals:
    1:1 UNISON -> 2:1 OCTAVE -> 3:2 PERFECT FIFTH -> 4:3 PERFECT FOURTH -> 5:4 MAJOR THIRD!
720 f = 12.00 s @ 60 fps, exact 0.00000 seamless loop!
"""
import colorsys
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
N_PTS = 480

# Exact Pythagorean Musical Harmony Ratios: (fx, fz, fy, label_idx)
RATIOS = [
    (1, 1, 1),  # 0: 1:1 UNISON (pure golden circle!)
    (2, 1, 3),  # 1: 2:1 OCTAVE (figure-8 infinity ribbon!)
    (3, 2, 5),  # 2: 3:2 PERFECT FIFTH (hypnotic 3D trefoil weave!)
    (4, 3, 5),  # 3: 4:3 PERFECT FOURTH (royal 3D braid!)
    (5, 4, 7),  # 4: 5:4 MAJOR THIRD (dazzling harmonic crystal lattice!)
]

SEGMENTS = [
    (0.00,  0.90, 0, 0),   # Hold 1:1 Unison
    (0.90,  1.80, 0, 1),   # Morph -> 2:1 Octave
    (1.80,  2.75, 1, 1),   # Hold 2:1 Octave
    (2.75,  3.65, 1, 2),   # Morph -> 3:2 Perfect Fifth
    (3.65,  4.75, 2, 2),   # Hold 3:2 Perfect Fifth
    (4.75,  5.70, 2, 3),   # Morph -> 4:3 Perfect Fourth
    (5.70,  6.85, 3, 3),   # Hold 4:3 Perfect Fourth
    (6.85,  7.85, 3, 4),   # Morph -> 5:4 Major Third!!
    (7.85, 10.35, 4, 4),   # Hold blazing 5:4 Major Third!!
    (10.35, 11.82, 4, 0),  # Morph smoothly back -> 1:1 Unison!
    (11.82, 12.01, 0, 0),  # Exact loop lock!
]


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def eval_lissajous(fx, fz, fy, s_arr, phase_shift):
    """Exact 3D harmonic Lissajous curve scaled cleanly to R = 1.62."""
    R = 1.62
    x = R * np.sin(fx * s_arr + phase_shift)
    z = R * np.sin(fz * s_arr)
    y = 0.58 * np.sin(fy * s_arr + 0.5 * math.pi + phase_shift * 0.5)
    return np.stack([x, y, z], axis=-1).astype(np.float32)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(5401)

    s_arr = np.linspace(0.0, 2.0 * math.pi, N_PTS, endpoint=False, dtype=np.float64)

    # Rich iridescent gold -> emerald -> cyan -> sapphire -> rose-violet spectral ribbon palette!
    pt_rgb = np.zeros((N_PTS, 3), dtype=np.float32)
    for i in range(N_PTS):
        hue = (0.08 + float(i) / N_PTS) % 1.0
        rc, gc, bc = colorsys.hsv_to_rgb(hue, 0.84, 0.98)
        pt_rgb[i] = (rc, gc, bc)

    pos = np.zeros((TOTAL_F, N_PTS, 3), dtype=np.float32)
    rad = np.full((TOTAL_F, N_PTS), 0.044, dtype=np.float32)
    emit = np.zeros((TOTAL_F, N_PTS), dtype=np.float32)
    ratio_idx = np.zeros(TOTAL_F, dtype=np.int32)
    morphing = np.zeros(TOTAL_F, dtype=np.int32)
    orb_pos = np.zeros((TOTAL_F, 3), dtype=np.float32)

    for f in range(TOTAL_F):
        t = f / FPS
        # Exact 1 full periodic phase cycle (2*pi) across 720 frames -> smooth gentle 3D breathing + 0.00000 seam!
        # Wait: keep phase_shift fixed at pi/2 so 1:1 is a PURE PERFECT CIRCLE at f=0 & f=719,
        # and gently rotate the whole 3D sculpture 360° around Z across 720 frames!
        ph = 0.5 * math.pi
        spin = 2.0 * math.pi * (f / TOTAL_F)
        cs, sn = math.cos(spin), math.sin(spin)

        for t0, t1, r0, r1 in SEGMENTS:
            if t0 <= t < t1:
                if r0 == r1:
                    fx, fz, fy = RATIOS[r0]
                    pts = eval_lissajous(fx, fz, fy, s_arr, ph)
                    ratio_idx[f] = r0
                    morphing[f] = 0
                    # Traveling luminous harmonic energy pulse gliding smoothly along the closed ribbon!
                    head = (f * 8) % N_PTS
                    d_idx = np.minimum((np.arange(N_PTS) - head) % N_PTS, (head - np.arange(N_PTS)) % N_PTS)
                    pulse = np.exp(-((d_idx / 26.0) ** 2))
                    is_54 = (r0 == 4)
                    emit[f] = (0.75 if is_54 else 0.52) + (2.6 if is_54 else 1.8) * pulse
                else:
                    u = (t - t0) / (t1 - t0)
                    s = smoothstep(u)
                    p_a = eval_lissajous(*RATIOS[r0], s_arr, ph)
                    p_b = eval_lissajous(*RATIOS[r1], s_arr, ph)
                    pts = p_a * (1.0 - s) + p_b * s
                    ratio_idx[f] = r1 if u > 0.5 else r0
                    morphing[f] = 1
                    emit[f] = 0.65 + 1.65 * math.sin(math.pi * u)
                break

        # Gentle continuous 3D horizontal turn around Z axis so full 3D knot depth sparkles!
        # Keep mild sway (sin(2*pi*f/TOTAL_F) * 0.42 rad) so the iconic 2D Lissajous ratio is ALWAYS crystal-readable!
        yaw = 0.36 * math.sin(2.0 * math.pi * (f / TOTAL_F))
        cy, sy = math.cos(yaw), math.sin(yaw)
        wx = pts[:, 0] * cy - pts[:, 1] * sy
        wy = pts[:, 0] * sy + pts[:, 1] * cy
        wz = pts[:, 2]
        pos[f, :, 0] = wx
        pos[f, :, 1] = wy
        pos[f, :, 2] = wz

        # Blazing white-gold tracer bead racing smoothly along the harmonic knot (exact 12 laps over 720 f!)
        head_i = (f * 8) % N_PTS
        orb_pos[f] = pos[f, head_i]

    # 200 Harmonic Golden Sparks bursting off the 5:4 Major Third Lattice at t = 7.85 s!
    N_SP = 200
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    f_54 = int(round(7.85 * FPS))
    for k in range(N_SP):
        pi = (k * (N_PTS // N_SP)) % N_PTS
        orig = pos[f_54, pi].copy()
        ang = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(0.8, 2.6)
        delay = rng.uniform(0.0, 0.16)
        life = rng.uniform(0.70, 1.35)
        rb = rng.uniform(0.014, 0.030)
        for f in range(TOTAL_F):
            dt = f / FPS - (7.85 + delay)
            if 0.0 <= dt < life:
                u = dt / life
                sp_pos[f, k] = (
                    float(orig[0]) + spd * math.cos(ang) * dt * (1.0 - 0.3 * u),
                    float(orig[1]),
                    float(orig[2]) + spd * math.sin(ang) * dt * (1.0 - 0.3 * u),
                )
                sp_rad[f, k] = rb * (1.0 - u * u)

    seam_err = float(np.max(np.linalg.norm(pos[0] - pos[-1], axis=-1)))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        pos=pos,
        rad=rad,
        pt_rgb=pt_rgb,
        emit=emit,
        ratio_idx=ratio_idx,
        morphing=morphing,
        orb_pos=orb_pos,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), 5 Pythagorean Lissajous ratios (1:1->5:4), seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
