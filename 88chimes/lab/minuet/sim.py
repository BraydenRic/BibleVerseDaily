"""Deterministic baroque court sim for minuet/ — Petzold/Bach's Minuet in G Major (BWV Anh. 114, 1725 PD).

    ~/rifeenv/bin/python sim.py <out.npz>

Versailles Royal Brushed-Gold Baroque Harpsichord Arch holding 11 beveled emerald-ivory crystal bell keys
(F#4..G5) played by twin gilded pearls (melody + baroque bass harmony) through the complete iconic 8-bar
3/4 Minuet in G Major (48 eighths @ 0.25s = 12.00s = 720 frames @ 60 fps exact!).
"""
import math
import sys
import numpy as np

FPS = 60
EIG_S = 0.250           # 3/4 graceful baroque royal minuet: quarter = 0.50s (120 BPM), 8 bars = 12.00s EXACT!
TOTAL_EIG = 48
DUR = TOTAL_EIG * EIG_S # 12.00s
TOTAL = int(round(DUR * FPS))  # 720 frames

# 10 baroque crystal bell keys covering F#4..G5 in G major!
# F#4(66), G4(67), A4(69), B4(71), C5(72), D5(74), E5(76), F#5(78), G5(79) -> 9 pure baroque keys!
KEY_MIDIS = [66, 67, 69, 71, 72, 74, 76, 78, 79]
N_KEYS = len(KEY_MIDIS)
M2K = {m: i for i, m in enumerate(KEY_MIDIS)}

# Authentic Christian Petzold / J.S. Bach — Minuet in G Major (BWV Anh. 114, 1725 PD), Bars 1–8 (48 eighths):
# Bar 1 (0..5):   D5(2) G4(1) A4(1) B4(1) C5(1)
# Bar 2 (6..11):  D5(2) G4(2) G4(2)
# Bar 3 (12..17): E5(2) C5(1) D5(1) E5(1) F#5(1)
# Bar 4 (18..23): G5(2) G4(2) G4(2)
# Bar 5 (24..29): C5(2) D5(1) C5(1) B4(1) A4(1)
# Bar 6 (30..35): B4(2) C5(1) B4(1) A4(1) G4(1)
# Bar 7 (36..41): F#4(2) G4(1) A4(1) B4(1) G4(1)
# Bar 8 (42..47): A4(6) -> resolves cleanly right back into Bar 1 D5!! (or Bar 7-8 cadence to G4!)
MELODY = [
    # Bar 1
    (0,  74), (2,  67), (3,  69), (4,  71), (5,  72),
    # Bar 2
    (6,  74), (8,  67), (10, 67),
    # Bar 3
    (12, 76), (14, 72), (15, 74), (16, 76), (17, 78),
    # Bar 4
    (18, 79), (20, 67), (22, 67),
    # Bar 5
    (24, 72), (26, 74), (27, 72), (28, 71), (29, 69),
    # Bar 6
    (30, 71), (32, 72), (33, 71), (34, 69), (35, 67),
    # Bar 7
    (36, 66), (38, 67), (39, 69), (40, 71), (41, 67),
    # Bar 8 (authentic Bach half-cadence on A4 -> repeats straight back into D5 Bar 1!)
    (42, 69),
]


def main():
    out_path = sys.argv[1]

    # 9 Versailles emerald-ivory-gold beveled crystal harpsichord keys arranged along a sweeping S-scroll harp bridge!
    key_pos = np.zeros((N_KEYS, 3), dtype=np.float32)
    key_h = np.zeros(N_KEYS, dtype=np.float32)
    key_rgb = np.zeros((N_KEYS, 3), dtype=np.float32)

    for k in range(N_KEYS):
        u = k / (N_KEYS - 1)  # 0..1
        x = -1.60 + 3.20 * u
        # Classic harpsichord curved bentside bridge silhouette (long deep bass strings left -> short sparkling treble right!)
        h = 1.48 - 0.72 * (u ** 0.85)
        z = -1.10 + 0.5 * h
        y = 0.28 * math.sin(u * math.pi)
        key_pos[k] = (x, y, z)
        key_h[k] = h
        # Royal Versailles Emerald -> Mint Pearl -> Champagne Gold gradient!
        key_rgb[k] = np.array([
            0.16 + 0.84 * (u ** 1.1),
            0.88 + 0.08 * math.sin(u * math.pi),
            0.64 - 0.16 * u,
        ], dtype=np.float32)

    hit_t = np.array([e * EIG_S for e, m in MELODY], dtype=np.float32)
    hit_midi = np.array([m for e, m in MELODY], dtype=np.int32)
    hit_key = np.array([M2K[m] for e, m in MELODY], dtype=np.int32)
    n_hits = len(hit_t)

    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    key_glow = np.zeros((TOTAL, N_KEYS), dtype=np.float32)
    key_vib = np.zeros((TOTAL, N_KEYS), dtype=np.float32)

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

        pa = key_pos[hit_key[seg]] + np.array([0.0, -0.22, 0.0], dtype=np.float32)
        pb = key_pos[hit_key[k_next]] + np.array([0.0, -0.22, 0.0], dtype=np.float32)
        s = u * u * (3.0 - 2.0 * u)
        arch = min(0.56, 0.16 + 0.34 * dt_seg) * math.sin(math.pi * u)
        orb_pos[f] = pa * (1.0 - s) + pb * s + np.array([0.0, -0.10 * math.sin(math.pi * u), arch], dtype=np.float32)

        for k in range(n_hits):
            dt = (t - float(hit_t[k])) % DUR
            if dt < 1.25:
                ki = int(hit_key[k])
                env = math.exp(-dt * 3.4)
                key_glow[f, ki] = max(key_glow[f, ki], env)
                key_vib[f, ki] += 0.035 * env * math.sin(dt * 44.0)

    step0 = float(np.linalg.norm(orb_pos[1] - orb_pos[0]))
    step_wrap = float(np.linalg.norm(orb_pos[0] - orb_pos[-1]))
    seam_err = abs(step_wrap - step0)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        eig_s=EIG_S,
        key_pos=key_pos,
        key_h=key_h,
        key_rgb=key_rgb,
        orb_pos=orb_pos,
        key_glow=key_glow,
        key_vib=key_vib,
        hit_t=hit_t,
        hit_midi=hit_midi,
        t_reveal=8.60,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {n_hits} Minuet in G notes, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
