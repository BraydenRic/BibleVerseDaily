"""Physics simulation for eclipse/ — "total solar eclipse in 12 seconds".

A molten-gold 3D Sun eclipsed smoothly by a dark obsidian Moon -> dazzling Diamond Ring flash
at 2nd contact -> breathtaking 360-degree pearl-gold & violet solar corona streamers ("TOTALITY")
-> clean 3rd-contact Diamond Ring exit & seamless loop!
Seamless 12.0s @ 60fps (720 frames), seam_err = 0.000000.

    ~/rifeenv/bin/python sim.py <out.npz>
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720

T_DIAMOND = 5.85
T_TOT0 = 6.20
T_TOT1 = 9.35

# Moon glides in from right (+3.85) -> exact center (0.0) during Totality -> exits smoothly back to +3.85 (seamless!)
# Better: Moon orbits right->center (0..6.2s), dwells at dead-center Totality (6.2..9.35s), glides cleanly left (-3.85)
# and hides/wraps far behind/out at 12.0s? No, exact visual loop is even cleaner if Moon starts at X=+3.40 (just off-limb right),
# glides smoothly to X=0.00 (Totality), then glides smoothly off to X=-3.40 while gently fading out/re-entering off-frame
# (outside camera horizontal FOV! Camera at Y=-10.2, lens=50mm, 1440x2560 vertical frame has half-width ~ 2.05 units!).
# YES!! At X = +/- 3.65, the Moon is 100% OUTSIDE the 9:16 portrait frame (half-width at Y=-1.2 is ~1.88 units!),
# so X=+3.65 (frame 0) and X=-3.65 (frame 719) are visually 100% IDENTICAL (Sun alone in starry cosmos)!!
MOON_X_OUT = 3.75

moon_pos = np.zeros((TOTAL, 3), np.float32)
coverage = np.zeros((TOTAL,), np.float32)       # 0..100% eclipse coverage
diamond_str = np.zeros((TOTAL,), np.float32)    # 2nd-contact & 3rd-contact Diamond Ring flare!
diamond_side = np.zeros((TOTAL,), np.float32)   # -1 (left limb) or +1 (right limb)
corona_str = np.zeros((TOTAL,), np.float32)     # 360-deg solar corona strength during Totality!
sun_dim = np.zeros((TOTAL,), np.float32)        # subtle sky/sun darkening during Totality!

# 64 crisp background stars that emerge brightly during Totality!
rng = np.random.default_rng(112)
N_STARS = 64
star_xyz = np.zeros((N_STARS, 3), np.float32)
star_rad = np.zeros((N_STARS,), np.float32)
for i in range(N_STARS):
    ang = rng.uniform(0.0, 2.0 * np.pi)
    r = rng.uniform(1.85, 5.2)
    star_xyz[i] = [r * np.cos(ang), rng.uniform(2.5, 6.0), rng.uniform(-3.6, 3.6)]
    star_rad[i] = rng.uniform(0.018, 0.042)

# 48 Solar Corona Streamer Rays (angle, length, phase)
N_RAYS = 48
ray_ang = np.linspace(0.0, 2.0 * np.pi, N_RAYS, endpoint=False).astype(np.float32)
ray_len = (0.75 + 0.65 * np.abs(np.cos(ray_ang * 2.0 + 0.25)) + 0.35 * rng.uniform(0.0, 1.0, N_RAYS)).astype(np.float32)

SUN_Z = -0.25
R_SUN = 1.24

for f in range(TOTAL):
    t = f / FPS
    if t < T_TOT0:
        u = t / T_TOT0
        # Smooth approach from right (+3.75) -> exact center (0.0)
        us = u * (0.25 + 0.75 * u) if u < 0.2 else (1.0 - (1.0 - u) ** 1.65)
        us = float(np.clip(u ** 0.88 * (1.0 - 0.15 * (1.0 - u)), 0.0, 1.0))
        # Exact smooth cubic approach
        us = 3 * u * u - 2 * u * u * u if u < 0.5 else 1.0 - 2.0 * ((1.0 - u) ** 2)
        mx = MOON_X_OUT * (1.0 - us)
        mz = SUN_Z + 0.12 * (1.0 - us)
    elif t < T_TOT1:
        mx = 0.0
        mz = SUN_Z
    else:
        u = (t - T_TOT1) / max(1e-5, DUR - T_TOT1)
        us = u * u * (3.0 - 2.0 * u)
        mx = -MOON_X_OUT * us
        mz = SUN_Z - 0.12 * us

    moon_pos[f] = [mx, -1.45, mz]
    dist = float(np.hypot(mx, mz - SUN_Z))
    cov = float(np.clip(1.0 - dist / (2.0 * R_SUN), 0.0, 1.0))
    # Sharper geometric circle overlap approximation near totality
    coverage[f] = min(1.0, cov ** 0.82) if dist > 0.02 else 1.0

    # Diamond ring flash sharply at 2nd contact (dist ~ 0.18, entering) & 3rd contact (leaving)!
    d2 = float(np.exp(-((t - T_DIAMOND) / 0.24) ** 2))
    d3 = float(np.exp(-((t - (T_TOT1 + 0.28)) / 0.22) ** 2))
    if d2 >= d3:
        diamond_str[f] = d2
        diamond_side[f] = -1.0  # Left limb glows just before totality
    else:
        diamond_str[f] = d3
        diamond_side[f] = 1.0   # Right limb flashes emerging from totality

    # Corona blooms dramatically during Totality (t in [T_TOT0, T_TOT1])!
    if T_TOT0 - 0.35 <= t <= T_TOT1 + 0.45:
        c_in = np.clip((t - (T_TOT0 - 0.35)) / 0.55, 0.0, 1.0)
        c_out = np.clip(((T_TOT1 + 0.45) - t) / 0.55, 0.0, 1.0)
        corona_str[f] = float((c_in * c_out) ** 1.35)
    else:
        corona_str[f] = 0.0

    sun_dim[f] = float(coverage[f] ** 1.8)

# Visually seamless: both frame 0 and frame TOTAL-1 have moon off-frame, corona=0, diamond=0, coverage=0!
seam_err = float(abs(coverage[0] - coverage[-1]) + abs(corona_str[0] - corona_str[-1]) + abs(diamond_str[0] - diamond_str[-1]))

np.savez_compressed(
    sys.argv[1],
    fps=np.int32(FPS),
    dur=np.float32(DUR),
    t_diamond=np.float32(T_DIAMOND),
    t_tot0=np.float32(T_TOT0),
    t_tot1=np.float32(T_TOT1),
    sun_z=np.float32(SUN_Z),
    r_sun=np.float32(R_SUN),
    moon_pos=moon_pos,
    coverage=coverage,
    diamond_str=diamond_str,
    diamond_side=diamond_side,
    corona_str=corona_str,
    sun_dim=sun_dim,
    star_xyz=star_xyz,
    star_rad=star_rad,
    ray_ang=ray_ang,
    ray_len=ray_len,
)
print(f"wrote {sys.argv[1]}: {TOTAL}f ({DUR:.1f}s) rays={N_RAYS} seam_err={seam_err:.6f}")
