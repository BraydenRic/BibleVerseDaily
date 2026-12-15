"""Exact seamless simulation for nachtmusik/ — "can you guess the song?" (Mozart Eine kleine Nachtmusik, 1787 PD).

    ~/rifeenv/bin/python sim.py <out.npz>

Viennese Royal Sapphire-Gold Baroque Crystal Chime Arch playing the unmistakable Allegro opening
of Mozart's Serenade No. 13 "Eine kleine Nachtmusik" (K. 525, 1787, Public Domain) in G Major!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames

# 12 G-Major pitches spanning D5(74) .. D6(86) + A4(69), B4(71), C5(72)
PITCHES = [69, 71, 72, 74, 76, 78, 79, 81, 83, 84, 86, 88]
# A4, B4, C5, D5, E5, F#5, G5, A5, B5, C6, D6, E6
N_BARS = len(PITCHES)


def p_idx(m):
    return min(range(N_BARS), key=lambda i: abs(PITCHES[i] - m))


def main():
    out = sys.argv[1]

    # Exact iconic opening of Mozart's Eine kleine Nachtmusik (K. 525, Allegro in G Major, 1787 PD!)
    # Quarter note q = 0.42s, eighth e = 0.21s (~143 BPM crisp Viennese sparkle!)
    q = 0.415
    # Format: (beat_in_quarters, midi, bass_midi_or_0, accent)
    SCORE = [
        # Bars 1-2: "G5 - D5 - G5 - D5 | G5 - D5 - G5 - B5 - D6!!"
        (0.0,  79, 43, 1.35),  # G5
        (1.5,  74, 0,  1.05),  # D5
        (2.0,  79, 43, 1.25),  # G5
        (3.5,  74, 0,  1.05),  # D5
        (4.0,  79, 43, 1.25),  # G5
        (4.5,  74, 0,  1.05),  # D5
        (5.0,  79, 43, 1.15),  # G5
        (5.5,  83, 0,  1.20),  # B5
        (6.0,  86, 43, 1.45),  # D6!!

        # Bars 3-4: "C6 - A5 - C6 - A5 | C6 - A5 - F#5 - A5 - D5!!"
        (8.0,  84, 50, 1.35),  # C6
        (9.5,  81, 0,  1.05),  # A5
        (10.0, 84, 50, 1.25),  # C6
        (11.5, 81, 0,  1.05),  # A5
        (12.0, 84, 50, 1.25),  # C6
        (12.5, 81, 0,  1.05),  # A5
        (13.0, 78, 50, 1.15),  # F#5
        (13.5, 81, 0,  1.15),  # A5
        (14.0, 74, 50, 1.40),  # D5!!

        # Bars 5-8: Joyful dancing melody! "G5, G5-B5-A5-G5 | G5-F#5-F#5-A5-C6-F#5 | A5-G5-G5-B5-D6-G5..."
        (16.0, 79, 43, 1.20),  # G5
        (16.5, 79, 0,  1.05),  # G5
        (17.0, 83, 43, 1.15),  # B5
        (17.5, 81, 0,  1.10),  # A5
        (18.0, 79, 43, 1.20),  # G5
        (18.5, 78, 50, 1.15),  # F#5
        (19.0, 78, 0,  1.10),  # F#5
        (19.5, 81, 50, 1.15),  # A5
        (20.0, 84, 50, 1.25),  # C6
        (20.5, 78, 0,  1.10),  # F#5
        (21.0, 81, 43, 1.20),  # A5
        (21.5, 79, 0,  1.15),  # G5
        (22.0, 79, 43, 1.25),  # G5
        (22.5, 83, 0,  1.25),  # B5
        (23.0, 86, 43, 1.35),  # D6
        (23.5, 83, 0,  1.20),  # B5
        (24.0, 79, 43, 1.75),  # G5 GRAND G-MAJOR ROYAL CADENCE at ~10.30s!
    ]

    T0 = 0.35
    ev_t = np.array([T0 + r[0] * q for r in SCORE], dtype=np.float32)
    ev_m = np.array([r[1] for r in SCORE], dtype=np.int32)
    ev_b = np.array([r[2] for r in SCORE], dtype=np.int32)
    ev_a = np.array([r[3] for r in SCORE], dtype=np.float32)
    ev_bar = np.array([p_idx(r[1]) for r in SCORE], dtype=np.int32)

    # 12 sapphire-gold diamond chimes hung along a graceful inverted Baroque crescent arch!
    u_b = np.linspace(0.0, 1.0, N_BARS)
    ang = np.linspace(-np.radians(52.0), np.radians(52.0), N_BARS)
    R_ARCH = 2.45
    bar_x = R_ARCH * np.sin(ang)
    bar_y = 0.35 * (1.0 - np.cos(ang))
    bar_z = 0.72 - 1.35 * np.cos(ang)  # sleek curved palace harp cradle!
    bar_pos = np.stack([bar_x, bar_y, bar_z], axis=-1).astype(np.float32)

    bar_glow = np.zeros((TOTAL, N_BARS), dtype=np.float32)
    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    orb_glow = np.zeros(TOTAL, dtype=np.float32)

    T_REVEAL = 8.85

    for f in range(TOTAL):
        tf = f / FPS
        for i in range(len(ev_t)):
            dt = (tf - ev_t[i]) % DUR
            bi = ev_bar[i]
            if dt < 1.35:
                bar_glow[f, bi] = max(bar_glow[f, bi], float(ev_a[i] * np.exp(-dt / 0.28)))
            if i == len(ev_t) - 1 and dt < 1.6:
                for kc in [1, 3, 6, 8, 10]:  # G-B-D grand chord illumination!
                    bar_glow[f, kc] = max(bar_glow[f, kc], float(1.15 * np.exp(-dt / 0.90)))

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

        span = max(0.06, t1 - t0)
        u = np.clip((tf - t0) / span, 0.0, 1.0)
        p0 = bar_pos[ev_bar[prev_i]].copy()
        p1 = bar_pos[ev_bar[next_i]].copy()
        p0[2] += 0.34
        p1[2] += 0.34
        hop_h = min(1.05, 0.24 + 0.85 * span)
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
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), Mozart Eine kleine Nachtmusik ({len(ev_t)} chimes), seam_err={seam_err:.4f}")


if __name__ == "__main__":
    main()
