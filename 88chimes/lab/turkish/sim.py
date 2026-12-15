"""Deterministic 3D Crystal Carillon simulation for turkish/ (Mozart's Turkish March / Rondo Alla Turca, 1783 PD).

    ~/rifeenv/bin/python sim.py ~/88lab/turkish/sim.npz

768 frames (12.80 s @ 60 fps = 2 verbatim passes of the iconic 8-bar A-section = 128 sixteenth-notes @ 150 BPM!).
A blazing ruby-gold pearl leaps in bouncy parabolic arcs up & down a 3D Viennese Golden Spiral Carillon of
12 pitch-ordered beveled crystal xylophone bars (G#4 -> C6), looping seamlessly on the exact barline!
"""
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.80
TOTAL_F = int(round(DUR * FPS))  # 768 frames
N_STEPS = 128                    # 2 full 8-bar passes (64 sixteenths each!)
STEP_S = DUR / N_STEPS           # 0.10000 s per 16th note (exact lively 150 BPM Allegro!)

# Exact 14 unique melody pitches in Mozart's Rondo Alla Turca A-section (sorted low -> high!)
PITCHES = [68, 69, 71, 72, 74, 75, 76, 77, 78, 79, 80, 81, 83, 84]
N_BARS = len(PITCHES)

# Verbatim 8-bar A-section (64 sixteenth-notes, A minor -> E minor -> B7 -> Em -> repeats seamlessly!)
PHRASE_64 = [
    (0,  71), (1,  69), (2,  68), (3,  69),
    (4,  72),
    (8,  74), (9,  72), (10, 71), (11, 72),
    (12, 76),
    (16, 77), (17, 76), (18, 75), (19, 76),
    (20, 83), (21, 81), (22, 80), (23, 81),
    (24, 83), (25, 81), (26, 80), (27, 81),
    (28, 84),
    (32, 81), (34, 84),
    (36, 83), (38, 81), (40, 79), (42, 81),
    (44, 83), (46, 81), (48, 79), (50, 81),
    (52, 83), (54, 81), (56, 79), (58, 78),
    (60, 76),
]

EVENTS = []
for rep in range(2):
    for st, m in PHRASE_64:
        EVENTS.append((rep * 64 + st, m, rep))


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1783)  # Year Mozart composed K. 331!

    # Sculpted 3D Viennese Golden Crystal Staircase Arc (14 crystal bars curving gracefully across XZ!)
    # Gently arched amphitheater step profile: low pitch bottom-left -> sparkling high C6 top-right!
    u_b = np.linspace(0.0, 1.0, N_BARS, dtype=np.float32)
    bar_x = (-1.68 + 3.36 * u_b).astype(np.float32)
    bar_y = (-0.52 * np.sin(math.pi * u_b)).astype(np.float32)
    bar_z = (-1.10 + 1.82 * u_b).astype(np.float32)
    bar_len = (0.76 - 0.30 * u_b).astype(np.float32)

    hit_t = np.array([ev[0] * STEP_S for ev in EVENTS], dtype=np.float32)
    hit_midi = np.array([ev[1] for ev in EVENTS], dtype=np.int32)
    hit_rep = np.array([ev[2] for ev in EVENTS], dtype=np.int32)
    hit_bar = np.array([PITCHES.index(ev[1]) for ev in EVENTS], dtype=np.int32)

    # Compute continuous bouncy parabolic marble arcs jumping from bar to bar (exact wrapped loop!)
    orb = np.zeros((TOTAL_F, 3), dtype=np.float32)
    bar_glow = np.zeros((TOTAL_F, N_BARS), dtype=np.float32)
    bar_dip = np.zeros((TOTAL_F, N_BARS), dtype=np.float32)

    n_ev = len(EVENTS)
    for f in range(TOTAL_F):
        t = f / FPS
        # Find active interval [k, (k+1)%n_ev]
        k = int(np.searchsorted(hit_t, t, side="right")) - 1
        if k < 0:
            k = n_ev - 1
        k2 = (k + 1) % n_ev
        t0 = float(hit_t[k])
        t1 = float(hit_t[k2]) if k2 > 0 else DUR
        dt_seg = max(1e-4, t1 - t0)
        u = (t - t0) / dt_seg
        u = max(0.0, min(1.0, u))

        b0 = int(hit_bar[k])
        b1 = int(hit_bar[k2])
        p0 = np.array([bar_x[b0], bar_y[b0], bar_z[b0] + 0.14], dtype=np.float32)
        p1 = np.array([bar_x[b1], bar_y[b1], bar_z[b1] + 0.14], dtype=np.float32)

        # Crisp bouncy gravity parabola scaled to jump duration (higher hops on quarters, snappy skips on 16ths!)
        hop_h = 0.22 + min(0.72, 1.35 * dt_seg)
        pos = p0 * (1.0 - u) + p1 * u
        pos[2] += hop_h * 4.0 * u * (1.0 - u)
        orb[f] = pos

        # Bar glow & mechanical recoil dip (wrapped seamlessly!)
        for j in range(n_ev):
            dt = (t - float(hit_t[j])) % DUR
            if dt < 0.70:
                bi = int(hit_bar[j])
                bar_glow[f, bi] = max(bar_glow[f, bi], math.exp(-dt / 0.18))
                bar_dip[f, bi] = max(bar_dip[f, bi], 0.065 * math.exp(-dt / 0.06) * math.sin(math.pi * min(1.0, dt / 0.07)))

    # 180 Fiery Ruby-Gold Impact Sparks popping off the struck crystal bars!
    N_SP = 180
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        ev_i = k % n_ev
        bi = int(hit_bar[ev_i])
        t0 = float(hit_t[ev_i])
        ox, oy, oz = float(bar_x[bi]), float(bar_y[bi]), float(bar_z[bi] + 0.10)
        vx = rng.uniform(-0.85, 0.85)
        vy = rng.uniform(-0.45, 0.45)
        vz = rng.uniform(0.95, 2.35)
        life = rng.uniform(0.32, 0.62)
        rb = rng.uniform(0.012, 0.026)
        for f in range(TOTAL_F):
            dt = (f / FPS - t0) % DUR
            if 0.0 <= dt < life:
                u = dt / life
                sp_pos[f, k] = (ox + vx * dt, oy + vy * dt, oz + vz * dt - 2.6 * dt * dt)
                sp_rad[f, k] = rb * (1.0 - u * u)

    seam_err = float(np.linalg.norm(orb[0] - orb[-1]))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        step_s=np.float32(STEP_S),
        orb=orb,
        bar_x=bar_x,
        bar_y=bar_y,
        bar_z=bar_z,
        bar_len=bar_len,
        bar_glow=bar_glow,
        bar_dip=bar_dip,
        hit_t=hit_t,
        hit_midi=hit_midi,
        hit_rep=hit_rep,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {n_ev} Turkish March notes, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
