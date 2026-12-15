"""Exact seamless simulation for williamtell/ — "can you guess the song?" (Rossini William Tell Overture, 1829 PD).

    ~/rifeenv/bin/python sim.py <out.npz>

14 sculpted brushed-gold & ruby crystal chime hurdles swept in an undulating gallery arch,
leaped by a blazing golden galloping comet orb in exact rhythm with the iconic Finale of
Rossini's William Tell Overture (1829, Public Domain)!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames

# E Major concert pitches spanning B4(71) -> C#6(85) mapped onto 12 sparkling crystal chimes!
PITCHES = [68, 71, 73, 75, 76, 78, 80, 81, 83, 85, 87, 88]
# G#4(68), B4(71), C#5(73), D#5(75), E5(76), F#5(78), G#5(80), A5(81), B5(83), C#6(85), D#6(87), E6(88)
N_BARS = len(PITCHES)


def p_idx(m):
    return min(range(N_BARS), key=lambda i: abs(PITCHES[i] - m))


def main():
    out = sys.argv[1]

    # Exact iconic galloping theme of Rossini's William Tell Overture Finale (E Major, 1829 PD!)
    # Rhythmic unit: 16th note s = 0.118s, 8th note e = 0.236s, quarter q = 0.472s (~127 BPM gallop!)
    # Format: (beat_in_16ths, midi, bass_midi_or_0, accent)
    s = 0.116

    # Iconic 8-bar Theme A (32 beats = 64 sixteenths = 7.42s) + celebratory Finale Repeat/Cadence!
    # Pickup: B-B | Bar 1: B-B-B-B-B-E-F#-G# | Bar 2: B-B-E-F#-G#-F#-D#-B | ...
    # Using classic galloping notation (16th-16th-8th = 0, 1, 2 -> next at 4!):
    SCORE_16 = [
        # Pickup + Bars 1-2: "da-da DUM, da-da DUM, da-da DUM DUM DUM!"
        (0,  71, 0,  0.85), (1,  71, 0,  0.85),
        (2,  71, 40, 1.15), (4,  71, 0,  0.85), (5,  71, 0,  0.85),
        (6,  71, 47, 1.15), (8,  71, 0,  0.85), (9,  71, 0,  0.85),
        (10, 71, 40, 1.15), (12, 76, 0,  1.05), (14, 78, 0,  1.05), (16, 80, 40, 1.30),
        # Bars 3-4: "da-da DUM, da-da DUM, E-G#-F#-D#-B!"
        (18, 71, 0,  0.85), (19, 71, 0,  0.85),
        (20, 71, 40, 1.15), (22, 71, 0,  0.85), (23, 71, 0,  0.85),
        (24, 76, 40, 1.20), (26, 80, 0,  1.15), (28, 78, 47, 1.25), (30, 75, 0,  1.05), (32, 71, 47, 1.20),
        # Bars 5-6: "da-da DUM, da-da DUM, da-da DUM-E-F#-G#!"
        (34, 71, 0,  0.85), (35, 71, 0,  0.85),
        (36, 71, 40, 1.15), (38, 71, 0,  0.85), (39, 71, 0,  0.85),
        (40, 71, 47, 1.15), (42, 71, 0,  0.85), (43, 71, 0,  0.85),
        (44, 71, 40, 1.15), (46, 76, 0,  1.10), (48, 78, 0,  1.15), (50, 80, 40, 1.35),
        # Bars 7-8: Iconic soaring C#6-B5-A5-G#5-F#5-G#5-E5!!
        (52, 85, 45, 1.45), (54, 83, 0,  1.20), (56, 81, 45, 1.25), (58, 80, 40, 1.20),
        (60, 78, 47, 1.25), (62, 80, 47, 1.20), (64, 76, 40, 1.45),

        # Climactic Finale Fanfare Echo (bars 9-11: triumphant ascending gallop into E6 GRAND CHORD!)
        (68, 76, 0,  0.90), (69, 76, 0,  0.90),
        (70, 76, 40, 1.20), (72, 80, 0,  1.15), (74, 83, 47, 1.25),
        (76, 85, 45, 1.40), (78, 83, 0,  1.20), (80, 81, 45, 1.25), (82, 80, 40, 1.25),
        (84, 78, 47, 1.30), (86, 83, 47, 1.35), (88, 88, 40, 1.75),  # E6 VICTORY CHORD at ~10.55s!
    ]

    T0 = 0.35
    ev_t = np.array([T0 + row[0] * s for row in SCORE_16], dtype=np.float32)
    ev_m = np.array([row[1] for row in SCORE_16], dtype=np.int32)
    ev_b = np.array([row[2] for row in SCORE_16], dtype=np.int32)
    ev_a = np.array([row[3] for row in SCORE_16], dtype=np.float32)
    ev_bar = np.array([p_idx(row[1]) for row in SCORE_16], dtype=np.int32)

    # 12 crystal chimes arranged along a graceful rising wave arc facing camera
    u_bar = np.linspace(0.0, 1.0, N_BARS)
    bar_x = -2.05 + 4.10 * u_bar
    bar_y = 0.55 * np.sin(np.pi * u_bar)
    bar_z = -0.95 + 0.72 * np.sin(np.pi * u_bar * 0.92) + 0.35 * u_bar
    bar_pos = np.stack([bar_x, bar_y, bar_z], axis=-1).astype(np.float32)

    bar_glow = np.zeros((TOTAL, N_BARS), dtype=np.float32)
    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    orb_glow = np.zeros(TOTAL, dtype=np.float32)

    T_REVEAL = 8.95

    for f in range(TOTAL):
        tf = f / FPS
        for i in range(len(ev_t)):
            dt = (tf - ev_t[i]) % DUR
            bi = ev_bar[i]
            if dt < 1.2:
                g = ev_a[i] * np.exp(-dt / 0.24)
                bar_glow[f, bi] = max(bar_glow[f, bi], float(g))
            if i == len(ev_t) - 1 and dt < 1.4:
                # Victory chord illuminates E-G#-B-E bars together!
                for k_c in [0, 1, 4, 6, 8, 11]:
                    bar_glow[f, k_c] = max(bar_glow[f, k_c], float(1.1 * np.exp(-dt / 0.85)))

        # Wrap-around smooth galloping orb hops between struck bars!
        prev_i = -1
        for i in range(len(ev_t)):
            if ev_t[i] <= tf:
                prev_i = i
        if prev_i == -1:
            prev_i = len(ev_t) - 1
            next_i = 0
            t0, t1 = ev_t[prev_i] - DUR, ev_t[next_i]
        elif prev_i == len(ev_t) - 1:
            next_i = 0
            t0, t1 = ev_t[prev_i], ev_t[next_i] + DUR
        else:
            next_i = prev_i + 1
            t0, t1 = ev_t[prev_i], ev_t[next_i]

        span = max(0.05, t1 - t0)
        u = np.clip((tf - t0) / span, 0.0, 1.0)
        p0 = bar_pos[ev_bar[prev_i]].copy()
        p1 = bar_pos[ev_bar[next_i]].copy()
        p0[2] += 0.24
        p1[2] += 0.24
        # Crisp energetic equestrian bounce arc!
        hop_h = min(1.05, 0.28 + 1.45 * span)
        op = (1.0 - u) * p0 + u * p1
        op[2] += hop_h * 4.0 * u * (1.0 - u)
        orb_pos[f] = op.astype(np.float32)

        d_imp = min(abs(tf - t0), abs(t1 - tf))
        orb_glow[f] = float(0.90 + 1.10 * np.exp(-d_imp / 0.06))

    seam_err = float(np.max(np.abs(orb_pos[0] - orb_pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        bar_pos=bar_pos,
        bar_glow=bar_glow,
        orb_pos=orb_pos,
        orb_glow=orb_glow,
        ev_t=ev_t,
        ev_m=ev_m,
        ev_b=ev_b,
        ev_a=ev_a,
        ev_bar=ev_bar,
        t_reveal=np.float32(T_REVEAL),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), William Tell Overture ({len(ev_t)} galloping notes), seam_err={seam_err:.4f}")


if __name__ == "__main__":
    main()
