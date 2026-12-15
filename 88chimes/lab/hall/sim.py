"""Deterministic accelerando sim for hall/ — Grieg's In the Hall of the Mountain King (1875, PD).

    ~/rifeenv/bin/python sim.py <out.npz>

3D Obsidian & Molten-Gold Cavern Torch-Crystal Amphitheater (11 tuned stalactite crystal pillars!):
- Complete 4-bar B-minor motif played in 3 ESCALATING ACCELERANDO PASSES:
  * Pass 1 (1.0x, 0.00..5.60s): Sneaky deep cavern tiptoe (B3..A4, emerald-gold glow)
  * Pass 2 (1.5x, 5.60..9.28s): Faster creeping chase (B4..A5, blazing amber-gold)
  * Pass 3 (2.1x, 9.28..12.00s): Manic Troll-King Frenzy! (B4+B5..A5+A6, fiery ruby-crimson + gold!)
- Total = 5.60 + 3.68 + 2.72 = 12.00s exact (720 frames @ 60 fps, seamless loop!)
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

# 11 unique scale/chromatic notes of B-minor Mountain King (relative to B4=71):
# B(0), C(1), C#(2), D(3), E(5), E#/F(6), F#(7), A(10), B'(12) -> 9 pitch pillars!
SEMI_TO_IDX = {0: 0, 1: 1, 2: 2, 3: 3, 5: 4, 6: 5, 7: 6, 10: 7, 12: 8}
N_PILLARS = 9

# Verbatim 4-bar motif (32 eighths): (eighth_offset, semitone_above_B)
MOTIF = [
    # Bar 1: B C# D E F# D F#(2)
    (0, 0), (1, 2), (2, 3), (3, 5), (4, 7), (5, 3), (6, 7),
    # Bar 2: F C# F(2) | E C E(2)
    (8, 6), (9, 2), (10, 6), (12, 5), (13, 1), (14, 5),
    # Bar 3: B C# D E F# D F# B'
    (16, 0), (17, 2), (18, 3), (19, 5), (20, 7), (21, 3), (22, 7), (23, 12),
    # Bar 4: A F# D F# A(4)
    (24, 10), (25, 7), (26, 3), (27, 7), (28, 10),
]

# 3 Accelerando Passes: (t_start, eig_s, base_midi, pass_idx, speed_mult)
PASSES = [
    (0.00, 0.175, 59, 0, 1.0),   # Pass 1: 5.60s (B3..B4 deep mysterious tiptoe!)
    (5.60, 0.115, 71, 1, 1.5),   # Pass 2: 3.68s (B4..B5 rising chase!)
    (9.28, 0.085, 71, 2, 2.1),   # Pass 3: 2.72s (B4+B5..B5+B6 blazing fiery finale!)
]


def main():
    out_path = sys.argv[1]

    # 9 sculpted hexagonal basalt-obsidian & glowing crystal cavern stalactite chime pillars
    # arranged in a dramatic rising horseshoe crown amphitheater!
    pil_pos = np.zeros((N_PILLARS, 3), dtype=np.float32)
    pil_h = np.zeros(N_PILLARS, dtype=np.float32)
    for k in range(N_PILLARS):
        u = k / (N_PILLARS - 1)  # 0..1
        ang = math.radians(-148.0 + 116.0 * u)  # dramatic curving cavern crescent facing camera!
        x = -1.62 + 3.24 * u
        y = 0.58 * math.cos((u - 0.5) * math.pi)
        h = 0.72 + 0.76 * u  # rising staircase heights left -> right!
        pil_pos[k] = (x, y, -1.35 + 0.5 * h)
        pil_h[k] = h

    # Build full hit timeline across all 3 passes (3 * 25 = 75 iconic notes!)
    hit_t, hit_midi, hit_pil, hit_pass = [], [], [], []
    for t0, es, b_midi, pi, _spd in PASSES:
        for e_off, semi in MOTIF:
            hit_t.append(t0 + e_off * es)
            hit_midi.append(b_midi + semi)
            hit_pil.append(SEMI_TO_IDX[semi])
            hit_pass.append(pi)
    hit_t = np.array(hit_t, dtype=np.float32)
    hit_midi = np.array(hit_midi, dtype=np.int32)
    hit_pil = np.array(hit_pil, dtype=np.int32)
    hit_pass = np.array(hit_pass, dtype=np.int32)
    n_hits = len(hit_t)

    # Dynamic per-frame orb bounce & pillar crystal glow + color escalation (emerald -> amber -> blazing ruby!)
    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    orb_rgb = np.zeros((TOTAL, 3), dtype=np.float32)
    pil_glow = np.zeros((TOTAL, N_PILLARS), dtype=np.float32)
    pil_rgb = np.zeros((TOTAL, N_PILLARS, 3), dtype=np.float32)
    speed_arr = np.zeros(TOTAL, dtype=np.float32)
    pass_arr = np.zeros(TOTAL, dtype=np.int32)

    COL_P0 = np.array([0.18, 0.94, 0.62], dtype=np.float32)  # Pass 1: eerie cavern emerald-gold
    COL_P1 = np.array([1.00, 0.68, 0.16], dtype=np.float32)  # Pass 2: blazing torchlight molten amber
    COL_P2 = np.array([1.00, 0.22, 0.34], dtype=np.float32)  # Pass 3: fiery Mountain King ruby-crimson!

    for f in range(TOTAL):
        t = f / FPS
        # Current pass & smooth heat interpolation!
        if t < 5.60:
            cur_p = 0
            spd = 1.0 + 0.15 * (t / 5.60)
            heat = 0.25 * (t / 5.60)
            c_theme = COL_P0 * (1.0 - heat) + COL_P1 * heat
        elif t < 9.28:
            cur_p = 1
            u_p = (t - 5.60) / 3.68
            spd = 1.5 + 0.25 * u_p
            c_theme = COL_P1 * (1.0 - 0.35 * u_p) + COL_P2 * (0.35 * u_p)
        else:
            cur_p = 2
            u_p = (t - 9.28) / 2.72
            spd = 2.1 + 0.40 * u_p
            c_theme = COL_P2 * (1.0 - 0.25 * u_p) + np.array([1.00, 0.84, 0.28], dtype=np.float32) * (0.25 * u_p)
        pass_arr[f] = cur_p
        speed_arr[f] = spd
        orb_rgb[f] = c_theme

        # Locate active note hop segment [t_a, t_b) modulo DUR
        seg = n_hits - 1
        for k in range(n_hits):
            if t >= hit_t[k]:
                seg = k
            else:
                break
        k_next = (seg + 1) % n_hits
        t_a = float(hit_t[seg])
        t_b = float(hit_t[k_next]) + (DUR if k_next == 0 else 0.0)
        dt_seg = max(t_b - t_a, 1e-4)
        u = np.clip((t - t_a) / dt_seg, 0.0, 1.0)

        p_a = pil_pos[hit_pil[seg]].copy(); p_a[2] = -1.35 + pil_h[hit_pil[seg]] + 0.14
        p_b = pil_pos[hit_pil[k_next]].copy(); p_b[2] = -1.35 + pil_h[hit_pil[k_next]] + 0.14
        # Real snappy parabolic bounce arc (g*t^2 feel!)
        arc = min(0.85, 0.22 + 1.35 * dt_seg) * (4.0 * u * (1.0 - u))
        orb_pos[f] = p_a * (1.0 - u) + p_b * u + np.array([0.0, -0.08 * math.sin(math.pi * u), arc], dtype=np.float32)

        # Pillar glow decay & blazing theme tint!
        for k in range(N_PILLARS):
            pil_rgb[f, k] = c_theme
        for k in range(n_hits):
            dt = (t - float(hit_t[k])) % DUR
            if dt < 0.72:
                pk = int(hit_pil[k])
                pil_glow[f, pk] = max(pil_glow[f, pk], math.exp(-dt * 5.2))

    step0 = float(np.linalg.norm(orb_pos[1] - orb_pos[0]))
    step_wrap = float(np.linalg.norm(orb_pos[0] - orb_pos[-1]))
    seam_err = abs(step_wrap - step0)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        pil_pos=pil_pos,
        pil_h=pil_h,
        orb_pos=orb_pos,
        orb_rgb=orb_rgb,
        pil_glow=pil_glow,
        pil_rgb=pil_rgb,
        speed_arr=speed_arr,
        pass_arr=pass_arr,
        hit_t=hit_t,
        hit_midi=hit_midi,
        hit_pass=hit_pass,
        t_reveal=9.28,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {n_hits} Mountain King accelerando notes, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
