"""Deterministic joyous ballet sim for cancan/ — Offenbach's Infernal Galop / Can-Can (1858, PD).

    ~/rifeenv/bin/python sim.py <out.npz>

Parisian Moulin-Gold & Jewel-Crystal Carousel Arch Chimes (10 tuned crystal fan bars!):
- Authentic 16-bar Can-Can melody in C Major (2 exhilarating passes @ 160 BPM = 12.00s = 720 frames @ 60 fps!)
- Pass 1 (0..6.0s): Single sparkling Ruby-Gold Acrobat Orb leaping gracefully across the crystal carousel!
- Pass 2 (6.0..12.0s): Twin Ruby-Gold + Electric-Cyan Acrobat Orbs harmonizing in celebratory octaves!
- Reveal: "CAN-CAN · Offenbach (1858)"
"""
import math
import sys
import numpy as np

FPS = 60
EIG_S = 0.1875           # 160 BPM exhilarating Parisian galop! (quarter=0.375s, 2/4 bar=0.75s, 16 bars=12.00s exact!)
TOTAL_EIG = 64           # 16 bars of 2/4 (4 eighths/bar) = 12.00s EXACT!
DUR = TOTAL_EIG * EIG_S  # 12.00s
TOTAL = int(round(DUR * FPS))  # 720 frames

# 10 crystal carousel arch pitches covering C5..C6 + G4 bass lift!
# C5(72), D5(74), E5(76), F5(77), G5(79), A5(81), B5(83), C6(84), D6(86), E6(88)
BAR_MIDIS = [72, 74, 76, 77, 79, 81, 83, 84]  # Pure sparkling C5..C6 octave!
N_BARS = len(BAR_MIDIS)
M2B = {m: i for i, m in enumerate(BAR_MIDIS)}

# Authentic Offenbach Orpheus in the Underworld — Infernal Galop / Can-Can (1858 PD) in C Major!
# 8 bars (32 eighths) per pass x 2 passes = 64 eighths = 12.00s EXACT!
# Bar 1: C5(4)                          -> "DAAAAA!"
# Bar 2: D5(1) F5(1) E5(1) D5(1)        -> "da-da-da-da"
# Bar 3: G5(2) G5(2)                    -> "DA! DA!"
# Bar 4: G5(1) A5(1) E5(1) F5(1)        -> "da-da-da-da"
# Bar 5: D5(2) D5(2)                    -> "DA! DA!"
# Bar 6: D5(1) F5(1) E5(1) D5(1)        -> "da-da-da-da"
# Bar 7: C5(1) C6(1) B5(1) A5(1)        -> "da-DA-da-da"
# Bar 8: G5(1) F5(1) E5(1) D5(1)        -> "da-da-da-da" -> slams right back into C5!!
ONE_PASS = [
    (0,  72),
    (4,  74), (5,  77), (6,  76), (7,  74),
    (8,  79), (10, 79),
    (12, 79), (13, 81), (14, 76), (15, 77),
    (16, 74), (18, 74),
    (20, 74), (21, 77), (22, 76), (23, 74),
    (24, 72), (25, 84), (26, 83), (27, 81),
    (28, 79), (29, 77), (30, 76), (31, 74),
]

MELODY = [(e, m, 0) for e, m in ONE_PASS] + [(e + 32, m, 1) for e, m in ONE_PASS]


def main():
    out_path = sys.argv[1]

    # 8 sweeping Parisian Parisian Moulin-Gold & Ruby-Sapphire Crystal Carousel Arch Chimes!
    bar_pos = np.zeros((N_BARS, 3), dtype=np.float32)
    bar_rot_y = np.zeros(N_BARS, dtype=np.float32)
    bar_rgb = np.zeros((N_BARS, 3), dtype=np.float32)

    PAL = [
        [1.00, 0.24, 0.48],  # C5 Moulin Ruby
        [1.00, 0.56, 0.22],  # D5 Sunset Amber
        [1.00, 0.84, 0.28],  # E5 Champagne Gold
        [0.24, 0.96, 0.62],  # F5 Parisian Emerald
        [0.18, 0.86, 1.00],  # G5 Riviera Cyan
        [0.34, 0.54, 1.00],  # A5 Royal Sapphire
        [0.74, 0.38, 1.00],  # B5 Opera Amethyst
        [1.00, 0.92, 0.54],  # C6 Diamond Gold Peak!
    ]

    for k in range(N_BARS):
        u = k / (N_BARS - 1)  # 0..1
        # Wide festive semicircular carnival rainbow fan arch!
        ang = math.radians(-148.0 + 116.0 * u)
        x = -1.66 + 3.32 * u
        z = -0.78 + 0.64 * math.sin(u * math.pi)
        y = 0.22 * math.cos((u - 0.5) * math.pi)
        bar_pos[k] = (x, y, z)
        bar_rot_y[k] = -0.32 * (2.0 * u - 1.0)
        bar_rgb[k] = np.array(PAL[k], dtype=np.float32)

    hit_t = np.array([e * EIG_S for e, m, p2 in MELODY], dtype=np.float32)
    hit_midi = np.array([m for e, m, p2 in MELODY], dtype=np.int32)
    hit_bar = np.array([M2B[m] for e, m, p2 in MELODY], dtype=np.int32)
    hit_p2 = np.array([p2 for e, m, p2 in MELODY], dtype=np.int32)
    n_hits = len(hit_t)

    orb1_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    orb2_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    orb2_rad = np.zeros(TOTAL, dtype=np.float32)
    bar_glow = np.zeros((TOTAL, N_BARS), dtype=np.float32)
    bar_kick = np.zeros((TOTAL, N_BARS), dtype=np.float32)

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
        u = np.clip((t - t_a) / dt_seg, 0.0, 1.0)

        pa = bar_pos[hit_bar[seg]] + np.array([0.0, -0.14, 0.42], dtype=np.float32)
        pb = bar_pos[hit_bar[k_next]] + np.array([0.0, -0.14, 0.42], dtype=np.float32)
        # Bouncy high-kick Parisian acrobatic parabolic hop!
        arc = min(0.95, 0.24 + 1.50 * dt_seg) * (4.0 * u * (1.0 - u))
        orb1_pos[f] = pa * (1.0 - u) + pb * u + np.array([0.0, -0.10 * math.sin(math.pi * u), arc], dtype=np.float32)

        # Twin celebratory Cyan Acrobat Orb joins on Pass 2 (t in [5.85, 11.85])!
        p2_env = 0.0
        if 5.80 <= t <= 11.85:
            p2_env = min(1.0, (t - 5.80) / 0.30) * min(1.0, (11.85 - t) / 0.30)
        orb2_rad[f] = 0.0001 + 0.112 * p2_env
        orb2_pos[f] = np.array([-orb1_pos[f, 0] * 0.85, orb1_pos[f, 1] + 0.12, orb1_pos[f, 2] + 0.16], dtype=np.float32)

        for k in range(n_hits):
            dt = (t - float(hit_t[k])) % DUR
            if dt < 0.65:
                bi = int(hit_bar[k])
                env = math.exp(-dt * 5.2)
                bar_glow[f, bi] = max(bar_glow[f, bi], env)
                bar_kick[f, bi] = max(bar_kick[f, bi], 0.12 * env)

    step0 = float(np.linalg.norm(orb1_pos[1] - orb1_pos[0]))
    step_wrap = float(np.linalg.norm(orb1_pos[0] - orb1_pos[-1]))
    seam_err = abs(step_wrap - step0)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        eig_s=EIG_S,
        bar_pos=bar_pos,
        bar_rot_y=bar_rot_y,
        bar_rgb=bar_rgb,
        orb1_pos=orb1_pos,
        orb2_pos=orb2_pos,
        orb2_rad=orb2_rad,
        bar_glow=bar_glow,
        bar_kick=bar_kick,
        hit_t=hit_t,
        hit_midi=hit_midi,
        hit_p2=hit_p2,
        t_reveal=8.60,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {n_hits} Can-Can notes, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
