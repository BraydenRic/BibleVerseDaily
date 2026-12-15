"""Deterministic 3D Golden Crystal Lyre simulation for chopin/ (Chopin's Nocturne Op. 9 No. 2, 1832 PD).

    ~/rifeenv/bin/python sim.py ~/88lab/chopin/sim.npz

756 frames (12.60 s @ 60 fps = 3 exact 12/8 bars = 36 eighth-beats @ 0.35s/eighth, seamless romantic loop!).
9 vertical translucent amethyst-champagne crystal harp reeds arched inside a classical brushed-gold Lyre
Frame (Bb4 -> C6) played by a luminous pearl orb gliding in dreamy Chopin rubato arcs amidst warm stardust!
"""
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.60
TOTAL_F = int(round(DUR * FPS))  # 756 frames
N_EIGHTHS = 36                   # 3 exact 12/8 bars!
EIG_S = DUR / N_EIGHTHS          # 0.35000 s per eighth-note beat!

# Exact 9 melody pitches of Chopin Nocturne Op. 9 No. 2 mm. 1-3 in Eb Major!
PITCHES = [70, 74, 75, 77, 79, 81, 82, 84]  # Bb4, D5, Eb5, F5, G5, A5, Bb5, C6 (8 pure reeds!)
N_REEDS = len(PITCHES)

# Verbatim romantic opening melody in Eb Major (12/8, 1832 Public Domain): (eighth_idx, midi)
MELODY = [
    (0,  70),                               # Pickup: Bb4
    (1,  79),                               # Bar 1 beat 1: G5 (soaring romantic leap!)
    (4,  77), (5,  79), (6,  77),           # Bar 1 beat 2: F5 - G5 - F5 tender turn
    (7,  75),                               # Bar 1 beat 3: Eb5
    (10, 70), (12, 79),                     # Bar 1 beat 4: Bb4 -> G5 lead-in
    (13, 84),                               # Bar 2 beat 1: C6!! (soaring peak!)
    (16, 82), (17, 81), (18, 82),           # Bar 2 beat 2: Bb5 - A5 - Bb5
    (19, 79),                               # Bar 2 beat 3: G5
    (22, 77), (23, 75), (24, 74),           # Bar 2 beat 4: F5 - Eb5 - D5
    (25, 75),                               # Bar 3 beat 1: Eb5 (warm home resolution!)
    (28, 74), (29, 75), (30, 77),           # Bar 3 beat 2: D5 - Eb5 - F5
    (31, 79),                               # Bar 3 beat 3: G5
    (34, 77),                               # Bar 3 beat 4: F5 -> resolves softly back to 0: Bb4!
]


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1832)  # Year Chopin published Op. 9!

    # 8 crystal reeds spaced inside the classical brushed-gold Lyre Frame (X in [-1.18, +1.18])
    reed_x = np.linspace(-1.18, 1.18, N_REEDS, dtype=np.float32)
    # Symmetrical graceful lyre harp reed heights (tallest at center/sides curved nicely)
    u_r = np.linspace(-1.0, 1.0, N_REEDS)
    reed_h = (2.10 - 0.38 * (u_r ** 2)).astype(np.float32)
    reed_hit_z = (-0.55 + 0.95 * np.linspace(0.0, 1.0, N_REEDS)).astype(np.float32)

    hit_t = np.array([e * EIG_S for e, _ in MELODY], dtype=np.float32)
    hit_midi = np.array([m for _, m in MELODY], dtype=np.int32)
    hit_reed = np.array([PITCHES.index(m) for _, m in MELODY], dtype=np.int32)

    orb = np.zeros((TOTAL_F, 3), dtype=np.float32)
    reed_glow = np.zeros((TOTAL_F, N_REEDS), dtype=np.float32)
    reed_vib = np.zeros((TOTAL_F, N_REEDS), dtype=np.float32)

    n_ev = len(MELODY)
    for f in range(TOTAL_F):
        t = f / FPS
        k = int(np.searchsorted(hit_t, t, side="right")) - 1
        if k < 0:
            k = n_ev - 1
        k2 = (k + 1) % n_ev
        t0 = float(hit_t[k])
        t1 = float(hit_t[k2]) if k2 > 0 else DUR
        dt_seg = max(1e-4, t1 - t0)
        u = max(0.0, min(1.0, (t - t0) / dt_seg))
        s = smoothstep(u)

        r0, r1 = int(hit_reed[k]), int(hit_reed[k2])
        p0 = np.array([reed_x[r0], -0.18, reed_hit_z[r0]], dtype=np.float32)
        p1 = np.array([reed_x[r1], -0.18, reed_hit_z[r1]], dtype=np.float32)
        pos = p0 * (1.0 - s) + p1 * s
        # Graceful sweeping arc in front of the crystal lyre reeds
        pos[2] += (0.22 + min(0.45, 0.35 * dt_seg)) * math.sin(math.pi * u)
        pos[1] -= 0.16 * math.sin(math.pi * u)
        orb[f] = pos

        for j in range(n_ev):
            dt = (t - float(hit_t[j])) % DUR
            if dt < 1.8:
                ri = int(hit_reed[j])
                reed_glow[f, ri] = max(reed_glow[f, ri], math.exp(-dt / 0.55))
                reed_vib[f, ri] += 0.045 * math.exp(-dt / 0.50) * math.sin(2.0 * math.pi * 11.0 * dt)

    # 160 Romantic Starlight Sparks floating upward from struck lyre reeds!
    N_SP = 160
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        ev_i = k % n_ev
        ri = int(hit_reed[ev_i])
        t0 = float(hit_t[ev_i]) + rng.uniform(0.0, 0.10)
        ox, oy, oz = float(reed_x[ri]), -0.10, float(reed_hit_z[ri])
        vx = rng.uniform(-0.35, 0.35)
        vy = rng.uniform(-0.20, 0.20)
        vz = rng.uniform(0.35, 0.95)
        life = rng.uniform(0.95, 1.80)
        rb = rng.uniform(0.012, 0.026)
        for f in range(TOTAL_F):
            dt = (f / FPS - t0) % DUR
            if 0.0 <= dt < life:
                u = dt / life
                sp_pos[f, k] = (ox + vx * dt, oy + vy * dt, oz + vz * dt)
                sp_rad[f, k] = rb * math.sin(math.pi * u)

    seam_err = float(np.linalg.norm(orb[0] - orb[-1]))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        eig_s=np.float32(EIG_S),
        orb=orb,
        reed_x=reed_x,
        reed_h=reed_h,
        reed_hit_z=reed_hit_z,
        reed_glow=reed_glow,
        reed_vib=reed_vib,
        hit_t=hit_t,
        hit_midi=hit_midi,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {n_ev} Chopin Nocturne notes, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
