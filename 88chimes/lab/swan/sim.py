"""Deterministic ballet choreography sim for swan/ — Tchaikovsky's Swan Lake Theme (1877, public domain).

    ~/rifeenv/bin/python sim.py <out.npz>

Moonlit White-Crystal Twin-Winged Swan Harp over dark sapphire mirror lake:
- 14 sculpted feathered beveled crystal wing chimes arranged in a soaring symmetrical swan-wing silhouette!
- Complete 8-bar iconic B-minor oboe period (64 eighths @ 0.20s = 12.80s = 768 frames @ 60 fps):
  * Pass 1 (bars 1–4): Solo luminous White Swan Pearl gliding smoothly in balletic arcs!
  * Pass 2 (bars 5–8): Twin White Swan + Liquid Gold Crown Orbs harmonizing in soaring octaves!
  * Song reveal: "SWAN LAKE · Tchaikovsky (1877)"
- Exact seamless 0.000000 loop!
"""
import math
import sys
import numpy as np

FPS = 60
EIG_S = 0.200          # 0.20s per eighth note (1 bar = 1.60s, crisp flowing ballet tempo)
TOTAL_EIG = 64         # 8 complete bars (2 full 4-bar phrases!)
DUR = TOTAL_EIG * EIG_S  # 12.80s
TOTAL = int(round(DUR * FPS))  # 768 frames

# 14 feathered crystal wing chimes (7 left wing low->mid, 7 right wing mid->high, mirrored arch!)
# Pitches cover every note of B minor Swan Lake + soaring octave climax!
# Left wing (idx 0..6, x < 0 -> center) + Right wing (idx 7..13, center -> x > 0)
WING_MIDIS = [
    67, 71, 73, 74, 76, 78, 79,   # Left wing:  G4, B4, C#5, D5, E5, F#5, G5
    79, 78, 76, 74, 73, 71, 83,   # Right wing: G5, F#5, E5, D5, C#5, B4, B5 (wingtip peak!)
]
# Wait: better monotonic pitch-to-wing mapping so the orb sweeps gracefully left-to-right & mirrors cleanly!
# Left wing (0..6): G4(67), A4(69), B4(71), C#5(73), D5(74), E5(76), F#5(78)
# Right wing (7..13): F#5(78), G5(79), A5(81), B5(83), C#6(85), D6(86), F#6(90)
WING_MIDIS = [67, 69, 71, 73, 74, 76, 78, 78, 79, 81, 83, 85, 86, 90]
N_CHIMES = len(WING_MIDIS)

# Authentic Tchaikovsky Swan Lake (Op. 20, Act II No. 10 Scene, B minor, 4/4)
# Format: (eighth_index, midi, chime_idx, is_pass2)
MELODY = [
    # --- PHRASE 1 (Bars 1–4, solo moonlit White Swan Pearl on Left/Inner Wing) ---
    # Bar 1: F#5(4) | B4(1) C#5(1) D5(1) E5(1)
    (0,  78, 6, 0),
    (4,  71, 2, 0),
    (5,  73, 3, 0),
    (6,  74, 4, 0),
    (7,  76, 5, 0),
    # Bar 2: F#5(3) D5(1) | F#5(3) D5(1)
    (8,  78, 6, 0),
    (11, 74, 4, 0),
    (12, 78, 6, 0),
    (15, 74, 4, 0),
    # Bar 3: F#5(3) B4(1) | D5(1) B4(1) G4(1) D5(1)
    (16, 78, 6, 0),
    (19, 71, 2, 0),
    (20, 74, 4, 0),
    (21, 71, 2, 0),
    (22, 67, 0, 0),
    (23, 74, 4, 0),
    # Bar 4: B4(6) + graceful turnaround harp sigh (D5-E5 -> into Phrase 2!)
    (24, 71, 2, 0),
    (30, 74, 4, 0),
    (31, 76, 5, 0),

    # --- PHRASE 2 (Bars 5–8, soaring emotional forte + Twin Golden Crown Orb on Right Wing!) ---
    # Bar 5: F#5(4) | B4(1) C#5(1) D5(1) E5(1)
    (32, 78, 7, 1),
    (36, 71, 2, 1),
    (37, 73, 3, 1),
    (38, 74, 4, 1),
    (39, 76, 5, 1),
    # Bar 6: F#5(3) D5(1) | F#5(3) D5(1)
    (40, 78, 7, 1),
    (43, 74, 4, 1),
    (44, 78, 7, 1),
    (47, 74, 4, 1),
    # Bar 7: F#5(3) B4(1) | D5(1) B4(1) G4(1) D5(1)
    (48, 78, 7, 1),
    (51, 71, 2, 1),
    (52, 74, 4, 1),
    (53, 71, 2, 1),
    (54, 67, 0, 1),
    (55, 74, 4, 1),
    # Bar 8: B4(6) sustained triumphant swan cadence + subtle pickup breath into bar 1!
    (56, 71, 2, 1),
    (61, 74, 4, 1),
    (62, 76, 5, 1),
]


def main():
    out_path = sys.argv[1]

    # Sculpted symmetrical Twin Swan Wing chime positions (14 feathered crystal bars!)
    # Left wing (idx 0..6): outer left (-1.78, +0.92) swooping down-inward to crown (-0.28, -0.30)
    # Right wing (idx 7..13): crown (+0.28, -0.30) sweeping up-outward to outer right (+1.78, +0.92)
    chime_pos = np.zeros((N_CHIMES, 3), dtype=np.float32)
    chime_rot_y = np.zeros(N_CHIMES, dtype=np.float32)
    chime_len = np.zeros(N_CHIMES, dtype=np.float32)
    chime_rgb = np.zeros((N_CHIMES, 3), dtype=np.float32)

    for k in range(7):
        u = k / 6.0  # 0 = outer wingtip, 1 = inner heart near crown
        # Graceful soaring arched swan wing spine!
        x_l = -1.68 + 1.38 * u
        z_l = 0.44 * ((1.0 - u) ** 1.30) - 0.34 + 0.42 * math.sin(u * math.pi)
        y_l = -0.16 * math.sin(u * math.pi)
        rot_l = -0.52 * (1.0 - u) - 0.08  # fans gracefully OUTWARD like sweeping swan feathers!
        ln_l = 1.12 - 0.44 * u  # majestic sweeping outer primary plumes -> shorter inner plumes!

        # Left wing (idx k = 0..6) — center positioned so feather base sits FLUSH on gold wing arch!
        chime_pos[k] = (x_l, y_l, z_l)
        chime_rot_y[k] = rot_l
        chime_len[k] = ln_l
        # Moonlit pearlescent ivory-ice sapphire gradient!
        chime_rgb[k] = np.array([
            0.78 + 0.22 * u,
            0.88 + 0.10 * u,
            1.00,
        ], dtype=np.float32)

        # Right wing mirror (idx 7 = inner right, idx 13 = outer right!)
        kr = 13 - k
        chime_pos[kr] = (-x_l, y_l, z_l)
        chime_rot_y[kr] = -rot_l
        chime_len[kr] = ln_l
        # Warm champagne-pearl to celestial diamond gold gradient!
        chime_rgb[kr] = np.array([
            1.00,
            0.86 + 0.12 * (1.0 - u),
            0.52 + 0.42 * (1.0 - u),
        ], dtype=np.float32)

    hit_t = np.array([e * EIG_S for e, m, c, p2 in MELODY], dtype=np.float32)
    hit_midi = np.array([m for e, m, c, p2 in MELODY], dtype=np.int32)
    hit_chime = np.array([c for e, m, c, p2 in MELODY], dtype=np.int32)
    hit_p2 = np.array([p2 for e, m, c, p2 in MELODY], dtype=np.int32)

    # Secondary Golden Crown Orb hits mirrored right-wing octave chimes during Pass 2!
    orb1_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    orb2_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    orb2_rad = np.zeros(TOTAL, dtype=np.float32)
    chime_glow = np.zeros((TOTAL, N_CHIMES), dtype=np.float32)
    chime_vib = np.zeros((TOTAL, N_CHIMES), dtype=np.float32)

    # Helper: smooth balletic parabolic hop between consecutive melody notes (wraps seamlessly!)
    n_hits = len(hit_t)
    for f in range(TOTAL):
        t = f / FPS
        # Find active segment [t_a, t_b) modulo DUR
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
        # Smoothstep horizontal glide + lyrical ballet arch above the feather chimes!
        s = u * u * (3.0 - 2.0 * u)
        pa = chime_pos[hit_chime[seg]] + np.array([0.0, -0.22, 0.16], dtype=np.float32)
        pb = chime_pos[hit_chime[k_next]] + np.array([0.0, -0.22, 0.16], dtype=np.float32)
        arch = min(0.58, 0.16 + 0.34 * dt_seg) * math.sin(math.pi * u)
        orb1_pos[f] = pa * (1.0 - s) + pb * s + np.array([0.0, -0.14 * math.sin(math.pi * u), arch], dtype=np.float32)

        # Twin Golden Orb mirrors gracefully on the opposite wing during Pass 2 (t in [6.0, 12.6])!
        p2_env = 0.0
        if 5.8 <= t <= 12.55:
            p2_env = min(1.0, (t - 5.8) / 0.55) * min(1.0, (12.55 - t) / 0.55)
        orb2_rad[f] = 0.0001 + 0.115 * (p2_env ** 0.7)
        orb2_pos[f] = np.array([-orb1_pos[f, 0], orb1_pos[f, 1] + 0.08, orb1_pos[f, 2] + 0.08], dtype=np.float32)

        # Ring glow & crystalline feather vibration for every struck chime (wrapping seamlessly!)
        for k in range(n_hits):
            dt = (t - float(hit_t[k])) % DUR
            if dt < 1.35:
                ci = int(hit_chime[k])
                env = math.exp(-dt * 3.1)
                chime_glow[f, ci] = max(chime_glow[f, ci], env)
                chime_vib[f, ci] += 0.045 * env * math.sin(dt * 42.0)
                if hit_p2[k] == 1:
                    # Also illuminate the mirrored right-wing golden octave feather!
                    ci_m = (N_CHIMES - 1) - ci
                    chime_glow[f, ci_m] = max(chime_glow[f, ci_m], env * 0.92)
                    chime_vib[f, ci_m] += 0.040 * env * math.sin(dt * 42.0)

    # Exact seamless loop error (frame 0 vs frame TOTAL-1 wrapping to frame 0)
    seam_err = float(np.linalg.norm(orb1_pos[0] - orb1_pos[-1]))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        eig_s=EIG_S,
        chime_pos=chime_pos,
        chime_rot_y=chime_rot_y,
        chime_len=chime_len,
        chime_rgb=chime_rgb,
        orb1_pos=orb1_pos,
        orb2_pos=orb2_pos,
        orb2_rad=orb2_rad,
        chime_glow=chime_glow,
        chime_vib=chime_vib,
        hit_t=hit_t,
        hit_midi=hit_midi,
        hit_chime=hit_chime,
        hit_p2=hit_p2,
        t_reveal=9.60,  # Reveals "Swan Lake · Tchaikovsky (1877)" at soaring climax!
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {n_hits} Swan Lake notes, step_seam={seam_err:.4f}")


if __name__ == "__main__":
    main()
