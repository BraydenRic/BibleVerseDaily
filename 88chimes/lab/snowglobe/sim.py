"""Deterministic 3D Crystal Snowglobe simulation for snowglobe/ (We Wish You a Merry Christmas, 16th-c. PD).

    ~/rifeenv/bin/python sim.py ~/88lab/snowglobe/sim.npz

720 frames (12.00 s @ 60 fps = exact 8-bar 3/4 carol @ 120 BPM, seamless festive loop!).
Inside a luxury blown-glass & brushed-gold snowglobe stands a glowing faceted 3D emerald-crystal Christmas
tree surrounded by 7 pitch-ordered jewel ornament bells (D5, E5, F#5, G5, A5, B5, C6), struck note-for-note
by a swirling golden star-comet amidst 220 gently falling snowflakes!
"""
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
BEAT_S = 0.50                    # 24 exact beats = 8 bars of 3/4 waltz @ 120 BPM!

# Exact 7 melody pitches of We Wish You a Merry Christmas in G Major!
PITCHES = [74, 76, 78, 79, 81, 83, 84]  # D5, E5, F#5, G5, A5, B5, C6
N_BELLS = len(PITCHES)

# Verbatim melody: (beat, midi) — 100% public domain 16th-century English carol!
MELODY = [
    (0.0,  74),                                        # We
    (1.0,  79), (2.0,  79), (2.5,  81), (3.0,  79), (3.5,  78),   # wish you a Mer-ry
    (4.0,  76), (5.0,  76), (6.0,  76),                # Christ-mas, we
    (7.0,  81), (8.0,  81), (8.5,  83), (9.0,  81), (9.5,  79),   # wish you a Mer-ry
    (10.0, 78), (11.0, 74), (12.0, 74),                # Christ-mas, we
    (13.0, 83), (14.0, 83), (14.5, 84), (15.0, 83), (15.5, 81),   # wish you a Mer-ry
    (16.0, 79), (17.0, 76), (18.0, 74), (18.5, 74),    # Christ-mas, and a
    (19.0, 76), (20.0, 81), (21.0, 78),                # Hap-py New
    (22.0, 79),                                        # Year!!
]


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1225)  # Christmas Day!

    # 7 jewel ornament bells arranged along a festive ascending front-facing arc around the crystal tree!
    # Stays cleanly inside the R=1.62 glass snowglobe (Z from -0.62 up to +0.72)!
    bell_pos = np.zeros((N_BELLS, 3), dtype=np.float32)
    for i in range(N_BELLS):
        u = i / (N_BELLS - 1)
        ang = math.radians(-155.0 + 130.0 * u)  # Front-facing horseshoe arc facing -Y camera!
        rad = 1.08 - 0.56 * u
        bz = -0.58 + 1.24 * u
        bell_pos[i] = (rad * math.cos(ang), rad * math.sin(ang), bz)

    hit_t = np.array([b * BEAT_S for b, _ in MELODY], dtype=np.float32)
    hit_midi = np.array([m for _, m in MELODY], dtype=np.int32)
    hit_bell = np.array([PITCHES.index(m) for _, m in MELODY], dtype=np.int32)

    orb = np.zeros((TOTAL_F, 3), dtype=np.float32)
    bell_glow = np.zeros((TOTAL_F, N_BELLS), dtype=np.float32)
    star_flash = np.zeros(TOTAL_F, dtype=np.float32)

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

        p0 = bell_pos[int(hit_bell[k])].copy()
        p1 = bell_pos[int(hit_bell[k2])].copy()
        p0[2] += 0.14
        p1[2] += 0.14
        pos = p0 * (1.0 - u) + p1 * u
        # Graceful parabolic leap keeping orb cleanly in front of tree & inside snowglobe
        hop = 0.22 + min(0.45, 0.55 * dt_seg)
        pos[2] += hop * 4.0 * u * (1.0 - u)
        pos[1] -= 0.18 * math.sin(math.pi * u)
        orb[f] = pos

        for j in range(n_ev):
            dt = (t - float(hit_t[j])) % DUR
            if dt < 1.1:
                bi = int(hit_bell[j])
                bell_glow[f, bi] = max(bell_glow[f, bi], math.exp(-dt / 0.28))

        # Tree-top Star blazes on the joyous "Happy New Year!" final chord (t = 11.0s) & every bar beat 1!
        dt_yr = (t - 11.0) % DUR
        bar_beat = (t - 0.5) % 1.5
        star_flash[f] = float(0.65 + 2.4 * math.exp(-dt_yr / 0.55) + 0.7 * math.exp(-bar_beat / 0.22))

    # 220 Gently Swirling Snowflakes inside the Glass Snowglobe (exact periodic 12.0s wrap!)
    N_SNOW = 220
    snow_pos = np.zeros((TOTAL_F, N_SNOW, 3), dtype=np.float32)
    snow_rad = np.zeros((TOTAL_F, N_SNOW), dtype=np.float32)
    R_IN = 1.46
    for k in range(N_SNOW):
        r0 = rng.uniform(0.28, R_IN * 0.94)
        th0 = rng.uniform(0.0, 2.0 * math.pi)
        z0 = rng.uniform(-0.85, 1.25)
        n_turns = rng.choice([1, 2]) * rng.choice([-1, 1])
        z_amp = rng.uniform(0.18, 0.42)
        z_ph = rng.uniform(0.0, 2.0 * math.pi)
        rb = rng.uniform(0.013, 0.028)
        for f in range(TOTAL_F):
            u = f / TOTAL_F
            th = th0 + 2.0 * math.pi * n_turns * u
            zz = z0 + z_amp * math.sin(2.0 * math.pi * u + z_ph)
            # Clamp gently inside sphere radius R_IN
            rr_max = math.sqrt(max(0.04, R_IN * R_IN - zz * zz))
            rr = min(r0, rr_max * 0.96)
            snow_pos[f, k] = (rr * math.cos(th), rr * math.sin(th), zz)
            snow_rad[f, k] = rb

    seam_err = float(np.max(np.linalg.norm(snow_pos[0] - snow_pos[-1], axis=-1)))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        beat_s=np.float32(BEAT_S),
        orb=orb,
        bell_pos=bell_pos,
        bell_glow=bell_glow,
        star_flash=star_flash,
        hit_t=hit_t,
        hit_midi=hit_midi,
        snow_pos=snow_pos,
        snow_rad=snow_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {n_ev} Christmas carol notes, snow_seam={seam_err:.4f}")


if __name__ == "__main__":
    main()
