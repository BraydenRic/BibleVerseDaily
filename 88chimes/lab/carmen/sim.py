"""Exact seamless simulation for carmen/ — "can you guess the song?" (Bizet Carmen Habanera, 1875 PD).

    ~/rifeenv/bin/python sim.py <out.npz>

Spanish Royal Crimson-Velvet & Brushed-Gold 13-Rib Crystal Folding Fan Harp playing the unmistakable
chromatic descending Habanera from Georges Bizet's opera Carmen (1875, Public Domain) in D minor!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames

# Exact 13 chromatic pitches from D5(74) up to D6(86) mapped cleanly onto 13 Spanish Fan Ribs!
# D6 (idx 12) on left -> D5 (idx 0) on right so the seductive descending chromatic melody sweeps gracefully left-to-right!
PITCHES = list(range(74, 87))  # 74..86 inclusive = 13 exact chromatic half-steps!
N_RIBS = len(PITCHES)


def p_idx(m):
    return max(0, min(N_RIBS - 1, int(m) - 74))


def main():
    out = sys.argv[1]

    # Exact iconic Carmen Habanera ("L'amour est un oiseau rebelle", 1875 PD!)
    # Classic 2/4 Habanera tempo: quarter = 0.50s (120 BPM) -> eighth = 0.25s, dotted-eighth = 0.375s, sixteenth = 0.125s!
    q = 0.48
    # Format: (beat_in_quarters, midi, accent)
    SCORE = [
        # Phrase 1 (Bars 1-4): D6 - C#6 - C6 - B5 - Bb5 - A5 - Ab5 - G5 - F#5 - F5 - E5 - D5!
        (0.5,  86, 1.25), (1.0,  85, 1.15), (1.5,  84, 1.15),  # D6, C#6, C6
        (2.0,  84, 1.10), (2.25, 83, 1.10), (2.5,  82, 1.15), (3.0,  81, 1.25),  # C6-B5-Bb5-A5
        (4.0,  81, 1.20), (4.5,  80, 1.15), (5.0,  79, 1.20), (5.5,  78, 1.15),  # A5-Ab5-G5-F#5
        (6.0,  77, 1.25), (6.5,  76, 1.15), (7.0,  74, 1.35),                    # F5-E5-D5!

        # Phrase 2 (Bars 5-8): Seductive rising triplet turnaround & dramatic chromatic repeat!
        (8.5,  86, 1.30), (9.0,  85, 1.15), (9.5,  84, 1.15),
        (10.0, 84, 1.15), (10.25,83, 1.15), (10.5, 82, 1.20), (11.0, 81, 1.30),
        (12.0, 81, 1.20), (12.5, 80, 1.15), (13.0, 79, 1.25), (13.5, 78, 1.20),
        (14.0, 77, 1.25), (14.5, 76, 1.20), (15.0, 74, 1.40),

        # Climactic Finale Phrase (Bars 9-11: iconic soaring F5-G5-A5-Bb5-A5-G5-F5-E5-D5 -> D-minor fanfare chord!)
        (16.0, 77, 1.20), (16.5, 79, 1.20), (17.0, 81, 1.30), (17.5, 82, 1.30),
        (18.0, 81, 1.25), (18.5, 79, 1.20), (19.0, 77, 1.25), (19.5, 76, 1.30),
        (20.0, 74, 1.75),  # Dramatic D5 / D-minor Spanish cadence at ~10.05s!
    ]

    T0 = 0.45
    ev_t = np.array([T0 + r[0] * q for r in SCORE], dtype=np.float32)
    ev_m = np.array([r[1] for r in SCORE], dtype=np.int32)
    ev_a = np.array([r[2] for r in SCORE], dtype=np.float32)
    ev_rib = np.array([p_idx(r[1]) for r in SCORE], dtype=np.int32)

    # 13 radiating Spanish Crystal Fan Ribs spanning -62° (left=D6, idx 12) to +62° (right=D5, idx 0)!
    # Pivot centered at (0, 0, -1.78), fan radius = 2.45!
    PIVOT_Z = -1.78
    FAN_R = 2.42
    # idx 12 (D6) -> -62°, idx 0 (D5) -> +62°!
    rib_ang = np.linspace(np.radians(62.0), -np.radians(62.0), N_RIBS)  # angle from vertical +Z!
    tip_x = FAN_R * np.sin(rib_ang)
    tip_y = np.zeros(N_RIBS)
    tip_z = PIVOT_Z + FAN_R * np.cos(rib_ang)
    tip_pos = np.stack([tip_x, tip_y, tip_z], axis=-1).astype(np.float32)

    rib_glow = np.zeros((TOTAL, N_RIBS), dtype=np.float32)
    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    orb_glow = np.zeros(TOTAL, dtype=np.float32)

    T_REVEAL = 8.75

    for f in range(TOTAL):
        tf = f / FPS
        for i in range(len(ev_t)):
            dt = (tf - ev_t[i]) % DUR
            ri = ev_rib[i]
            if dt < 1.35:
                rib_glow[f, ri] = max(rib_glow[f, ri], float(ev_a[i] * np.exp(-dt / 0.30)))
            if i == len(ev_t) - 1 and dt < 1.7:
                # Finale ignites D-F-A-D Spanish fan chord!
                for kc in [0, 3, 7, 12]:
                    rib_glow[f, kc] = max(rib_glow[f, kc], float(1.25 * np.exp(-dt / 0.95)))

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
        p0 = tip_pos[ev_rib[prev_i]].copy()
        p1 = tip_pos[ev_rib[next_i]].copy()
        # Striker dances cleanly along the outer gilded edge of the Spanish crystal fan!
        p0[1] -= 0.22
        p1[1] -= 0.22
        # Radial lift along fan arc
        s = u * u * (3.0 - 2.0 * u)
        op = (1.0 - s) * p0 + s * p1
        op[2] += min(0.65, 0.16 + 0.45 * span) * np.sin(np.pi * u)
        orb_pos[f] = op.astype(np.float32)

        d_imp = min(abs(tf - t0), abs(t1 - tf))
        orb_glow[f] = float(0.90 + 1.10 * np.exp(-d_imp / 0.07))

    seam_err = float(np.max(np.abs(orb_pos[0] - orb_pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        pivot_z=np.float32(PIVOT_Z),
        fan_r=np.float32(FAN_R),
        rib_ang=rib_ang.astype(np.float32),
        tip_pos=tip_pos,
        rib_glow=rib_glow,
        orb_pos=orb_pos,
        orb_glow=orb_glow,
        ev_t=ev_t,
        ev_m=ev_m,
        ev_a=ev_a,
        ev_rib=ev_rib,
        q_beat=np.float32(q),
        t0=np.float32(T0),
        t_reveal=np.float32(T_REVEAL),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), Bizet Carmen Habanera ({len(ev_t)} chromatic strikes), seam_err={seam_err:.4f}")


if __name__ == "__main__":
    main()
