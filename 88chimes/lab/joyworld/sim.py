"""Exact seamless simulation for joyworld/ — "can you guess the song?" (Joy to the World, 1719 PD).

    ~/rifeenv/bin/python sim.py <out.npz>

Descending royal Christmas emerald-ruby-gold crystal staircase carillon performing the complete
iconic opening phrases of Joy to the World in D Major (1719, Public Domain)!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames

# D Major scale spanning D5(74) .. D6(86) -> 8 radiant crystal bell stairs + upper E6(88)
PITCHES = [74, 76, 78, 79, 81, 83, 85, 86]  # D5, E5, F#5, G5, A5, B5, C#6, D6!
N_BELLS = len(PITCHES)


def p_idx(m):
    return min(range(N_BELLS), key=lambda i: abs(PITCHES[i] - m))


def main():
    out = sys.argv[1]

    # Exact iconic melody of "Joy to the World" in D Major (beat = 0.44s -> joyful majestic Christmas tempo!)
    # Format: (beat, midi, bass_midi_or_0, accent)
    b = 0.42
    SCORE = [
        # "Joy to the world, the Lord is come!"
        (0.0,  86, 38, 1.35),  # D6  (Joy)
        (1.0,  85, 0,  1.10),  # C#6 (to)
        (1.75, 83, 0,  1.05),  # B5  (the)
        (2.0,  81, 45, 1.30),  # A5  (world!)
        (3.5,  79, 43, 1.15),  # G5  (the)
        (4.0,  78, 38, 1.20),  # F#5 (Lord)
        (5.0,  76, 45, 1.15),  # E5  (is)
        (6.0,  74, 38, 1.40),  # D5  (come!)

        # "Let earth receive her King!"
        (7.5,  81, 45, 1.15),  # A5  (Let)
        (8.0,  83, 43, 1.25),  # B5  (earth)
        (9.5,  83, 43, 1.15),  # B5  (re-)
        (10.0, 85, 45, 1.30),  # C#6 (-ceive)
        (11.5, 85, 45, 1.15),  # C#6 (her)
        (12.0, 86, 38, 1.50),  # D6  (King!!)

        # "Let every heart prepare Him room..."
        (14.0, 86, 38, 1.15),  # D6
        (14.5, 86, 0,  1.10),  # D6
        (15.0, 85, 0,  1.10),  # C#6
        (15.5, 83, 43, 1.15),  # B5
        (16.0, 81, 38, 1.25),  # A5
        (16.75,81, 0,  1.05),  # A5
        (17.0, 79, 0,  1.10),  # G5
        (17.5, 78, 38, 1.25),  # F#5

        # "...and heaven and nature sing!" -> triumphant D6 GRAND CHRISTMAS CHORD!
        (18.5, 78, 0,  1.10),  # F#5
        (19.0, 78, 38, 1.15),  # F#5
        (19.5, 78, 0,  1.10),  # F#5
        (20.0, 79, 43, 1.20),  # G5
        (20.5, 81, 45, 1.25),  # A5
        (21.5, 79, 0,  1.15),  # G5
        (21.75,78, 0,  1.15),  # F#5
        (22.0, 76, 45, 1.30),  # E5
        (23.0, 74, 38, 1.75),  # D5 + D6 GRAND CHRISTMAS FINALE CHORD at ~10.06s!
    ]

    T0 = 0.40
    ev_t = np.array([T0 + r[0] * b for r in SCORE], dtype=np.float32)
    ev_m = np.array([r[1] for r in SCORE], dtype=np.int32)
    ev_b = np.array([r[2] for r in SCORE], dtype=np.int32)
    ev_a = np.array([r[3] for r in SCORE], dtype=np.float32)
    ev_bell = np.array([p_idx(r[1]) for r in SCORE], dtype=np.int32)

    # 8 ascending royal crystal bells arranged left-to-right (D5 low-right -> D6 high-left so opening cascades DOWN left-to-right!)
    #Wait: Joy to the World opens D6 -> C#6 -> B5 -> A5 -> G5 -> F#5 -> E5 -> D5!
    # Placing D6 (idx 7) on LEFT-TOP and D5 (idx 0) on RIGHT-BOTTOM makes the opening phrase literally CASCADE DOWNWARD left-to-right!!
    u_step = np.linspace(0.0, 1.0, N_BELLS)  # idx 0=D5 (right-bottom), idx 7=D6 (left-top)
    bx = 1.78 - 3.56 * u_step       # D6 at X=-1.78, D5 at X=+1.78!
    by = 0.35 * np.sin(np.pi * u_step)
    bz = -1.35 + 2.10 * u_step      # D6 high (+0.75), D5 low (-1.35)!
    bell_pos = np.stack([bx, by, bz], axis=-1).astype(np.float32)

    bell_glow = np.zeros((TOTAL, N_BELLS), dtype=np.float32)
    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    orb_glow = np.zeros(TOTAL, dtype=np.float32)

    T_REVEAL = 8.80

    for f in range(TOTAL):
        tf = f / FPS
        for i in range(len(ev_t)):
            dt = (tf - ev_t[i]) % DUR
            bi = ev_bell[i]
            if dt < 1.5:
                g = ev_a[i] * np.exp(-dt / 0.34)
                bell_glow[f, bi] = max(bell_glow[f, bi], float(g))
            if i == len(ev_t) - 1 and dt < 1.8:
                # Grand finale illuminates ALL 8 Christmas bells in D-major joy!
                for k in range(N_BELLS):
                    bell_glow[f, k] = max(bell_glow[f, k], float(1.15 * np.exp(-dt / 1.05)))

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
        p0 = bell_pos[ev_bell[prev_i]].copy()
        p1 = bell_pos[ev_bell[next_i]].copy()
        p0[2] += 0.30
        p1[2] += 0.30
        hop_h = min(0.95, 0.25 + 0.72 * span)
        op = (1.0 - u) * p0 + u * p1
        op[2] += hop_h * 4.0 * u * (1.0 - u)
        orb_pos[f] = op.astype(np.float32)

        d_imp = min(abs(tf - t0), abs(t1 - tf))
        orb_glow[f] = float(0.90 + 1.10 * np.exp(-d_imp / 0.07))

    seam_err = float(np.max(np.abs(orb_pos[0] - orb_pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        bell_pos=bell_pos,
        bell_glow=bell_glow,
        orb_pos=orb_pos,
        orb_glow=orb_glow,
        ev_t=ev_t,
        ev_m=ev_m,
        ev_b=ev_b,
        ev_a=ev_a,
        ev_bell=ev_bell,
        t_reveal=np.float32(T_REVEAL),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), Joy to the World ({len(ev_t)} festive chimes), seam_err={seam_err:.4f}")


if __name__ == "__main__":
    main()
