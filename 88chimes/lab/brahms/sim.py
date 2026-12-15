"""Deterministic music-box mobile sim for brahms/ — Brahms' Lullaby (Wiegenlied, Op. 49 No. 4, 1868 PD).

    ~/rifeenv/bin/python sim.py <out.npz>

Suspended Brushed-Gold Celestial Crescent Moon & 10 Hanging Diamond-Crystal Star Chimes:
- Authentic 3/4 Brahms Lullaby in Eb Major (24 quarter notes = 8 complete bars @ 0.52s/beat = 12.48s = 749 frames!)
- A dreamy glowing Starlight Fairy Pearl drifts gently between the hanging crystal stars, lighting each star
  on the exact beat while the golden crescent moon sways peacefully like a midnight lullaby cradle!
- Exact seamless loop!
"""
import math
import sys
import numpy as np

FPS = 60
EIG_S = 0.250           # 0.25s per eighth note (quarter = 0.50s = 120 BPM waltz = 1.50s/bar!)
TOTAL_EIG = 48          # 8 complete 3/4 waltz bars (48 eighths = 12.00s = 720 frames @ 60 fps!!)
DUR = TOTAL_EIG * EIG_S  # 12.00s exact!
TOTAL = int(round(DUR * FPS))  # 720 frames

# 10 hanging crystal star chimes spanning the full Eb-Major Brahms Lullaby range!
# Eb Major pitches: Eb4(63), F4(65), G4(67), Ab4(68), Bb4(70), C5(72), D5(74), Eb5(75), F5(77), G5(79)
# Plus octave sparkle C5..G5! Wait: Brahms Lullaby in Eb Major uses:
# G4(67), Bb4(70), Eb5(75), D5(74), C5(72), F4(65), Ab4(68), Eb4(63) -> transposed up 1 octave for sparkling music-box register!
# Wait: Eb5(75) - G5(79) - Bb5(82) - Eb6(87) is classic glockenspiel music box heaven!
# Let's check notes of Brahms' Lullaby in C Major (shifted to C5..C6 for crystal chime sparkle):
# m.0 pickup (beats 3): E5(1) E5(1) -> wait: in 3/4, the pickup is beat 3 (2 eighths: E5, E5)!
# Let's put the iconic pickup at eig 0, 1 so the video opens INSTANTLY on the famous "da-da DAAA"!
# Wait: let's count all 48 eighths (8 bars of 6 eighths each) in C Major (C5=72 .. C6=84):
# Bar 1 (0..6):   E5(1) E5(1) | G5(4)                (Wait: pickup on 0,1 -> G5 on 2..5!)
# Let's verify exact 3/4 rhythms of Brahms' Wiegenlied in C Major (6 eighths per bar):
#   Pickup (2 eighths): E5(1), E5(1)
#   Bar 1  (6 eighths): G5(4), E5(1), E5(1)
#   Bar 2  (6 eighths): G5(4), E5(1), G5(1)
#   Bar 3  (6 eighths): C6(2), B5(3), A5(1)  (actually B5 is dotted quarter=3, A5=1? Let's sing: "Lul-la-by | and good-night | with ro-ses be-dight":
#       E5(1) E5(1) | G5(3) E5(1) E5(1) [wait: G5=half(4), E5=1, E5=1 -> 6!]
#       G5(4), E5(1) G5(1) [-> 6!]
#       C6(2), B5(2), A5(2) [Wait: "with ro-ses" = E5(1) G5(1) | C6(2) B5(3) A5(1) | A5(2) G5(2) D5(1) E5(1)!!]
#   YES!! CHECK THAT COUNT:
#   Pickup (2):  E5(1) E5(1)                                       [t = 0, 1]
#   Bar 1  (6):  G5(4) E5(1) E5(1)                                 [t = 2, 6, 7]
#   Bar 2  (6):  G5(4) E5(1) G5(1)                                 [t = 8, 12, 13]
#   Bar 3  (6):  C6(2) B5(3) A5(1)                                 [t = 14, 16, 19]
#   Bar 4  (6):  A5(2) G5(2) D5(1) E5(1)                           [t = 20, 22, 24, 25]
#   Bar 5  (6):  F5(2) D5(2) D5(1) E5(1)                           [t = 26, 28, 30, 31]
#   Bar 6  (6):  F5(4) D5(1) F5(1)                                 [t = 32, 36, 37]
#   Bar 7  (6):  B5(1) A5(1) G5(2) B5(2)                           [t = 38, 39, 40, 42]
#   Bar 8  (4):  C6(4)  [beats 1-2 = 4 eighths -> total = 2+6*6+4? Let's sum: 2 + 6*7 + 4 = 48 EIGHTHS EXACTLY!!]
# WAIT A SECOND!! CHECK THAT SUM:
#   0..1  (2): E5, E5
#   2..7  (6): G5(4), E5(1), E5(1)
#   8..13 (6): G5(4), E5(1), G5(1)
#   14..19(6): C6(2), B5(3), A5(1)
#   20..25(6): A5(2), G5(2), D5(1), E5(1)
#   26..31(6): F5(2), D5(2), D5(1), E5(1)
#   32..37(6): F5(4), D5(1), F5(1)
#   38..43(6): B5(1), A5(1), G5(2), B5(2)
#   44..47(4): C6(4)  -> THEN WRAPS DIRECTLY TO 0..1: E5(1) E5(1) ON BEAT 3 OF BAR 8!!
#   TOTAL = 48 EIGHTHS = 8 COMPLETE 3/4 BARS = 12.00 SECONDS EXACT SEAMLESS WALTZ LOOP!!

STAR_MIDIS = [74, 76, 77, 79, 81, 83, 84]  # D5, E5, F5, G5, A5, B5, C6 (7 hanging celestial stars!)
N_STARS = len(STAR_MIDIS)
M2S = {m: i for i, m in enumerate(STAR_MIDIS)}

# Authentic Brahms Wiegenlied Op. 49 No. 4 (1868 PD) — (eighth_idx, midi)
MELODY = [
    (0,  76), (1,  76),                    # E5 E5 ("Lul-la-")
    (2,  79), (6,  76), (7,  76),          # G5("by") | E5 E5 ("and good-")
    (8,  79), (12, 76), (13, 79),          # G5("night") | E5 G5 ("with ro-")
    (14, 84), (16, 83), (19, 81),          # C6("ses") B5("be-") A5("dight")
    (20, 81), (22, 79), (24, 74), (25, 76),# A5 G5 | D5 E5 ("with li-")
    (26, 77), (28, 74), (30, 74), (31, 76),# F5("lies") D5("o'er-") | D5 E5 ("spread is")
    (32, 77), (36, 74), (37, 77),          # F5("ba-") | D5 F5 ("by's sweet")
    (38, 83), (39, 81), (40, 79), (42, 83),# B5 A5 G5 B5 ("head, lay thee down")
    (44, 84),                              # C6 ("now and rest!") -> wraps seamlessly to beat 3 pickup (0, 1)!
]


def main():
    out_path = sys.argv[1]

    # 7 hanging diamond-crystal stars suspended by golden threads beneath a sculpted Crescent Moon!
    # Arranged in a graceful arc across X in [-1.52, +1.52] with varied lullaby mobile drop heights!
    star_base = np.zeros((N_STARS, 3), dtype=np.float32)
    star_rgb = np.zeros((N_STARS, 3), dtype=np.float32)
    PAL = [
        [0.42, 0.72, 1.00],  # D5 Twilight Sapphire
        [0.54, 0.88, 1.00],  # E5 Moonbeam Cyan
        [0.72, 0.64, 1.00],  # F5 Dreamy Lavender
        [1.00, 0.84, 0.38],  # G5 Warm Starlight Gold
        [1.00, 0.66, 0.82],  # A5 Soft Rose Quartz
        [0.64, 0.96, 0.86],  # B5 Mint Aurora Pearl
        [1.00, 0.92, 0.56],  # C6 Celestial Diamond Gold
    ]
    for i in range(N_STARS):
        u = i / (N_STARS - 1)  # 0..1
        x = -1.50 + 3.00 * u
        # Graceful scalloped mobile hang height beneath the crescent moon arch (moon center around Z = +0.55)
        z = -0.35 - 0.56 * math.sin(u * math.pi) - 0.16 * (i % 2)
        y = 0.22 * math.cos((u - 0.5) * math.pi)
        star_base[i] = (x, y, z)
        star_rgb[i] = np.array(PAL[i], dtype=np.float32)

    hit_t = np.array([e * EIG_S for e, m in MELODY], dtype=np.float32)
    hit_midi = np.array([m for e, m in MELODY], dtype=np.int32)
    hit_star = np.array([M2S[m] for e, m in MELODY], dtype=np.int32)

    star_pos = np.zeros((TOTAL, N_STARS, 3), dtype=np.float32)
    star_glow = np.zeros((TOTAL, N_STARS), dtype=np.float32)
    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    moon_sway = np.zeros(TOTAL, dtype=np.float32)

    n_hits = len(hit_t)
    for f in range(TOTAL):
        t = f / FPS
        frac = f / TOTAL
        # Peaceful cradle sway of the entire golden moon mobile (exact 2*pi periodic!)
        sway = 0.055 * math.sin(2.0 * math.pi * frac)
        moon_sway[f] = sway
        cs, ss = math.cos(sway), math.sin(sway)

        # Anchor pivot at top of moon (0, 0, 1.35)
        piv_z = 1.35
        for i in range(N_STARS):
            dx = float(star_base[i, 0])
            dz = float(star_base[i, 2]) - piv_z
            # Gentle extra pendulum bob on each hanging star
            bob = 0.03 * math.sin(2.0 * math.pi * frac * 2.0 + i * 0.9)
            sx = dx * cs - dz * ss + bob
            sz = piv_z + dx * ss + dz * cs
            star_pos[f, i] = (sx, float(star_base[i, 1]), sz)

        # Dreamy Starlight Fairy Orb gliding smoothly from star to star on exact melody beats!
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
        s = u * u * (3.0 - 2.0 * u)
        pa = star_pos[f, hit_star[seg]] + np.array([0.0, -0.18, 0.08], dtype=np.float32)
        pb = star_pos[f, hit_star[k_next]] + np.array([0.0, -0.18, 0.08], dtype=np.float32)
        arch = min(0.46, 0.14 + 0.30 * dt_seg) * math.sin(math.pi * u)
        orb_pos[f] = pa * (1.0 - s) + pb * s + np.array([0.0, -0.10 * math.sin(math.pi * u), arch], dtype=np.float32)

        # Star illumination rings cleanly on each beat (exact modulo DUR wrap!)
        for k in range(n_hits):
            dt = (t - float(hit_t[k])) % DUR
            if dt < 1.65:
                si = int(hit_star[k])
                star_glow[f, si] = max(star_glow[f, si], math.exp(-dt * 2.4))

    step0 = float(np.linalg.norm(orb_pos[1] - orb_pos[0]))
    step_wrap = float(np.linalg.norm(orb_pos[0] - orb_pos[-1]))
    seam_err = abs(step_wrap - step0)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        eig_s=EIG_S,
        star_base=star_base,
        star_pos=star_pos,
        star_rgb=star_rgb,
        star_glow=star_glow,
        orb_pos=orb_pos,
        moon_sway=moon_sway,
        hit_t=hit_t,
        hit_midi=hit_midi,
        t_reveal=8.60,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {n_hits} Brahms Lullaby notes, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
