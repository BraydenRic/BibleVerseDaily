"""Deterministic 3D L-system growth sim for tree/ — "watch 1 seed grow a crystal tree".

    ~/rifeenv/bin/python sim.py <out.npz>

A single golden seed sits atop an obsidian pedestal and sprouts into a sculpted 3D recursive
brushed-gold Fractal Sakura Bonsai Tree across 7 exponential generations (1 -> 2 -> 4 -> 8 -> 16 -> 32 -> 64
golden branches = 127 glowing gold limbs + 128 radiant sakura-rose & cyan-gold crystal blossoms!),
gently rotating in 3D before folding smoothly back into the golden seed (exact 0.000000 loop!).
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

# 7 recursive binary/3D generations: 1 + 2 + 4 + 8 + 16 + 32 + 64 = 127 golden branches!
# Plus 2 blossoms per tip of gen 6 = 128 luminous sakura crystal blossoms!
MAX_GEN = 7
BASE_Z = -1.52


def build_tree():
    """Generate clean balanced 3D recursive golden fractal tree (127 branches + 128 sakura blossoms)."""
    branches = []  # (p0, p1, rad, gen)
    blossoms = []  # (pos, rad, rgb)

    # Recursive builder with alternating 3D spread axes so the tree has lush panoramic fullness from every angle!
    def grow(p0, direction, length, rad, gen, yaw_offset):
        p1 = p0 + direction * length
        branches.append((p0.copy(), p1.copy(), rad, gen))
        if gen == MAX_GEN - 1:
            # Crown of 2 luminous sakura-rose & champagne-gold crystal blossoms at every branch tip!
            rng_c = (len(blossoms) * 7 + gen * 13) % 5
            PAL = [
                [1.00, 0.46, 0.72],  # Sakura Rose
                [1.00, 0.72, 0.84],  # Pale Blossom Pink
                [1.00, 0.84, 0.42],  # Sunbeam Gold
                [0.42, 0.94, 0.84],  # Spring Jade Mint
                [0.98, 0.56, 0.80],  # Cherry Petal
            ]
            blossoms.append((p1.copy(), 0.088, np.array(PAL[rng_c], dtype=np.float32)))
            blossoms.append((p1 + direction * 0.09 + np.array([0.05 * math.cos(yaw_offset), 0.05 * math.sin(yaw_offset), 0.04]),
                             0.064, np.array(PAL[(rng_c + 2) % 5], dtype=np.float32)))
            return

        # Build orthonormal frame around current branch direction
        d = direction / (np.linalg.norm(direction) + 1e-12)
        ref = np.array([0.0, 1.0, 0.0]) if abs(d[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(d, ref); u /= np.linalg.norm(u) + 1e-12
        v = np.cross(d, u)

        # Spread primarily wide in X-Z showcase plane with lush 3D Y depth!
        spread = math.radians(27.0 - 1.2 * gen)
        # Rotate twist plane smoothly per generation so silhouette fills a balanced oval canopy!
        phi = yaw_offset + (0.62 if (gen % 2 == 0) else -0.58)
        axis = u * math.cos(phi) + v * math.sin(phi)

        for sign in (-1.0, 1.0):
            # Subtle organic asymmetry so it looks like a royal sculptural bonsai, not a stiff robot!
            ang = spread * sign * (1.06 if (gen % 2 == 0 and sign > 0) else 0.96)
            child_d = d * math.cos(ang) + axis * math.sin(ang)
            # Gentle upward heliotropism bias so outer twigs sweep gracefully skyward!
            child_d[2] += 0.08
            child_d /= np.linalg.norm(child_d) + 1e-12
            grow(p1, child_d, length * 0.74, rad * 0.72, gen + 1, phi + sign * 0.85)

    root_p0 = np.array([0.0, 0.0, BASE_Z], dtype=np.float64)
    root_dir = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    grow(root_p0, root_dir, 0.82, 0.088, 0, 0.0)

    # Normalize & verify entire canopy fits cleanly inside X in [-1.85, +1.85], Z in [-1.52, +1.15] (safely below HUD!)
    b_p0 = np.array([b[0] for b in branches], dtype=np.float32)
    b_p1 = np.array([b[1] for b in branches], dtype=np.float32)
    b_rad = np.array([b[2] for b in branches], dtype=np.float32)
    b_gen = np.array([b[3] for b in branches], dtype=np.int32)
    bl_pos = np.array([b[0] for b in blossoms], dtype=np.float32)
    bl_rad = np.array([b[1] for b in blossoms], dtype=np.float32)
    bl_rgb = np.array([b[2] for b in blossoms], dtype=np.float32)

    max_z = float(max(np.max(b_p1[:, 2]), np.max(bl_pos[:, 2])))
    max_x = float(max(np.max(np.abs(b_p1[:, 0])), np.max(np.abs(bl_pos[:, 0]))))
    # Uniformly scale around (0, 0, BASE_Z) if needed so canopy peaks cleanly at Z = +1.08!
    scale_z = (1.08 - BASE_Z) / max(max_z - BASE_Z, 1e-4)
    scale_x = 1.72 / max(max_x, 1e-4)
    sc_fit = min(1.0, scale_z, scale_x)
    for arr in (b_p0, b_p1, bl_pos):
        arr[:, 0] *= sc_fit
        arr[:, 1] *= sc_fit
        arr[:, 2] = BASE_Z + (arr[:, 2] - BASE_Z) * sc_fit
    b_rad *= sc_fit
    bl_rad *= sc_fit

    return b_p0, b_p1, b_rad, b_gen, bl_pos, bl_rad, bl_rgb


def main():
    out_path = sys.argv[1]
    b_p0, b_p1, b_rad, b_gen, bl_pos, bl_rad, bl_rgb = build_tree()
    N_B = len(b_gen)       # 127
    N_BL = len(bl_pos)     # 128

    # Generation emergence timeline (7 exponential waves + blossom bloom!):
    # Gen 0..6 emerge smoothly from t=0.25 -> t=7.25s; blossoms burst open t=7.25 -> 8.20s!
    # Full bloom hold: t=8.20 -> 10.35s; smooth reverse seed fold: t=10.35 -> 11.80s (exact 0.000000 loop!)
    GEN_T0 = np.array([0.25, 1.25, 2.25, 3.25, 4.25, 5.25, 6.25], dtype=np.float32)
    GEN_DUR = 0.95
    T_BLOOM0 = 7.15
    T_BLOOM1 = 8.25
    T_HOLD1 = 10.35

    b_prog = np.zeros((TOTAL, N_B), dtype=np.float32)
    bl_scale = np.zeros((TOTAL, N_BL), dtype=np.float32)
    bl_emit = np.zeros((TOTAL, N_BL), dtype=np.float32)
    tree_yaw = np.zeros(TOTAL, dtype=np.float32)
    stage_branches = np.zeros(TOTAL, dtype=np.int32)

    for f in range(TOTAL):
        t = f / FPS
        frac = f / TOTAL
        # Gentle periodic showcase sway (exact 2*pi seamless!)
        tree_yaw[f] = 0.42 * math.sin(2.0 * math.pi * frac)

        # Reverse collapse factor from T_HOLD1 -> 11.78s
        if t <= T_HOLD1:
            rev = 1.0
        else:
            u_r = min(1.0, (t - T_HOLD1) / (11.78 - T_HOLD1))
            rev = 1.0 - (u_r * u_r * (3.0 - 2.0 * u_r))

        cnt_b = 0
        for i in range(N_B):
            g = int(b_gen[i])
            t0 = float(GEN_T0[g])
            if t < t0:
                p = 0.0
            elif t < t0 + GEN_DUR:
                u = (t - t0) / GEN_DUR
                p = u * u * (3.0 - 2.0 * u)
            else:
                p = 1.0
            # During reverse collapse, outer generations fold back first cleanly!
            if t > T_HOLD1:
                # Staggered retract: gen 6 retracts first, trunk retracts last!
                u_r = (t - T_HOLD1) / (11.78 - T_HOLD1)
                g_off = (MAX_GEN - 1 - g) * 0.075
                u_loc = np.clip((u_r - g_off) / 0.48, 0.0, 1.0)
                p *= 1.0 - (u_loc * u_loc * (3.0 - 2.0 * u_loc))
            b_prog[f, i] = p
            if p > 0.25:
                cnt_b += 1
        stage_branches[f] = cnt_b

        # Blossoms burst open radially right at T_BLOOM0 -> T_BLOOM1!
        for j in range(N_BL):
            tj0 = T_BLOOM0 + (T_BLOOM1 - T_BLOOM0 - 0.35) * (j / N_BL)
            if t < tj0:
                sc_b = 0.0
            elif t < tj0 + 0.35:
                u = (t - tj0) / 0.35
                # Bouncy spring-bloom pop!
                sc_b = u * u * (3.0 - 2.0 * u)
            else:
                sc_b = 1.0
            if t > T_HOLD1:
                u_r = min(1.0, (t - T_HOLD1) / 0.55)
                sc_b *= 1.0 - (u_r * u_r * (3.0 - 2.0 * u_r))
            bl_scale[f, j] = sc_b
            flash = 4.2 * math.exp(-max(0.0, t - tj0) * 3.5) if t >= tj0 else 0.0
            bl_emit[f, j] = (1.9 + flash) * sc_b

    seam_err = float(np.max(np.abs(b_prog[0] - b_prog[-1]))) + float(np.max(np.abs(bl_scale[0] - bl_scale[-1])))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        base_z=BASE_Z,
        b_p0=b_p0,
        b_p1=b_p1,
        b_rad=b_rad,
        b_gen=b_gen,
        b_prog=b_prog,
        bl_pos=bl_pos,
        bl_rad=bl_rad,
        bl_rgb=bl_rgb,
        bl_scale=bl_scale,
        bl_emit=bl_emit,
        tree_yaw=tree_yaw,
        stage_branches=stage_branches,
        gen_t0=GEN_T0,
        t_bloom0=T_BLOOM0,
        t_hold1=T_HOLD1,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {N_B} gold branches & {N_BL} blossoms, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
