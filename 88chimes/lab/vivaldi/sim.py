"""Deterministic 3D Spring Blossom Crystal Chime simulation for vivaldi/ (Vivaldi's Spring, Four Seasons, 1725 PD).

    ~/rifeenv/bin/python sim.py ~/88lab/vivaldi/sim.npz

720 frames (12.00 s @ 60 fps = exact 6-bar 4/4 Allegro @ 120 BPM, seamless baroque cadence loop!).
5 glowing sculpted sakura-rose & spring-emerald crystal blossom bells (E5, F#5, G#5, A5, B5) sit along a
curved brushed-gold botanical arch over a serene obsidian mirror pond, played note-for-note by a luminous
sunbeam-gold pearl orb shedding drifting sakura petals!
"""
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
BEAT_S = 0.50                    # 24 exact beats = 6 bars of 4/4 Allegro @ 120 BPM!

# Exact 5 melody pitches of Vivaldi's Spring Allegro opening (E Major: E5, F#5, G#5, A5, B5!)
PITCHES = [76, 78, 80, 81, 83]
N_BELLS = len(PITCHES)

# Verbatim Vivaldi Spring Allegro opening (1725, public domain): (beat, midi)
MELODY = [
    (0.0,  76),                                        # Pickup: E5
    (1.0,  80), (2.0,  80), (3.0,  80), (4.0,  78), (4.5,  76),   # G#5 G#5 G#5 F#5-E5
    (5.0,  83), (8.0,  83), (8.5,  81),                # B5--- B5-A5
    (9.0,  80), (10.0, 80), (11.0, 80), (12.0, 78), (12.5, 76),   # G#5 G#5 G#5 F#5-E5
    (13.0, 83), (16.0, 83), (16.5, 81),                # B5--- B5-A5
    (17.0, 80), (18.0, 81), (18.5, 83), (19.0, 81), (20.0, 80),   # G#5 A5-B5 A5 G#5
    (21.0, 78),                                        # F#5--- (baroque dominant half-cadence -> loops straight into E5!)
]


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1725)  # Year Vivaldi published The Four Seasons!

    # 5 sculpted crystal cherry-blossom bells ascending gracefully along a curved botanical golden branch!
    u_b = np.linspace(0.0, 1.0, N_BELLS, dtype=np.float32)
    bell_x = (-1.42 + 2.84 * u_b).astype(np.float32)
    bell_y = (-0.32 * np.sin(math.pi * u_b)).astype(np.float32)
    bell_z = (-0.58 + 1.16 * u_b + 0.16 * np.sin(math.pi * u_b)).astype(np.float32)

    hit_t = np.array([b * BEAT_S for b, _ in MELODY], dtype=np.float32)
    hit_midi = np.array([m for _, m in MELODY], dtype=np.int32)
    hit_bell = np.array([PITCHES.index(m) for _, m in MELODY], dtype=np.int32)

    orb = np.zeros((TOTAL_F, 3), dtype=np.float32)
    bell_glow = np.zeros((TOTAL_F, N_BELLS), dtype=np.float32)
    bell_dip = np.zeros((TOTAL_F, N_BELLS), dtype=np.float32)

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

        b0 = int(hit_bell[k])
        b1 = int(hit_bell[k2])
        p0 = np.array([bell_x[b0], bell_y[b0], bell_z[b0] + 0.24], dtype=np.float32)
        p1 = np.array([bell_x[b1], bell_y[b1], bell_z[b1] + 0.24], dtype=np.float32)

        # Joyous bouncy spring arcs (higher soaring leaps on held B5 & F#5 beats!)
        hop_h = 0.30 + min(0.82, 0.58 * dt_seg)
        pos = p0 * (1.0 - u) + p1 * u
        pos[2] += hop_h * 4.0 * u * (1.0 - u)
        orb[f] = pos

        for j in range(n_ev):
            dt = (t - float(hit_t[j])) % DUR
            if dt < 1.2:
                bi = int(hit_bell[j])
                bell_glow[f, bi] = max(bell_glow[f, bi], math.exp(-dt / 0.30))
                bell_dip[f, bi] = max(bell_dip[f, bi], 0.08 * math.exp(-dt / 0.08) * math.sin(math.pi * min(1.0, dt / 0.10)))

    # 180 Drifting Sakura-Pink & Sunbeam-Gold Blossom Petals/Sparks bursting off struck bells!
    N_SP = 180
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        ev_i = k % n_ev
        bi = int(hit_bell[ev_i])
        t0 = float(hit_t[ev_i]) + rng.uniform(0.0, 0.08)
        ox, oy, oz = float(bell_x[bi]), float(bell_y[bi]), float(bell_z[bi] + 0.12)
        vx = rng.uniform(-0.75, 0.75)
        vy = rng.uniform(-0.35, 0.35)
        vz = rng.uniform(0.75, 1.95)
        life = rng.uniform(0.75, 1.55)
        rb = rng.uniform(0.015, 0.032)
        for f in range(TOTAL_F):
            dt = (f / FPS - t0) % DUR
            if 0.0 <= dt < life:
                u = dt / life
                sway = 0.14 * math.sin(4.0 * dt + k)
                sp_pos[f, k] = (ox + vx * dt + sway, oy + vy * dt, oz + vz * dt - 1.35 * dt * dt)
                sp_rad[f, k] = rb * (1.0 - u * u)

    seam_err = float(np.linalg.norm(orb[0] - orb[-1]))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        beat_s=np.float32(BEAT_S),
        orb=orb,
        bell_x=bell_x,
        bell_y=bell_y,
        bell_z=bell_z,
        bell_glow=bell_glow,
        bell_dip=bell_dip,
        hit_t=hit_t,
        hit_midi=hit_midi,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {n_ev} Vivaldi Spring notes, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
