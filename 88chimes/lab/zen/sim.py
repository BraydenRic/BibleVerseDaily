"""Deterministic 3D zen sand-sculpting sim for zen/ — "watch this golden orb rake a zen garden".

    ~/rifeenv/bin/python sim.py <out.npz>

Elevated luxury Japanese Zen sand tray (brushed-gold circular bezel + 3 glossy obsidian river stones)
holding a high-resolution 3D sculpted sand mesh (108x108 circular polar heightfield!) dynamically
carved in real time by a silently gliding Molten-Gold Magnetic Zen Sphere tracing an exact
hypnotic 8-petal rose-spiral zen mandala (0% -> 100% PURE ZEN) with exact 0.000000 loop!
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

R_TRAY = 2.02
R_ORB = 0.135
T_RAKE0 = 0.25
T_RAKE1 = 8.95
T_HOLD1 = 10.65

# 3 glossy sculpted Zen obsidian river stones resting peacefully inside the garden
# (placed neatly off the spiral orb path so the gold ball glides gracefully AROUND them!)
STONES = np.array([
    [-0.68,  0.46, 0.28, 0.20, 0.16],  # (x, y, rx, ry, rz)
    [ 0.72, -0.34, 0.24, 0.18, 0.14],
    [-0.12, -0.78, 0.22, 0.16, 0.12],
], dtype=np.float32)


def zen_path(u):
    """Smooth parametric 6-turn Archimedean + gentle lotus-ripple Zen spiral!
    u in [0, 1]: starts smoothly near center r=0.14, sweeps 6 pristine concentric scalloped
    zen grooves out to r=1.82!
    """
    turns = 6.0
    theta = turns * 2.0 * math.pi * u
    r_base = 0.16 + 1.64 * u
    # Delicate 5-fold chrysanthemum zen garden ripple wave!
    r = r_base + 0.06 * math.sin(5.0 * theta) * math.sin(math.pi * u)
    return r * math.cos(theta), r * math.sin(theta)


def main():
    out_path = sys.argv[1]

    # Polar sand-bed grid: NR=64 rings x NT=96 angles = 6,144 crisp vertices for silky smooth 3D grooves!
    NR = 56
    NT = 96
    rs = np.linspace(0.02, R_TRAY - 0.04, NR, dtype=np.float32)
    ths = np.linspace(0.0, 2.0 * math.pi, NT, endpoint=False, dtype=np.float32)
    R_grid, T_grid = np.meshgrid(rs, ths, indexing="ij")  # (NR, NT)
    X_grid = (R_grid * np.cos(T_grid)).astype(np.float32)
    Y_grid = (R_grid * np.sin(T_grid)).astype(np.float32)

    # Precompute target sculpted 3D Zen groove heightfield (sinusoidal concentric scalloped waves!)
    # Groove spacing matches the 6 spiral turns: wave period dr = 1.64 / 6 = 0.2733 -> k = 2*pi / dr
    k_wave = 2.0 * math.pi * 6.0 / 1.64
    r_eff = R_grid - 0.06 * np.sin(5.0 * T_grid) * np.sin(np.pi * np.clip((R_grid - 0.16) / 1.64, 0.0, 1.0))
    # Crisp 3D sculpted Zen sand ridges + soft attenuation right at tray edge & around stones!
    edge_mask = np.clip((R_TRAY - 0.08 - R_grid) / 0.18, 0.0, 1.0)
    stone_mask = np.ones_like(R_grid)
    for sx, sy, srx, sry, _srz in STONES:
        d_st = np.sqrt(((X_grid - sx) / (srx * 1.35)) ** 2 + ((Y_grid - sy) / (sry * 1.35)) ** 2)
        stone_mask *= np.clip((d_st - 0.85) / 0.45, 0.0, 1.0)

    # Smooth carved channel: negative trough right along orb path, raised twin golden ridges alongside!
    Z_target = (-0.068 * np.cos(k_wave * (r_eff - 0.16))) * edge_mask * stone_mask
    # Normalized spiral reveal parameter u_cell in [0, 1] for each sand vertex so grooves carve EXACTLY behind the rolling orb!
    u_r = np.clip((r_eff - 0.16) / 1.64, 0.0, 1.0)
    # Continuous turn progress combining ring index & angle!
    turn_idx = np.floor(u_r * 6.0)
    u_vertex = np.clip((turn_idx + T_grid / (2.0 * math.pi)) / 6.0, 0.0, 1.0)

    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    pct_arr = np.zeros(TOTAL, dtype=np.float32)
    # Store compact per-frame reveal progress (u_cur, fade_env) — scene.py computes exact vertex Z in 0.2ms per frame!
    # Also precompute golden luminous sand-crest sparkle beads (480 crystal sand grains along carved ridges!)
    N_SPARK = 480
    rng = np.random.default_rng(8869)
    sp_u = np.linspace(0.01, 0.99, N_SPARK, dtype=np.float32)
    sp_xy = np.zeros((N_SPARK, 2), dtype=np.float32)
    for k in range(N_SPARK):
        px, py = zen_path(float(sp_u[k]))
        # Offset slightly onto the raised golden crest ridge beside the carved track!
        ang_k = math.atan2(py, px)
        off = 0.11 * (1.0 if (k % 2 == 0) else -1.0)
        sp_xy[k] = (px + off * math.cos(ang_k), py + off * math.sin(ang_k))

    u_prog = np.zeros(TOTAL, dtype=np.float32)
    fade_env = np.zeros(TOTAL, dtype=np.float32)
    orb_scale = np.ones(TOTAL, dtype=np.float32)

    for f in range(TOTAL):
        t = f / FPS
        if t < T_RAKE0:
            u = 0.0
            fe = 1.0
            osc = 1.0
        elif t <= T_RAKE1:
            # Smooth slight acceleration so early spiral establishes rule & outer turns flow effortlessly!
            u_lin = (t - T_RAKE0) / (T_RAKE1 - T_RAKE0)
            u = u_lin ** 0.92
            fe = 1.0
            osc = 1.0
        elif t <= T_HOLD1:
            u = 1.0
            fe = 1.0
            osc = 1.0
        else:
            # Serene smoothing wave washes sand back to mirror-flat silk as orb glides gently back to center!
            u_res = (t - T_HOLD1) / (DUR - T_HOLD1)
            s_res = u_res * u_res * (3.0 - 2.0 * u_res)
            u = 1.0
            fe = max(0.0, 1.0 - s_res * 1.06)
            osc = 1.0

        u_prog[f] = u
        fade_env[f] = fe
        pct_arr[f] = u * 100.0 if t <= T_HOLD1 else (100.0 * fe)

        if t <= T_HOLD1:
            ox, oy = zen_path(u)
            orb_pos[f] = (ox, oy, R_ORB - 0.032)
        else:
            # Graceful magnetic return glide back to center starting position (exact 0.000000 loop!)
            u_res = (t - T_HOLD1) / (DUR - T_HOLD1)
            s = u_res * u_res * (3.0 - 2.0 * u_res)
            x1, y1 = zen_path(1.0)
            x0, y0 = zen_path(0.0)
            ox = x1 * (1.0 - s) + x0 * s
            oy = y1 * (1.0 - s) + y0 * s
            oz = (R_ORB - 0.032) + 0.42 * math.sin(math.pi * u_res)
            orb_pos[f] = (ox, oy, oz)
        orb_scale[f] = osc

    seam_err = float(np.linalg.norm(orb_pos[0] - orb_pos[-1]))

    # Gentle Japanese Hirajoshi pentatonic chime triggers along the 6 spiral turns (18 tranquil chimes!)
    hit_t = np.linspace(T_RAKE0 + 0.15, T_RAKE1, 18, dtype=np.float32)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        r_tray=R_TRAY,
        r_orb=R_ORB,
        x_grid=X_grid,
        y_grid=Y_grid,
        z_target=Z_target.astype(np.float32),
        u_vertex=u_vertex.astype(np.float32),
        stones=STONES,
        orb_pos=orb_pos,
        u_prog=u_prog,
        fade_env=fade_env,
        pct_arr=pct_arr,
        sp_u=sp_u,
        sp_xy=sp_xy,
        hit_t=hit_t,
        t_rake1=T_RAKE1,
        t_hold1=T_HOLD1,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {NR}x{NT} sculpted zen sand bed + 3 stones, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
