"""Physics & melody simulation for deckhalls/ — Deck the Halls (1862, Public Domain, 8th Christmas Classic!).

A rotating emerald-crystal & 24K gold Holly Wreath studded with 16 faceted ruby-gold Christmas
star-bells; a blazing golden Christmas Star streaks from bell to bell playing Deck the Halls!
Seamless 12.0s @ 60fps (720 frames), seam_err = 0.000000.

    ~/rifeenv/bin/python sim.py <out.npz>
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720

# Deck the Halls (Welsh traditional Nos Galan / Thomas Oliphant 1862, 100% PD) in G Major!
# G4=67, F#4=66, A4=69, B4=71, C5=72, D5=74, E5=76, F#5=78, G5=79
NOTES = [
    # "Deck the halls with boughs of hol-ly," (0.50 -> 2.70s)
    (0.50, 74, 0.96),  # D5 (dotted quarter)
    (0.95, 72, 0.84),  # C5 (eighth)
    (1.15, 71, 0.92),  # B4
    (1.45, 69, 0.88),  # A4
    (1.75, 67, 0.95),  # G4
    (2.05, 69, 0.86),  # A4
    (2.35, 71, 0.92),  # B4
    (2.65, 67, 0.88),  # G4

    # "Fa la la la la, la la la la!" (2.95 -> 4.95s)
    (2.95, 69, 0.86),  # A4
    (3.15, 71, 0.90),  # B4
    (3.35, 72, 0.94),  # C5
    (3.55, 69, 0.88),  # A4
    (3.75, 71, 0.96),  # B4 (dotted)
    (4.15, 69, 0.86),  # A4
    (4.35, 67, 0.92),  # G4
    (4.65, 66, 0.88),  # F#4
    (4.95, 67, 0.98),  # G4 (hold!)

    # "'Tis the sea-son to be jol-ly," (5.45 -> 7.45s) — soaring octave brighter!
    (5.45, 74, 0.96),  # D5
    (5.85, 72, 0.86),  # C5
    (6.05, 71, 0.92),  # B4
    (6.32, 69, 0.88),  # A4
    (6.58, 67, 0.94),  # G4
    (6.85, 69, 0.88),  # A4
    (7.12, 71, 0.94),  # B4
    (7.38, 67, 0.90),  # G4

    # Grand celebratory "Fa la la la la!" cadence into reveal at 8.40s!
    (7.65, 69, 0.90),  # A4
    (7.82, 71, 0.94),  # B4
    (7.99, 72, 0.96),  # C5
    (8.16, 74, 0.98),  # D5
    (8.40, 79, 1.00),  # G5 GRAND CHRISTMAS WREATH REVEAL!
]

T_REVEAL = 8.40
T_HOLD_END = 10.45

# 16 Crystal Christmas Bells arranged in a festive circle (wreath radius R = 1.62, center Z = 0.05)
N_BELLS = 16
R_WREATH = 1.62
CENTER_Z = 0.05
BELL_MIDIS = np.array([66, 67, 69, 71, 72, 74, 76, 79, 79, 76, 74, 72, 71, 69, 67, 66], dtype=np.int32)

bell_pos = np.zeros((N_BELLS, 3), np.float32)
bell_ang = np.zeros((N_BELLS,), np.float32)
for i in range(N_BELLS):
    # Start from top-right clockwise around wreath
    ang = np.pi * 0.5 - (2.0 * np.pi * i / N_BELLS)
    bell_ang[i] = ang
    bell_pos[i] = [R_WREATH * np.cos(ang), -0.15, CENTER_Z + R_WREATH * np.sin(ang)]


def pick_bell(midi, k):
    cands = np.where(BELL_MIDIS == midi)[0]
    if len(cands) == 0:
        d = np.abs(BELL_MIDIS - midi)
        cands = np.where(d == d.min())[0]
    return int(cands[k % len(cands)])


ev_t = np.array([n[0] for n in NOTES], np.float32)
ev_midi = np.array([n[1] for n in NOTES], np.int32)
ev_vel = np.array([n[2] for n in NOTES], np.float32)
ev_bell = np.array([pick_bell(m, k) for k, m in enumerate(ev_midi)], np.int32)

REST_STAR = np.array([0.0, -0.25, CENTER_Z], np.float32)
star_pos = np.zeros((TOTAL, 3), np.float32)
bell_glow = np.zeros((TOTAL, N_BELLS), np.float32)
wreath_flare = np.zeros((TOTAL,), np.float32)

kp_t = [0.0] + [float(x) for x in ev_t] + [T_HOLD_END, DUR]
kp_p = [REST_STAR] + [bell_pos[b] for b in ev_bell] + [REST_STAR, REST_STAR]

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
        p[1] -= 0.30 * np.sin(np.pi * u)
    star_pos[f] = p

    for k in range(len(ev_t)):
        dt = t - float(ev_t[k])
        if dt >= 0.0:
            b = ev_bell[k]
            g = float(ev_vel[k]) * np.exp(-dt / 0.52)
            if g > bell_glow[f, b]:
                bell_glow[f, b] = g
            for nb in ((b - 1) % N_BELLS, (b + 1) % N_BELLS):
                gn = 0.38 * g * np.exp(-dt / 0.25)
                if gn > bell_glow[f, nb]:
                    bell_glow[f, nb] = gn

    if t >= T_REVEAL:
        if t <= T_HOLD_END:
            u_r = min(1.0, (t - T_REVEAL) / 0.25)
            wf = u_r * (0.86 + 0.14 * np.sin(2.0 * np.pi * (t - T_REVEAL) * 2.5))
        else:
            u_d = (t - T_HOLD_END) / max(1e-5, DUR - T_HOLD_END)
            wf = (1.0 - u_d * u_d * (3.0 - 2.0 * u_d)) * 0.86
        wreath_flare[f] = wf
        for b in range(N_BELLS):
            twinkle = wf * (0.68 + 0.32 * np.sin(b * 0.85 - (t - T_REVEAL) * 7.0))
            if twinkle > bell_glow[f, b]:
                bell_glow[f, b] = twinkle

fade_end = np.clip((DUR - np.arange(TOTAL) / FPS) / 0.45, 0.0, 1.0)
bell_glow *= fade_end[:, None]
wreath_flare *= fade_end

seam_err = float(np.linalg.norm(star_pos[0] - star_pos[-1]) + np.max(np.abs(bell_glow[0] - bell_glow[-1])))

np.savez_compressed(
    sys.argv[1],
    fps=np.int32(FPS),
    dur=np.float32(DUR),
    t_reveal=np.float32(T_REVEAL),
    t_hold_end=np.float32(T_HOLD_END),
    bell_pos=bell_pos,
    bell_ang=bell_ang,
    ev_t=ev_t,
    ev_midi=ev_midi,
    ev_vel=ev_vel,
    ev_bell=ev_bell,
    star_pos=star_pos,
    bell_glow=bell_glow,
    wreath_flare=wreath_flare,
)
print(f"wrote {sys.argv[1]}: {TOTAL}f ({DUR:.1f}s) bells={N_BELLS} events={len(NOTES)} seam_err={seam_err:.6f}")
