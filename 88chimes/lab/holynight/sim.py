"""Deterministic stained-glass chime sim for holynight/ — Adolphe Adam's O Holy Night (1847, PD).

    ~/rifeenv/bin/python sim.py <out.npz>

5th Christmas seasonal banger! Towering Brushed-Gold & Stained-Glass Cathedral Rose-Arch Window
with 8 faceted jewel lancet crystal chimes framing a blazing 8-pointed Star of Bethlehem at apex!
Complete iconic opening 12/8 verse ("O holy night, the stars are brightly shining /
It is the night of our dear Savior's birth!") = 48 eighths @ 0.25s = 12.00s (720 frames @ 60 fps)!
"""
import math
import sys
import numpy as np

FPS = 60
EIG_S = 0.250           # 12/8 stately cathedral carol: 48 eighths = 12.00s EXACT!
TOTAL_EIG = 48
DUR = TOTAL_EIG * EIG_S # 12.00s
TOTAL = int(round(DUR * FPS))  # 720 frames

# 8 cathedral lancet chime pitches covering C5..C6 (C5, D5, E5, F5, G5, A5, B5, C6)!
LANCET_MIDIS = [72, 74, 76, 77, 79, 81, 83, 84]
N_LANCETS = len(LANCET_MIDIS)
M2L = {m: i for i, m in enumerate(LANCET_MIDIS)}

# Authentic Adolphe Adam — Cantique de Noël / O Holy Night (1847 PD) in C Major (12/8, 6 eighths per half-bar):
# Format: (eighth_idx, midi)
MELODY = [
    # "O ho-ly night," -> E5(3) E5(2) E5(1) | G5(4) G5(2)
    (0,  76), (3,  76), (5,  76),
    (6,  79), (10, 79),
    # "the stars are bright-ly shi-ning," -> A5(2) A5(1) F5(2) A5(1) | C6(6)!!
    (12, 81), (14, 81), (15, 77), (17, 81),
    (18, 84),
    # "It is the night" -> G5(2) G5(1) E5(2) D5(1) | C5(3)
    (24, 79), (26, 79), (27, 76), (29, 74),
    (30, 72),
    # "of our dear Sa-vior's birth!" -> E5(2) F5(1) | G5(3) F5(2) D5(1) | C5(6)!!
    (33, 76), (35, 77),
    (36, 79), (39, 77), (41, 74),
    (42, 72),
]


def main():
    out_path = sys.argv[1]

    # 8 cathedral stained-glass lancet crystal chimes arranged in a soaring arched gothic window!
    lan_pos = np.zeros((N_LANCETS, 3), dtype=np.float32)
    lan_h = np.zeros(N_LANCETS, dtype=np.float32)
    lan_rgb = np.zeros((N_LANCETS, 3), dtype=np.float32)

    PAL = [
        [0.18, 0.48, 1.00],  # C5 Cathedral Cobalt Sapphire
        [0.22, 0.72, 1.00],  # D5 Starlight Cyan
        [0.18, 0.88, 0.64],  # E5 Bethlehem Emerald
        [0.98, 0.76, 0.24],  # F5 Candlelight Gold
        [1.00, 0.52, 0.24],  # G5 Warm Amber Glass
        [0.96, 0.26, 0.48],  # A5 Royal Cathedral Ruby
        [0.68, 0.36, 1.00],  # B5 Advent Violet
        [1.00, 0.92, 0.56],  # C6 Celestial Star Gold Peak!
    ]

    BASE_Z = -1.42
    for k in range(N_LANCETS):
        u = k / (N_LANCETS - 1)  # 0..1
        x = -1.56 + 3.12 * u
        # Gothic lancet arch: taller vaulted windows in the center, graceful side lancets!
        h = 1.05 + 0.72 * math.sin(u * math.pi)
        lan_pos[k] = (x, 0.0, BASE_Z + 0.5 * h)
        lan_h[k] = h
        lan_rgb[k] = np.array(PAL[k], dtype=np.float32)

    hit_t = np.array([e * EIG_S for e, m in MELODY], dtype=np.float32)
    hit_midi = np.array([m for e, m in MELODY], dtype=np.int32)
    hit_lan = np.array([M2L[m] for e, m in MELODY], dtype=np.int32)
    n_hits = len(hit_t)

    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    lan_glow = np.zeros((TOTAL, N_LANCETS), dtype=np.float32)
    star_glow = np.zeros(TOTAL, dtype=np.float32)

    for f in range(TOTAL):
        t = f / FPS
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
        u = float(np.clip((t - t_a) / dt_seg, 0.0, 1.0))
        s = u * u * (3.0 - 2.0 * u)

        pa = lan_pos[hit_lan[seg]] + np.array([0.0, -0.22, 0.12], dtype=np.float32)
        pb = lan_pos[hit_lan[k_next]] + np.array([0.0, -0.22, 0.12], dtype=np.float32)
        arch = min(0.55, 0.15 + 0.25 * dt_seg) * math.sin(math.pi * u)
        orb_pos[f] = pa * (1.0 - s) + pb * s + np.array([0.0, -0.10 * math.sin(math.pi * u), arch], dtype=np.float32)

        peak_s = 0.0
        for k in range(n_hits):
            dt = (t - float(hit_t[k])) % DUR
            if dt < 1.85:
                li = int(hit_lan[k])
                env = math.exp(-dt * 2.2)
                lan_glow[f, li] = max(lan_glow[f, li], env)
                if hit_midi[k] >= 81:
                    peak_s = max(peak_s, env)
        star_glow[f] = 2.6 + 5.8 * peak_s

    step0 = float(np.linalg.norm(orb_pos[1] - orb_pos[0]))
    step_wrap = float(np.linalg.norm(orb_pos[0] - orb_pos[-1]))
    seam_err = abs(step_wrap - step0)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        eig_s=EIG_S,
        base_z=BASE_Z,
        lan_pos=lan_pos,
        lan_h=lan_h,
        lan_rgb=lan_rgb,
        orb_pos=orb_pos,
        lan_glow=lan_glow,
        star_glow=star_glow,
        hit_t=hit_t,
        hit_midi=hit_midi,
        t_reveal=8.60,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {n_hits} O Holy Night notes, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
