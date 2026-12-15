"""Exact seamless simulation for beethoven5/ — "can you guess the song?" (Beethoven Symphony No. 5, 1808 PD).

    ~/rifeenv/bin/python sim.py <out.npz>

Monumental Classical Obsidian & Brushed-Gold 12-Pillar Crystal Colonnade performing the iconic
"Fate" opening of Beethoven's Symphony No. 5 in C minor (Op. 67, 1808 Public Domain):
- Exact authentic rhythm & pitches: G-G-G-Eb! (fermata) · F-F-F-D! (fermata) · ascending fate cascade -> C-minor grand chord!
- Twin radiant molten-gold & sapphire crystal comet strikers sweeping cleanly across the 12 tuned crystal pillars
- Micro-shockwave impact bloom on the iconic fermata fate notes!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames

# 12 tuned C-minor concert pitches mapped cleanly onto 12 towering classical crystal pillars (left -> right):
# C4(60), D4(62), Eb4(63), F4(65), G4(67), Ab4(68), B4(71), C5(72), D5(74), Eb5(75), F5(77), G5(79)
# Plus high Ab5(80), C6(84) trigger upper harmonic sparkle on pillars 10-11
PITCHES = [60, 62, 63, 65, 67, 68, 71, 72, 74, 75, 77, 79]
N_PILLARS = len(PITCHES)


def p_to_idx(midi):
    # Map any pitch cleanly into 0..11 by closest pitch class / register
    best = 0
    best_d = 999
    for i, p in enumerate(PITCHES):
        d = abs(p - midi)
        if d < best_d:
            best_d = d
            best = i
    return best


def main():
    out = sys.argv[1]

    # Exact iconic opening of Beethoven's Symphony No. 5 in C minor (Op. 67, 1808, Public Domain!)
    # Format: (time_s, midi_main, dur_s, accent_strength, bass_midi_or_0)
    # Tempo: crisp Allegro con brio eighth-note = 0.175s!
    e = 0.175
    EVENTS = []

    # Motif 1: G-G-G-Eb!! (iconic fermata!)
    t = 0.45
    EVENTS.append((t,          79, 0.16, 1.0, 0))
    EVENTS.append((t + e,      79, 0.16, 1.0, 0))
    EVENTS.append((t + 2 * e,  79, 0.16, 1.0, 0))
    EVENTS.append((t + 3 * e,  75, 1.15, 1.6, 51))  # Eb fermata SLAM!

    # Motif 2: F-F-F-D!! (iconic second fermata!)
    t = 2.35
    EVENTS.append((t,          77, 0.16, 1.0, 0))
    EVENTS.append((t + e,      77, 0.16, 1.0, 0))
    EVENTS.append((t + 2 * e,  77, 0.16, 1.0, 0))
    EVENTS.append((t + 3 * e,  74, 1.25, 1.6, 50))  # D fermata SLAM!

    # Imitative Allegro Cascade (bars 6-17): relentless rising fate motifs!
    # 1. G4-G4-G4-Eb4
    t = 4.25
    for k in range(3):
        EVENTS.append((t + k * 0.155, 67, 0.15, 0.85, 0))
    EVENTS.append((t + 3 * 0.155, 63, 0.42, 1.10, 48))

    # 2. Ab4-Ab4-Ab4-F4
    t = 5.02
    for k in range(3):
        EVENTS.append((t + k * 0.155, 68, 0.15, 0.90, 0))
    EVENTS.append((t + 3 * 0.155, 65, 0.42, 1.15, 41))

    # 3. G4-G4-G4-Eb4 -> B4-B4-B4-G4 -> C5-C5-C5-Ab4 -> D5-D5-D5-B4 -> Eb5-Eb5-Eb5-C5!
    t = 5.78
    for motif_t, hi, lo, bm in [
        (5.78, 71, 67, 43),  # B4-B4-B4-G4
        (6.48, 72, 68, 44),  # C5-C5-C5-Ab4
        (7.18, 74, 71, 47),  # D5-D5-D5-B4
        (7.88, 75, 72, 48),  # Eb5-Eb5-Eb5-C5
    ]:
        for k in range(3):
            EVENTS.append((motif_t + k * 0.15, hi, 0.14, 1.0, 0))
        EVENTS.append((motif_t + 3 * 0.15, lo, 0.36, 1.25, bm))

    # Climactic Grand Fate Statement + C-Minor Resolution Chord (8.62s -> 10.6s)!
    t = 8.62
    for k in range(3):
        EVENTS.append((t + k * 0.155, 79, 0.15, 1.2, 0))
    EVENTS.append((t + 3 * 0.155, 75, 0.45, 1.45, 51))
    t = 9.40
    for k in range(3):
        EVENTS.append((t + k * 0.155, 77, 0.15, 1.2, 0))
    EVENTS.append((t + 3 * 0.155, 74, 0.42, 1.45, 43))
    # Final thunderous C-minor fate chord on pillar C5 (72) at 10.18s!
    EVENTS.append((10.18, 72, 1.55, 1.85, 36))

    ev_t = np.array([ev[0] for ev in EVENTS], dtype=np.float32)
    ev_m = np.array([ev[1] for ev in EVENTS], dtype=np.int32)
    ev_d = np.array([ev[2] for ev in EVENTS], dtype=np.float32)
    ev_a = np.array([ev[3] for ev in EVENTS], dtype=np.float32)
    ev_b = np.array([ev[4] for ev in EVENTS], dtype=np.int32)
    ev_p = np.array([p_to_idx(ev[1]) for ev in EVENTS], dtype=np.int32)

    # 12 towering pillars arranged in a grand classical horseshoe arc in front of camera
    # Span angle from -58° (left, C4 bass) to +58° (right, G5 treble), radius 2.55
    ang_p = np.linspace(-np.radians(56.0), np.radians(56.0), N_PILLARS)
    R_ARC = 2.55
    pillar_x = R_ARC * np.sin(ang_p)
    pillar_y = 0.85 + R_ARC * (1.0 - np.cos(ang_p))  # curves gracefully away from camera!
    # Classic stepped temple pediment height silhouette (tall bass -> medium -> soaring center-right!)
    pillar_h = 2.65 - 0.85 * np.linspace(0.0, 1.0, N_PILLARS)
    pillar_pos = np.stack([pillar_x, pillar_y, -1.65 + 0.5 * pillar_h], axis=-1).astype(np.float32)

    # Per-frame pillar glow, shockwave pulse, striker orb path, and subtle camera drama
    pillar_glow = np.zeros((TOTAL, N_PILLARS), dtype=np.float32)
    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    orb_glow = np.zeros(TOTAL, dtype=np.float32)
    cam_shake = np.zeros(TOTAL, dtype=np.float32)

    T_REVEAL = 9.15

    # Build smooth striker orb waypoints (exact wrap from last event back to first event!)
    for f in range(TOTAL):
        tf = f / FPS
        # Pillar glow & impact shake from every note (wrap-aware!)
        shake = 0.0
        for idx_e in range(len(EVENTS)):
            dt = (tf - ev_t[idx_e]) % DUR
            p_i = ev_p[idx_e]
            acc = ev_a[idx_e]
            tau = 0.22 + 0.45 * ev_d[idx_e]
            g = acc * np.exp(-dt / tau)
            if dt < 1.8:
                pillar_glow[f, p_i] = max(pillar_glow[f, p_i], float(g))
            if acc >= 1.4 and dt < 0.35:
                shake += 0.045 * (acc - 1.1) * np.exp(-dt / 0.11) * np.sin(2.0 * np.pi * 22.0 * dt)
            # Final C-minor grand chord ignites C-Eb-G pillars together!
            if idx_e == len(EVENTS) - 1 and dt < 1.6:
                for cp in [0, 2, 4, 7, 9, 11]:
                    pillar_glow[f, cp] = max(pillar_glow[f, cp], float(1.15 * np.exp(-dt / 0.95)))
        cam_shake[f] = shake

        # Find surrounding events (wrapping cleanly over DUR so frame 0 == frame 720!)
        # Index of last event <= tf
        prev_idx = -1
        for i in range(len(EVENTS)):
            if ev_t[i] <= tf:
                prev_idx = i
        if prev_idx == -1:
            prev_idx = len(EVENTS) - 1
            next_idx = 0
            t0 = ev_t[prev_idx] - DUR
            t1 = ev_t[next_idx]
        elif prev_idx == len(EVENTS) - 1:
            next_idx = 0
            t0 = ev_t[prev_idx]
            t1 = ev_t[next_idx] + DUR
        else:
            next_idx = prev_idx + 1
            t0 = ev_t[prev_idx]
            t1 = ev_t[next_idx]

        span = max(0.05, t1 - t0)
        u = np.clip((tf - t0) / span, 0.0, 1.0)
        p0 = pillar_pos[ev_p[prev_idx]].copy()
        p1 = pillar_pos[ev_p[next_idx]].copy()
        # Striker impacts the front face of each glowing pillar
        p0[1] -= 0.32
        p1[1] -= 0.32
        p0[2] = -0.35 + 0.35 * (ev_p[prev_idx] / 11.0)
        p1[2] = -0.35 + 0.35 * (ev_p[next_idx] / 11.0)

        # Crisp parabolic hop arc between struck pillars!
        arc_h = min(0.85, 0.22 + 0.38 * span)
        s = u * u * (3.0 - 2.0 * u)
        op = (1.0 - s) * p0 + s * p1
        op[2] += arc_h * np.sin(np.pi * u)
        op[1] -= 0.28 * np.sin(np.pi * u)
        orb_pos[f] = op.astype(np.float32)

        # Orb flares intensely right on strike impact!
        d_imp = min(abs(tf - t0), abs(t1 - tf))
        orb_glow[f] = float(0.85 + 1.15 * np.exp(-d_imp / 0.08))

    seam_err = float(np.max(np.abs(orb_pos[0] - orb_pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        pitches=np.array(PITCHES, dtype=np.int32),
        pillar_pos=pillar_pos,
        pillar_h=pillar_h.astype(np.float32),
        pillar_ang=ang_p.astype(np.float32),
        pillar_glow=pillar_glow,
        orb_pos=orb_pos,
        orb_glow=orb_glow,
        cam_shake=cam_shake,
        ev_t=ev_t,
        ev_m=ev_m,
        ev_d=ev_d,
        ev_a=ev_a,
        ev_b=ev_b,
        ev_p=ev_p,
        t_reveal=np.float32(T_REVEAL),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), Beethoven 5th ({len(EVENTS)} fate strikes), seam_err={seam_err:.4f}")


if __name__ == "__main__":
    main()
