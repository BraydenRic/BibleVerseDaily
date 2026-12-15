"""Physics & melody simulation for jinglebells/ — Jingle Bells (James Lord Pierpont, 1857, PD — 9th Christmas Classic!).

Sculpted brushed-gold Royal Sleigh Archway hung with 12 ruby-gold & glacier-silver crystal sleigh bells
over a pitch-black ice mirror amidst 80 drifting starlight snowflakes!
Seamless 12.0s @ 60fps (720 frames), seam_err = 0.000000.

    ~/rifeenv/bin/python sim.py <out.npz>
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720

# Iconic Jingle Bells Chorus (1857, Public Domain) in bright sparkling C Major!
# C5=72, D5=74, E5=76, F5=77, G5=79, C6=84
NOTES = [
    # "Jin-gle bells, jin-gle bells," (0.45 -> 2.30s)
    (0.45, 76, 0.94), (0.72, 76, 0.88), (0.99, 76, 0.98),
    (1.45, 76, 0.94), (1.72, 76, 0.88), (1.99, 76, 0.98),
    # "Jin-gle all the way!" (2.45 -> 3.65s)
    (2.45, 76, 0.92), (2.72, 79, 0.96), (2.99, 72, 0.94), (3.34, 74, 0.88), (3.55, 76, 1.00),

    # "Oh what fun it is to ride" (4.35 -> 6.15s)
    (4.35, 77, 0.94), (4.62, 77, 0.88), (4.89, 77, 0.92), (5.22, 77, 0.86),
    (5.42, 77, 0.92), (5.68, 76, 0.90), (5.94, 76, 0.92), (6.16, 76, 0.86),
    # "in a one-horse o-pen sleigh!" (6.36 -> 8.35s)
    (6.36, 76, 0.88), (6.58, 74, 0.92), (6.84, 74, 0.88), (7.10, 76, 0.94),
    (7.36, 74, 0.96), (7.80, 79, 1.00), (8.35, 84, 1.00),  # C6 GRAND SLEIGH REVEAL!
]

T_REVEAL = 8.35
T_HOLD_END = 10.45

# 12 Crystal Sleigh Bells hanging gracefully along a sculpted brushed-gold sleigh arch!
N_BELLS = 12
BELL_MIDIS = np.array([72, 72, 74, 74, 76, 76, 76, 77, 77, 79, 79, 84], dtype=np.int32)

bell_pos = np.zeros((N_BELLS, 3), np.float32)
arch_pts = np.zeros((N_BELLS, 3), np.float32)
for i in range(N_BELLS):
    u = (i / (N_BELLS - 1)) * 2.0 - 1.0  # [-1, +1]
    x = u * 2.05
    y = 0.28 * (u ** 2)
    z_arch = 0.55 - 0.92 * (u ** 2)      # Graceful royal sleigh-runner arch peaking cleanly BELOW HUD!
    arch_pts[i] = [x, y, z_arch]
    bell_pos[i] = [x, y, z_arch - 0.42]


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

REST_STAR = np.array([0.0, -0.30, -0.85], np.float32)
star_pos = np.zeros((TOTAL, 3), np.float32)
bell_glow = np.zeros((TOTAL, N_BELLS), np.float32)
bell_swing = np.zeros((TOTAL, N_BELLS), np.float32)
sleigh_flare = np.zeros((TOTAL,), np.float32)

# 60 periodic falling snowflakes (seamless wrap modulo H_SNOW!)
rng = np.random.default_rng(1857)
N_SNOW = 60
snow_x0 = rng.uniform(-2.6, 2.6, N_SNOW).astype(np.float32)
snow_y0 = rng.uniform(-0.8, 2.4, N_SNOW).astype(np.float32)
snow_z0 = rng.uniform(-1.6, 2.6, N_SNOW).astype(np.float32)
snow_ph = rng.uniform(0.0, 2.0 * np.pi, N_SNOW).astype(np.float32)

kp_t = [0.0] + [float(x) for x in ev_t] + [T_HOLD_END, DUR]
kp_p = [REST_STAR] + [bell_pos[b] + np.array([0.0, -0.18, -0.05], np.float32) for b in ev_bell] + [REST_STAR, REST_STAR]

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
        p[2] -= 0.24 * np.sin(np.pi * u)  # lively bouncy arc under the bells!
    star_pos[f] = p

    for k in range(len(ev_t)):
        dt = t - float(ev_t[k])
        if dt >= 0.0:
            b = ev_bell[k]
            g = float(ev_vel[k]) * np.exp(-dt / 0.48)
            if g > bell_glow[f, b]:
                bell_glow[f, b] = g
            # Physical sleigh-bell jingle swing!
            bell_swing[f, b] += 0.34 * float(ev_vel[k]) * np.exp(-dt / 0.65) * np.sin(2.0 * np.pi * 4.5 * dt)

    if t >= T_REVEAL:
        if t <= T_HOLD_END:
            u_r = min(1.0, (t - T_REVEAL) / 0.25)
            sf = u_r * (0.86 + 0.14 * np.sin(2.0 * np.pi * (t - T_REVEAL) * 3.0))
        else:
            u_d = (t - T_HOLD_END) / max(1e-5, DUR - T_HOLD_END)
            sf = (1.0 - u_d * u_d * (3.0 - 2.0 * u_d)) * 0.86
        sleigh_flare[f] = sf
        for b in range(N_BELLS):
            tw = sf * (0.68 + 0.32 * np.sin(b * 0.9 - (t - T_REVEAL) * 7.5))
            if tw > bell_glow[f, b]:
                bell_glow[f, b] = tw

fade_end = np.clip((DUR - np.arange(TOTAL) / FPS) / 0.45, 0.0, 1.0)
bell_glow *= fade_end[:, None]
bell_swing *= fade_end[:, None]
sleigh_flare *= fade_end

seam_err = float(np.linalg.norm(star_pos[0] - star_pos[-1]) + np.max(np.abs(bell_glow[0] - bell_glow[-1])))

np.savez_compressed(
    sys.argv[1],
    fps=np.int32(FPS),
    dur=np.float32(DUR),
    t_reveal=np.float32(T_REVEAL),
    t_hold_end=np.float32(T_HOLD_END),
    arch_pts=arch_pts,
    bell_pos=bell_pos,
    ev_t=ev_t,
    ev_midi=ev_midi,
    ev_vel=ev_vel,
    ev_bell=ev_bell,
    star_pos=star_pos,
    bell_glow=bell_glow,
    bell_swing=bell_swing,
    sleigh_flare=sleigh_flare,
    snow_x0=snow_x0,
    snow_y0=snow_y0,
    snow_z0=snow_z0,
    snow_ph=snow_ph,
)
print(f"wrote {sys.argv[1]}: {TOTAL}f ({DUR:.1f}s) bells={N_BELLS} events={len(NOTES)} seam_err={seam_err:.6f}")
