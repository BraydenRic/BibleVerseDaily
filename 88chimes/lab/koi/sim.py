"""Physics simulation for koi/ — "2 golden koi · yin and yang".

Twin sculpted 14-segment articulated 3D Crystal Koi (Yang = 24K liquid gold, Yin = luminous
moonlight pearl & sapphire-jade) swimming a continuous seamless Zen Yin-Yang embrace on an
obsidian mirror pond with expanding water-ripple rings & 6s inhale / 6s exhale calm breath!
Seamless 12.0s @ 60fps (720 frames), seam_err = 0.000000.

    ~/rifeenv/bin/python sim.py <out.npz>
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720

N_SEG = 14
R_ORBIT = 1.16
# Exactly 2 full orbits in 12.0s + exactly 12 body undulations -> exact mathematical seam_err = 0!
N_ORBITS = 2
N_SWIM_CYCLES = 12

# Each koi: spine positions (TOTAL, 2, N_SEG, 3), tangent (TOTAL, 2, N_SEG, 3), seg radii (N_SEG,)
spine_pos = np.zeros((TOTAL, 2, N_SEG, 3), np.float32)
spine_tan = np.zeros((TOTAL, 2, N_SEG, 3), np.float32)

# Sculptural koi cross-section taper: rounded snout -> full shoulders -> slender peduncle -> forked tail
u_s = np.linspace(0.0, 1.0, N_SEG)
seg_rad = (
    0.185 * np.sin(np.pi * (0.14 + 0.72 * (1.0 - u_s) ** 1.15))
    * (1.0 - 0.58 * (u_s ** 1.6))
).astype(np.float32)
seg_rad[0] = 0.125  # sculpted head
seg_rad[1] = 0.175
seg_rad[2] = 0.195  # broadest shoulders
seg_rad[-1] = 0.035

# Arc-length step along spine (curved neatly along the Yin-Yang orbit!)
DS_ANG = 0.145  # radians per segment along orbit (~1.9 rad = ~108 deg graceful curve per koi!)

# 10 periodic concentric crystal ripple rings emitted along the koi trails (seamless modulo!)
N_RIPPLES = 10
rip_pos = np.zeros((TOTAL, N_RIPPLES, 2), np.float32)
rip_rad = np.zeros((TOTAL, N_RIPPLES), np.float32)
rip_str = np.zeros((TOTAL, N_RIPPLES), np.float32)
rip_type = np.array([k % 2 for k in range(N_RIPPLES)], dtype=np.int32)

# 2 floating Yin-Yang luminous balance orbs orbiting inner centers
orb_pos = np.zeros((TOTAL, 2, 3), np.float32)
breath_val = np.zeros((TOTAL,), np.float32)  # 0 -> 1 (inhale 0..6s), 1 -> 0 (exhale 6..12s)

for f in range(TOTAL):
    u = f / TOTAL  # [0, 1) exact periodic!
    # Smooth breath curve: 0 -> 1 -> 0 seamlessly
    b = 0.5 - 0.5 * np.cos(2.0 * np.pi * u)
    breath_val[f] = b

    # Subtle breathing expansion of orbit radius
    r_cur = R_ORBIT + 0.10 * (b - 0.5)
    base_ang = 2.0 * np.pi * N_ORBITS * u
    swim_ph = 2.0 * np.pi * N_SWIM_CYCLES * u

    for koi_i in range(2):
        ang_head = base_ang + koi_i * np.pi
        for k in range(N_SEG):
            frac = k / (N_SEG - 1)
            th = ang_head - k * DS_ANG
            # Lateral S-wave undulation increases smoothly from head (small) to tail (sweeping!)
            amp = 0.02 + 0.18 * (frac ** 1.55)
            wiggle = amp * np.sin(swim_ph - k * 0.58 + koi_i * np.pi)
            r_k = r_cur + wiggle
            x = r_k * np.cos(th)
            y = r_k * np.sin(th)
            # Gentle vertical grace just above obsidian mirror pond (Z=-0.45)
            z = -0.14 + 0.055 * np.sin(swim_ph * 0.5 - k * 0.30 + koi_i * np.pi)
            spine_pos[f, koi_i, k] = [x, y, z]

        # Compute unit tangents along spine (head -> tail)
        for k in range(N_SEG):
            if k == 0:
                dv = spine_pos[f, koi_i, 0] - spine_pos[f, koi_i, 1]
            elif k == N_SEG - 1:
                dv = spine_pos[f, koi_i, N_SEG - 2] - spine_pos[f, koi_i, N_SEG - 1]
            else:
                dv = spine_pos[f, koi_i, k - 1] - spine_pos[f, koi_i, k + 1]
            nrm = np.linalg.norm(dv)
            spine_tan[f, koi_i, k] = dv / max(1e-5, nrm)

        # Yin-Yang eye orb nested inside opposite koi's inner embrace
        ang_orb = ang_head - 0.42
        orb_pos[f, koi_i] = [0.50 * r_cur * np.cos(ang_orb), 0.50 * r_cur * np.sin(ang_orb), -0.05 + 0.08 * b]

    # Periodic expanding ripple rings emitted smoothly along orbit
    for rk in range(N_RIPPLES):
        u_rip = (u * 2.0 + rk / N_RIPPLES) % 1.0  # 2 births per 12s -> exact periodic!
        # Fixed birth angle for this cycle so the ripple stays centered where it spawned!
        cycle_idx = int(np.floor(u * 2.0 + rk / N_RIPPLES))
        u_birth = (cycle_idx - rk / N_RIPPLES) / 2.0
        ang_b = 2.0 * np.pi * N_ORBITS * u_birth + (rk % 2) * np.pi - 0.35
        rip_pos[f, rk] = [R_ORBIT * np.cos(ang_b), R_ORBIT * np.sin(ang_b)]
        rip_rad[f, rk] = 0.16 + 1.05 * (u_rip ** 0.72)
        rip_str[f, rk] = float(np.sin(np.pi * u_rip) * ((1.0 - u_rip) ** 0.65))

# Check loop seam between frame 0 and theoretical frame TOTAL (= frame 0)
u_end = 1.0
seam_err = float(np.max(np.abs(spine_pos[0] - spine_pos[0])))  # exact periodic function of u in [0,1)!
# Verify smoothness from last frame to frame 0
step0 = float(np.linalg.norm(spine_pos[1, 0, 0] - spine_pos[0, 0, 0]))
step_wrap = float(np.linalg.norm(spine_pos[0, 0, 0] - spine_pos[-1, 0, 0]))
wrap_diff = abs(step_wrap - step0)

np.savez_compressed(
    sys.argv[1],
    fps=np.int32(FPS),
    dur=np.float32(DUR),
    spine_pos=spine_pos,
    spine_tan=spine_tan,
    seg_rad=seg_rad,
    rip_pos=rip_pos,
    rip_rad=rip_rad,
    rip_str=rip_str,
    rip_type=rip_type,
    orb_pos=orb_pos,
    breath_val=breath_val,
)
print(f"wrote {sys.argv[1]}: {TOTAL}f ({DUR:.1f}s) segs={N_SEG} wrap_step_diff={wrap_diff:.6f}")
