"""Deterministic Celtic harp sim for greensleeves/ — Greensleeves / What Child Is This (1580, PD).

    ~/rifeenv/bin/python sim.py <out.npz>

6th Christmas / Medieval seasonal classic! Sculpted Brushed-Gold & Emerald-Jade Celtic Arch Harp
holding 10 angled crystal strings (E4..F5) plucked by a luminous twilight-emerald fairy orb
through the complete haunting 8-bar 6/8 Renaissance ballad (48 eighths @ 0.25s = 12.00s exact!).
"""
import math
import sys
import numpy as np

FPS = 60
EIG_S = 0.250           # 6/8 lyrical Renaissance harp ballad: 1 bar = 6 eighths = 1.50s, 8 bars = 12.00s EXACT!
TOTAL_EIG = 48
DUR = TOTAL_EIG * EIG_S # 12.00s
TOTAL = int(round(DUR * FPS))  # 720 frames

# 10 Celtic crystal harp strings covering A minor Greensleeves verbatim (E4..F5 shifted up 1 octave to E5..F6?
# Let's keep warm singing A4..F5: E4(64), G4(67), G#4(68), A4(69), B4(71), C5(72), D5(74), E5(76), F5(77) -> 9 pure crystal strings!)
STR_MIDIS = [64, 67, 68, 69, 71, 72, 74, 76, 77]
N_STR = len(STR_MIDIS)
M2S = {m: i for i, m in enumerate(STR_MIDIS)}

# Authentic Greensleeves / What Child Is This? (1580, PD) in A minor (6/8 time, 8 complete bars = 48 eighths!):
# Pickup beat 6 = eig 47 (or put pickup A4 right at eig 0 -> 8 bars wrapping seamlessly on A4!)
# Check exact 48-eighth count (6 eighths per bar, 8 bars!):
#   eig 0 (pickup): A4(1)
#   Bar 1 (1..6):   C5(2) D5(1) E5(1.5) F5(0.5) E5(1)   -> [1, 3, 4, 5.5, 6] wait: use crisp 12/8 or half-eighths!
#   Let's check exact fractional eig timings!
#   0.0: A4
#   1.0: C5,  3.0: D5,  4.0: E5,  5.5: F5,  6.0: E5
#   7.0: D5,  9.0: B4, 10.0: G4, 11.5: A4, 12.0: B4
#  13.0: C5, 15.0: A4, 16.0: A4, 17.5: G#4, 18.0: A4
#  19.0: B4, 21.0: G#4, 22.0: E4 (held 2), 24.0: A4 (pickup to second half!)
#  25.0: C5, 27.0: D5, 28.0: E5, 29.5: F5, 30.0: E5
#  31.0: D5, 33.0: B4, 34.0: G4, 35.5: A4, 36.0: B4
#  37.0: C5, 38.5: B4, 39.0: A4, 40.0: G#4, 41.5: F#4? Wait: A4-G#4-F#4-G#4 -> A4!! Let's include F#4(66)!!
STR_MIDIS = [64, 66, 67, 68, 69, 71, 72, 74, 76, 77]  # 10 Celtic strings: E4, F#4, G4, G#4, A4, B4, C5, D5, E5, F5!
N_STR = len(STR_MIDIS)
M2S = {m: i for i, m in enumerate(STR_MIDIS)}

# Verbatim 8-bar Greensleeves / What Child Is This? (48 eighths = 12.00s EXACT seamless cadence back to eig 0!)
MELODY = [
    # Phrase 1 (Bars 1–4: "Alas my love, you do me wrong..." / "What child is this, who laid to rest...")
    (0.0,  69),                                          # A4 pickup
    (1.0,  72), (3.0,  74), (4.0,  76), (5.5,  77), (6.0,  76),  # C5 D5 E5. F5 E5
    (7.0,  74), (9.0,  71), (10.0, 67), (11.5, 69), (12.0, 71),  # D5 B4 G4. A4 B4
    (13.0, 72), (15.0, 69), (16.0, 69), (17.5, 68), (18.0, 69),  # C5 A4 A4. G#4 A4
    (19.0, 71), (21.0, 68), (22.0, 64),                          # B4 G#4 E4---
    # Phrase 2 (Bars 5–8: "...to cast me off discourteously!" / "...on Mary's lap is sleeping?")
    (24.0, 69),                                          # A4 pickup
    (25.0, 72), (27.0, 74), (28.0, 76), (29.5, 77), (30.0, 76),  # C5 D5 E5. F5 E5
    (31.0, 74), (33.0, 71), (34.0, 67), (35.5, 69), (36.0, 71),  # D5 B4 G4. A4 B4
    (37.0, 72), (38.5, 71), (39.0, 69), (40.0, 68), (41.5, 66), (42.0, 68),  # C5. B4 A4 G#4. F#4 G#4
    (43.0, 69),                                          # A4--- (home resolution -> eig 48 = eig 0 A4 pickup!!)
]


def main():
    out_path = sys.argv[1]

    # 10 Celtic Arch Harp strings suspended inside an authentic curved Irish/Celtic gold pillar harp!
    str_bot = np.zeros((N_STR, 3), dtype=np.float32)
    str_top = np.zeros((N_STR, 3), dtype=np.float32)
    str_mid = np.zeros((N_STR, 3), dtype=np.float32)
    str_rgb = np.zeros((N_STR, 3), dtype=np.float32)

    for k in range(N_STR):
        u = k / (N_STR - 1)  # 0 = deep tall left pillar string, 1 = delicate short treble string!
        x = -1.36 + 2.72 * u
        # Diagonal Celtic harp soundbox rising from bottom-left (-1.36, -1.32) to right (+1.36, -0.58)
        zb = -1.30 + 0.68 * u
        # Sweeping S-curve Celtic harmonic neck arch across top!
        zt = 0.96 - 0.56 * (u ** 0.72) + 0.16 * math.sin(u * math.pi * 1.4)
        str_bot[k] = (x, 0.0, zb)
        str_top[k] = (x, 0.0, zt)
        str_mid[k] = (x, 0.0, 0.5 * (zb + zt))
        # Forest Emerald -> Celtic Mint -> Burnished Gold gradient!
        str_rgb[k] = np.array([
            0.14 + 0.86 * (u ** 1.25),
            0.86 + 0.12 * math.sin(u * math.pi),
            0.46 + 0.24 * (1.0 - u),
        ], dtype=np.float32)

    hit_t = np.array([e * EIG_S for e, m in MELODY], dtype=np.float32)
    hit_midi = np.array([m for e, m in MELODY], dtype=np.int32)
    hit_str = np.array([M2S[m] for e, m in MELODY], dtype=np.int32)
    n_hits = len(hit_t)

    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    str_glow = np.zeros((TOTAL, N_STR), dtype=np.float32)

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

        pa = str_mid[hit_str[seg]] + np.array([0.0, -0.18, 0.0], dtype=np.float32)
        pb = str_mid[hit_str[k_next]] + np.array([0.0, -0.18, 0.0], dtype=np.float32)
        arch = min(0.42, 0.12 + 0.22 * dt_seg) * math.sin(math.pi * u)
        orb_pos[f] = pa * (1.0 - s) + pb * s + np.array([0.0, -0.10 * math.sin(math.pi * u), arch], dtype=np.float32)

        for k in range(n_hits):
            dt = (t - float(hit_t[k])) % DUR
            if dt < 1.55:
                si = int(hit_str[k])
                str_glow[f, si] = max(str_glow[f, si], math.exp(-dt * 2.6))

    step0 = float(np.linalg.norm(orb_pos[1] - orb_pos[0]))
    step_wrap = float(np.linalg.norm(orb_pos[0] - orb_pos[-1]))
    seam_err = abs(step_wrap - step0)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        eig_s=EIG_S,
        str_bot=str_bot,
        str_top=str_top,
        str_rgb=str_rgb,
        orb_pos=orb_pos,
        str_glow=str_glow,
        hit_t=hit_t,
        hit_midi=hit_midi,
        t_reveal=8.60,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {n_hits} Greensleeves notes, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
