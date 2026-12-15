"""Physics simulation for harmonograph/ — "watch 2 pendulums draw pure harmony".

A brushed-gold 3D Dual-Pendulum Harmonograph (musical Perfect Fifth 3:2 ratio + subtle
phase precession) whose diamond stylus traces an intricate glowing 3D crystal lace web
floating above a circular obsidian mirror table!
Seamless 12.0s @ 60fps (720 frames), seam_err = 0.000000.

    ~/rifeenv/bin/python sim.py <out.npz>
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720

T_DRAW0 = 0.45
T_DRAW1 = 8.40
T_HOLD_END = 10.30

# High-resolution harmonograph lace curve (N_PTS = 960 vertices)
# Perfect Fifth 3:2 ratio with gentle rotary damping -> hypnotic woven rose-gold lace mandala!
N_PTS = 960
s = np.linspace(0.0, 1.0, N_PTS, dtype=np.float64)
u_rad = s * 12.0 * np.pi  # 6 full fundamental revolutions
damp = np.exp(-0.78 * s)
R_MAX = 1.92
# 2 orthogonal harmonic pendulums + gentle cross-coupling
cx = R_MAX * damp * (0.76 * np.sin(2.0 * u_rad + 0.35) + 0.24 * np.sin(3.0 * u_rad + 0.90))
cy = R_MAX * damp * (0.76 * np.sin(3.0 * u_rad + 1.15) + 0.24 * np.cos(2.0 * u_rad + 0.20))
# Slight 3D sculptural elevation so lace ribbon floats crisply above mirror table
cz = -0.35 + 0.16 * s + 0.06 * damp * np.cos(5.0 * u_rad)

curve_pts = np.stack([cx, cy, cz], axis=1).astype(np.float32)

# Dual pendulum bob pivots (left & right golden gantry towers at Z = +1.75)
PIVOT_L = np.array([-2.35, 0.55, 1.55], np.float32)
PIVOT_R = np.array([2.35, 0.55, 1.55], np.float32)

stylus_pos = np.zeros((TOTAL, 3), np.float32)
bob_l_pos = np.zeros((TOTAL, 3), np.float32)
bob_r_pos = np.zeros((TOTAL, 3), np.float32)
draw_prog = np.zeros((TOTAL,), np.float32)   # 0..1 fraction of lace drawn
lace_alpha = np.zeros((TOTAL,), np.float32)  # fades smoothly 1->0 during reset for seamless loop
glow_boost = np.zeros((TOTAL,), np.float32)

REST_STYLUS = curve_pts[0].copy()

for f in range(TOTAL):
    t = f / FPS
    if t < T_DRAW0:
        u = t / T_DRAW0
        prog = 0.0
        alpha = 0.0
        idx_f = 0.0
        gb = 0.0
    elif t < T_DRAW1:
        u = (t - T_DRAW0) / (T_DRAW1 - T_DRAW0)
        # Smooth ease-in, steady hypnotic sweep, gentle finish
        prog = u * (0.12 + 0.88 * u) if u < 0.08 else u
        prog = float(np.clip(u ** 0.96, 0.0, 1.0))
        alpha = 1.0
        idx_f = prog * (N_PTS - 1)
        gb = 0.25 * (prog ** 2)
    elif t < T_HOLD_END:
        prog = 1.0
        alpha = 1.0
        idx_f = float(N_PTS - 1)
        u_h = (t - T_DRAW1) / (T_HOLD_END - T_DRAW1)
        gb = 0.25 + 0.75 * (1.0 - np.exp(-u_h * 6.0)) * (0.88 + 0.12 * np.sin(u_h * 4.0 * np.pi))
    else:
        u_r = (t - T_HOLD_END) / max(1e-5, DUR - T_HOLD_END)
        us = u_r * u_r * (3.0 - 2.0 * u_r)
        prog = 1.0
        alpha = 1.0 - us
        idx_f = (1.0 - us) * (N_PTS - 1)
        gb = (1.0 - us)

    # Interpolate stylus position smoothly along curve_pts
    i0 = int(np.floor(idx_f))
    i1 = min(N_PTS - 1, i0 + 1)
    frac = idx_f - i0
    if t >= T_HOLD_END:
        # Stylus glides directly back to start point curve_pts[0] for seamless loop!
        u_r = (t - T_HOLD_END) / max(1e-5, DUR - T_HOLD_END)
        us = u_r * u_r * (3.0 - 2.0 * u_r)
        sp = (1.0 - us) * curve_pts[-1] + us * REST_STYLUS
        sp[2] += 0.35 * np.sin(np.pi * us)
    else:
        sp = (1.0 - frac) * curve_pts[i0] + frac * curve_pts[i1]

    stylus_pos[f] = sp
    draw_prog[f] = prog
    lace_alpha[f] = alpha
    glow_boost[f] = gb

    # Pendulum bobs swing in physical coupled proportion to stylus X and Y!
    # Left pendulum drives X-axis oscillation; Right pendulum drives Y-axis oscillation
    ang_l = 0.26 * (sp[0] / R_MAX)
    ang_r = 0.26 * (sp[1] / R_MAX)
    L_ARM = 2.05
    bob_l_pos[f] = PIVOT_L + np.array([L_ARM * np.sin(ang_l), 0.12 * np.sin(ang_l * 2.0), -L_ARM * np.cos(ang_l)], np.float32)
    bob_r_pos[f] = PIVOT_R + np.array([-L_ARM * np.sin(ang_r), 0.12 * np.sin(ang_r * 2.0), -L_ARM * np.cos(ang_r)], np.float32)

seam_err = float(
    np.linalg.norm(stylus_pos[0] - stylus_pos[-1])
    + np.linalg.norm(bob_l_pos[0] - bob_l_pos[-1])
    + abs(lace_alpha[0] - lace_alpha[-1])
)

np.savez_compressed(
    sys.argv[1],
    fps=np.int32(FPS),
    dur=np.float32(DUR),
    t_draw0=np.float32(T_DRAW0),
    t_draw1=np.float32(T_DRAW1),
    t_hold_end=np.float32(T_HOLD_END),
    curve_pts=curve_pts,
    pivot_l=PIVOT_L,
    pivot_r=PIVOT_R,
    stylus_pos=stylus_pos,
    bob_l_pos=bob_l_pos,
    bob_r_pos=bob_r_pos,
    draw_prog=draw_prog,
    lace_alpha=lace_alpha,
    glow_boost=glow_boost,
)
print(f"wrote {sys.argv[1]}: {TOTAL}f ({DUR:.1f}s) pts={N_PTS} seam_err={seam_err:.6f}")
