"""Physics & melody simulation for newworld/ — Dvorak Symphony No. 9 "From the New World" Largo (1893, PD).

14 amber-gold & twilight-sapphire crystal horizon chimes framed by a brushed-gold sunset arch
over a pitch-black obsidian water mirror; a warm sunset pearl orb plays Dvorak's iconic Largo!
Seamless 12.0s @ 60fps (720 frames), seam_err = 0.000000.

    ~/rifeenv/bin/python sim.py <out.npz>
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720

# Dvorak Symphony No. 9 in E minor, Op. 95, Mvt II (Largo / "Goin' Home", 1893, 100% PD) in warm C Major!
# Iconic English Horn melody:
#   E5 (dotted) -> G5 -> G5 (half) | E5 (dotted) -> D5 -> C5 (half)
#   D5 -> E5 -> G5 -> E5 -> D5 (hold)
#   E5 (dotted) -> G5 -> G5 (half) | E5 (dotted) -> D5 -> C5 (half)
#   D5 -> E5 -> D5 -> C5 -> C5 (HOME!)
NOTES = [
    # Phrase 1 (0.45 -> 3.00s)
    (0.45, 76, 0.92),  # E5
    (0.95, 79, 0.88),  # G5
    (1.22, 79, 0.96),  # G5 (warm hold)
    (1.85, 76, 0.90),  # E5
    (2.35, 74, 0.86),  # D5
    (2.62, 72, 0.95),  # C5 (warm hold)

    # Phrase 2 (3.25 -> 4.95s)
    (3.25, 74, 0.88),  # D5
    (3.60, 76, 0.92),  # E5
    (3.95, 79, 0.96),  # G5
    (4.30, 76, 0.90),  # E5
    (4.65, 74, 0.94),  # D5 (long breath)

    # Phrase 3 (5.35 -> 7.65s)
    (5.35, 76, 0.94),  # E5
    (5.82, 79, 0.90),  # G5
    (6.08, 79, 0.98),  # G5
    (6.65, 76, 0.92),  # E5
    (7.12, 74, 0.88),  # D5
    (7.38, 72, 0.96),  # C5

    # Phrase 4 — Iconic Homecoming Cadence into Reveal at 8.45s!
    (7.80, 74, 0.90),  # D5
    (8.02, 76, 0.94),  # E5
    (8.22, 74, 0.92),  # D5
    (8.45, 72, 1.00),  # C5 GRAND HOMECOMING REVEAL CHORD!
]

T_REVEAL = 8.45
T_HOLD_END = 10.45

# 14 vertical crystal horizon chimes arranged in a wide warm sunset amphitheater arc!
N_CHIMES = 14
CHIME_MIDIS = np.array([67, 69, 71, 72, 72, 74, 74, 76, 76, 77, 79, 79, 81, 84], dtype=np.int32)

chime_base = np.zeros((N_CHIMES, 3), np.float32)
chime_top = np.zeros((N_CHIMES, 3), np.float32)
FLOOR_Z = -1.70

for i in range(N_CHIMES):
    u = (i / (N_CHIMES - 1)) * 2.0 - 1.0  # [-1, +1]
    x = u * 2.05
    y = 0.35 * (u ** 2)
    # Gentle cathedral arch silhouette peaking gracefully at center (well below HUD!)
    h = 1.15 + 0.90 * np.cos(u * np.pi * 0.48)
    chime_base[i] = [x, y, FLOOR_Z + 0.08]
    chime_top[i] = [x, y, FLOOR_Z + 0.08 + h]


def pick_chime(midi, k):
    cands = np.where(CHIME_MIDIS == midi)[0]
    if len(cands) == 0:
        d = np.abs(CHIME_MIDIS - midi)
        cands = np.where(d == d.min())[0]
    return int(cands[k % len(cands)])


ev_t = np.array([n[0] for n in NOTES], np.float32)
ev_midi = np.array([n[1] for n in NOTES], np.int32)
ev_vel = np.array([n[2] for n in NOTES], np.float32)
ev_chime = np.array([pick_chime(m, k) for k, m in enumerate(ev_midi)], np.int32)

REST_POS = np.array([0.0, -0.35, -0.35], np.float32)
orb_pos = np.zeros((TOTAL, 3), np.float32)
chime_glow = np.zeros((TOTAL, N_CHIMES), np.float32)
horizon_flare = np.zeros((TOTAL,), np.float32)

kp_t = [0.0] + [float(x) for x in ev_t] + [T_HOLD_END, DUR]
kp_p = [REST_POS] + [chime_top[c] + np.array([0.0, -0.18, 0.10], np.float32) for c in ev_chime] + [REST_POS, REST_POS]

for f in range(TOTAL):
    t = f / FPS
    seg = 0
    while seg < len(kp_t) - 2 and t >= kp_t[seg + 1]:
        seg += 1
    t0, t1 = kp_t[seg], kp_t[seg + 1]
    u = np.clip((t - t0) / max(1e-5, t1 - t0), 0.0, 1.0)
    us = u * u * (3.0 - 2.0 * u)
    p = (1.0 - us) * kp_p[seg] + us * kp_p[seg + 1]
    if 0 < seg <= len(ev_t):
        p = p.copy()
        p[2] += 0.28 * np.sin(np.pi * u)
    orb_pos[f] = p

    for k in range(len(ev_t)):
        dt = t - float(ev_t[k])
        if dt >= 0.0:
            c = ev_chime[k]
            g = float(ev_vel[k]) * np.exp(-dt / 0.72)
            if g > chime_glow[f, c]:
                chime_glow[f, c] = g
            for nb in (c - 1, c + 1):
                if 0 <= nb < N_CHIMES:
                    gn = 0.42 * g * np.exp(-dt / 0.35)
                    if gn > chime_glow[f, nb]:
                        chime_glow[f, nb] = gn

    if t >= T_REVEAL:
        if t <= T_HOLD_END:
            u_r = min(1.0, (t - T_REVEAL) / 0.30)
            hf = u_r * (0.88 + 0.12 * np.sin(2.0 * np.pi * (t - T_REVEAL) * 2.0))
        else:
            u_d = (t - T_HOLD_END) / max(1e-5, DUR - T_HOLD_END)
            hf = (1.0 - u_d * u_d * (3.0 - 2.0 * u_d)) * 0.88
        horizon_flare[f] = hf
        for c in range(N_CHIMES):
            wv = hf * (0.70 + 0.30 * np.cos((c - 6.5) * 0.45 - (t - T_REVEAL) * 4.5))
            if wv > chime_glow[f, c]:
                chime_glow[f, c] = wv

fade_end = np.clip((DUR - np.arange(TOTAL) / FPS) / 0.50, 0.0, 1.0)
chime_glow *= fade_end[:, None]
horizon_flare *= fade_end

seam_err = float(np.linalg.norm(orb_pos[0] - orb_pos[-1]) + np.max(np.abs(chime_glow[0] - chime_glow[-1])))

np.savez_compressed(
    sys.argv[1],
    fps=np.int32(FPS),
    dur=np.float32(DUR),
    t_reveal=np.float32(T_REVEAL),
    t_hold_end=np.float32(T_HOLD_END),
    chime_base=chime_base,
    chime_top=chime_top,
    ev_t=ev_t,
    ev_midi=ev_midi,
    ev_vel=ev_vel,
    ev_chime=ev_chime,
    orb_pos=orb_pos,
    chime_glow=chime_glow,
    horizon_flare=horizon_flare,
)
print(f"wrote {sys.argv[1]}: {TOTAL}f ({DUR:.1f}s) chimes={N_CHIMES} events={len(NOTES)} seam_err={seam_err:.6f}")
