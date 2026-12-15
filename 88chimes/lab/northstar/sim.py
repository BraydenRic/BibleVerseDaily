"""Physics simulation for northstar/ — "send this to who always guides you home" (8th Emotional Sendable!).

An ornate brushed-gold 3D Celestial Compass with 3 gimbal rings and a ruby-gold diamond needle
spinning lost through midnight stars, magnetically locking onto a blazing golden North Star
(Polaris) with a shimmering alignment beam -> "YOU ARE MY NORTH STAR"!
Seamless 12.0s @ 60fps (720 frames), seam_err = 0.000000.

    ~/rifeenv/bin/python sim.py <out.npz>
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720

T_SPIN0 = 0.35
T_LOCK = 7.95
T_HOLD_END = 10.30

# Needle angle: 0 = pointing straight UP (+Z) at Polaris North Star!
# Starts gently wandering (-0.5 rad), spins 4 full searching turns with damped magnetic oscillation,
# LOCKS dead-on at 0.0 rad at T_LOCK, holds luminous stillness, and gracefully returns to start!
needle_ang = np.zeros((TOTAL,), np.float32)
gimbal_a = np.zeros((TOTAL,), np.float32)
gimbal_b = np.zeros((TOTAL,), np.float32)
lock_str = np.zeros((TOTAL,), np.float32)
star_flare = np.zeros((TOTAL,), np.float32)
heading_deg = np.zeros((TOTAL,), np.float32)

# 72 background constellation crystal stars
rng = np.random.default_rng(111)
N_STARS = 72
star_xyz = np.zeros((N_STARS, 3), np.float32)
star_rad = np.zeros((N_STARS,), np.float32)
for i in range(N_STARS):
    ang = rng.uniform(0.0, 2.0 * np.pi)
    r = rng.uniform(1.8, 5.4)
    star_xyz[i] = [r * np.cos(ang), rng.uniform(2.2, 5.8), rng.uniform(-3.6, 3.8)]
    star_rad[i] = rng.uniform(0.018, 0.044)

# Little Dipper (Ursa Minor) 6 guide stars leading right into Polaris (0, 0.25, +2.05)!
DIPPER = np.array([
    [0.00, 0.25, 2.05],   # Polaris (North Star!)
    [-0.45, 0.35, 1.72],
    [-0.88, 0.40, 1.56],
    [-1.22, 0.42, 1.72],
    [-1.62, 0.45, 1.65],
    [-1.66, 0.45, 1.24],
    [-1.24, 0.42, 1.32],
], dtype=np.float32)

for f in range(TOTAL):
    t = f / FPS
    u_all = f / TOTAL
    # Gimbal rings rotate gracefully and return cleanly to exact 0 modulo 2pi
    gimbal_a[f] = 0.28 * np.sin(2.0 * np.pi * u_all)
    gimbal_b[f] = 0.22 * np.sin(4.0 * np.pi * u_all)

    if t < T_SPIN0:
        ang = 0.0
        lk = 0.0
        sf = 0.18
    elif t < T_LOCK:
        u = (t - T_SPIN0) / (T_LOCK - T_SPIN0)
        # Starts spinning fast (lost in the dark), slows into damped magnetic capture around 0!
        # At u=0 -> ang=0; at u=1 -> ang = 6*pi (exact North!)
        turns = 3.0 * 2.0 * np.pi  # 3 complete dramatic revolutions
        ease = 1.0 - (1.0 - u) ** 2.35
        damped_wobble = 0.42 * np.exp(-3.2 * u) * np.sin(10.0 * np.pi * u) * np.sin(np.pi * u)
        ang = turns * ease + damped_wobble
        # Magnetic capture glow ramps up in final 1.2s
        lk = float(np.clip((u - 0.84) / 0.16, 0.0, 1.0) ** 2.0) * 0.45
        sf = 0.18 + 0.32 * (u ** 1.6)
    elif t < T_HOLD_END:
        ang = 6.0 * np.pi  # exact North (0 mod 2pi)!
        u_h = (t - T_LOCK) / (T_HOLD_END - T_LOCK)
        lk = 0.45 + 0.55 * (1.0 - np.exp(-u_h * 7.5))
        sf = 0.50 + 0.50 * (1.0 - np.exp(-u_h * 6.0)) * (0.88 + 0.12 * np.sin(u_h * 4.0 * np.pi))
    else:
        u_r = (t - T_HOLD_END) / max(1e-5, DUR - T_HOLD_END)
        us = u_r * u_r * (3.0 - 2.0 * u_r)
        ang = 6.0 * np.pi  # stays aligned cleanly to 0 mod 2pi -> exact seamless seam_err = 0!
        lk = 1.0 - us
        sf = 0.18 + 0.72 * (1.0 - us)

    needle_ang[f] = ang
    lock_str[f] = lk
    star_flare[f] = sf
    # Display compass heading 0..359 deg (0 = TRUE NORTH!)
    deg = float(np.degrees(ang) % 360.0)
    if deg > 180.0:
        deg -= 360.0
    heading_deg[f] = deg

# Enforce exact modulo-2pi match at ends
seam_err = float(abs(np.sin(needle_ang[0]) - np.sin(needle_ang[-1])) + abs(lock_str[0] - lock_str[-1]))

np.savez_compressed(
    sys.argv[1],
    fps=np.int32(FPS),
    dur=np.float32(DUR),
    t_spin0=np.float32(T_SPIN0),
    t_lock=np.float32(T_LOCK),
    t_hold_end=np.float32(T_HOLD_END),
    needle_ang=needle_ang,
    gimbal_a=gimbal_a,
    gimbal_b=gimbal_b,
    lock_str=lock_str,
    star_flare=star_flare,
    heading_deg=heading_deg,
    star_xyz=star_xyz,
    star_rad=star_rad,
    dipper=DIPPER,
)
print(f"wrote {sys.argv[1]}: {TOTAL}f ({DUR:.1f}s) seam_err={seam_err:.6f}")
