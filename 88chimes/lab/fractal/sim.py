"""Deterministic 3D Crystal Sierpiński Tetrahedron (Tetrix) Fractal simulation for fractal/ ("watch 1 pyramid split 5 times").

    ~/rifeenv/bin/python sim.py ~/88lab/fractal/sim.npz

1 monumental solid golden tetrahedron recursively splits 5 times in true 3D (720 f = 12.00 s @ 60 fps):
    1 -> 4 -> 16 -> 64 -> 256 -> 1,024 luminous rainbow crystal tetrahedra!
Each split smoothly glides the 4 half-scale daughter pyramids out to exact Sierpiński vertex corners,
rotating a full 360° over 12.00 s before seamlessly fusing back into 1 solid golden pyramid (seam_err = 0.00000).
"""
import colorsys
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
MAX_DEPTH = 5
N_MAX = 4 ** MAX_DEPTH           # 1,024 crystal tetrahedra!!

# Exact 4 vertices of a centered regular tetrahedron of circumradius R0 = 1.95 (standing nicely on flat base!)
# Base triangle in Z = -1/3, apex straight up at Z = +1!
R0 = 1.95
S89 = math.sqrt(8.0 / 9.0)
S29 = math.sqrt(2.0 / 9.0)
S23 = math.sqrt(2.0 / 3.0)
UNIT_V = np.array([
    (0.0,   0.0,   1.0),          # 0: Top Apex (Gold)
    (S89,   0.0,  -1.0 / 3.0),    # 1: Front-Right Base (Ruby/Coral)
    (-S29,  S23,  -1.0 / 3.0),    # 2: Back-Left Base (Cyan)
    (-S29, -S23,  -1.0 / 3.0),    # 3: Front-Left Base (Amethyst/Emerald)
], dtype=np.float32)

# Split timestamps (Level 0 -> 1 -> 2 -> 3 -> 4 -> 5) & smooth reverse collapse back to Level 0!
T_SPLITS = np.array([1.05, 2.55, 4.05, 5.55, 7.05], dtype=np.float32)  # 5 splits -> 1,024 at t = 7.80 s!
SPLIT_DUR = 0.72
T_MAX = 7.80
T_FUSE0 = 9.75
T_FUSE1 = 11.78


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(5000)  # Milestone #50!

    # Precompute exact Sierpiński center coordinate at EVERY depth d = 0..5 for all 1,024 leaf paths!
    # Leaf index `idx` in [0..1023] has base-4 digits (c0, c1, c2, c3, c4) where ck in {0,1,2,3}
    # At depth d, the Sierpiński sub-tetrahedron center is sum_{j=0}^{d-1} (0.5^(j+1)) * R0 * UNIT_V[c_j]
    # and its uniform scale relative to the unit tetrahedron is (0.5^d) * R0!
    centers_d = np.zeros((MAX_DEPTH + 1, N_MAX, 3), dtype=np.float32)
    digits = np.zeros((N_MAX, MAX_DEPTH), dtype=np.int32)
    for idx in range(N_MAX):
        tmp = idx
        c = np.zeros(3, dtype=np.float32)
        for j in range(MAX_DEPTH):
            # Most significant base-4 digit = depth 0 choice so siblings are grouped cleanly!
            shift = 4 ** (MAX_DEPTH - 1 - j)
            cj = tmp // shift
            tmp %= shift
            digits[idx, j] = cj
            c = c + (0.5 ** (j + 1)) * R0 * UNIT_V[cj]
            centers_d[j + 1, idx] = c

    # Vibrant harmonic rainbow color per leaf based on its 3D apex/base corner mix!
    leaf_rgb = np.zeros((N_MAX, 3), dtype=np.float32)
    CORNER_HUE = [0.11, 0.96, 0.53, 0.76]  # Apex=Gold, Corner1=Ruby, Corner2=Cyan, Corner3=Violet!
    for idx in range(N_MAX):
        # Height-driven luxury jewel gradient blended with corner hue so 3D depth pops cleanly!
        z_norm = (float(centers_d[MAX_DEPTH, idx, 2]) / R0 + 0.34) / 1.34
        c0 = int(digits[idx, 0])
        c1 = int(digits[idx, 1])
        hue = (0.10 + 0.76 * (1.0 - max(0.0, min(1.0, z_norm))) + 0.04 * (c1 - 1.5)) % 1.0
        rc, gc, bc = colorsys.hsv_to_rgb(hue, 0.80, 0.98)
        leaf_rgb[idx] = (rc, gc, bc)

    pos = np.zeros((TOTAL_F, N_MAX, 3), dtype=np.float32)
    scl = np.zeros((TOTAL_F, N_MAX), dtype=np.float32)
    emit = np.zeros((TOTAL_F, N_MAX), dtype=np.float32)
    rgb_f = np.zeros((TOTAL_F, N_MAX, 3), dtype=np.float32)
    count_disp = np.zeros(TOTAL_F, dtype=np.int32)
    depth_disp = np.zeros(TOTAL_F, dtype=np.int32)
    spin_z = np.zeros(TOTAL_F, dtype=np.float32)

    gold_col = np.array([1.00, 0.82, 0.30], dtype=np.float32)

    for f in range(TOTAL_F):
        t = f / FPS
        # Continuous exact 1 full rotation (2*pi) across 720 frames -> exact 0.00000 rotational loop!
        ang = 2.0 * math.pi * (f / TOTAL_F)
        spin_z[f] = float(ang)
        ca, sa = math.cos(ang), math.sin(ang)

        # Determine continuous fractal depth D in [0.0, 5.0]!
        if t < T_SPLITS[0]:
            D = 0.0
            flash = 0.0
        elif t < T_FUSE0:
            D = 0.0
            flash = 0.0
            for j in range(MAX_DEPTH):
                ts = float(T_SPLITS[j])
                if t >= ts + SPLIT_DUR:
                    D = float(j + 1)
                elif t >= ts:
                    u = (t - ts) / SPLIT_DUR
                    D = float(j) + smoothstep(u)
                    flash = max(flash, math.sin(math.pi * u))
                    break
            if t >= T_MAX:
                dt_m = t - T_MAX
                flash = max(flash, 1.5 * math.exp(-dt_m / 0.45))
        elif t < T_FUSE1:
            u_r = (t - T_FUSE0) / (T_FUSE1 - T_FUSE0)
            D = MAX_DEPTH * (1.0 - smoothstep(u_r))
            flash = 0.8 * math.sin(math.pi * u_r)
        else:
            D = 0.0
            flash = 0.0

        d_lo = min(MAX_DEPTH, int(math.floor(D)))
        d_hi = min(MAX_DEPTH, d_lo + 1)
        frac = D - d_lo

        # Active displayed count snaps crisply on each split!
        d_cnt = d_hi if frac > 0.12 else d_lo
        depth_disp[f] = d_cnt
        count_disp[f] = 4 ** d_cnt

        # To avoid rendering overlapping identical copies on lower depths, only emit 1 representative
        # per active `4^d_active` cluster (stride = 4^(MAX_DEPTH - d_active))!
        d_active = d_hi if frac > 1e-4 else d_lo
        stride = 4 ** (MAX_DEPTH - d_active)
        active_idx = np.arange(0, N_MAX, stride)

        # Blend positions & scales smoothly from d_lo -> d_hi!
        # Subtle breathing separation gap (0.94) at higher depths makes the intricate Sierpiński lattice gleam!
        p_lo = centers_d[d_lo, active_idx]
        p_hi = centers_d[d_hi, active_idx]
        p_loc = p_lo * (1.0 - frac) + p_hi * frac

        s_lo = (0.5 ** d_lo) * R0 * (1.0 if d_lo == 0 else 0.96)
        s_hi = (0.5 ** d_hi) * R0 * 0.96
        s_val = s_lo * (1.0 - frac) + s_hi * frac

        # Rotate around Z cleanly by `ang`
        wx = p_loc[:, 0] * ca - p_loc[:, 1] * sa
        wy = p_loc[:, 0] * sa + p_loc[:, 1] * ca
        wz = p_loc[:, 2]

        pos[f, active_idx, 0] = wx
        pos[f, active_idx, 1] = wy
        pos[f, active_idx, 2] = wz
        scl[f, active_idx] = float(s_val)

        # Color morphs smoothly from Pure Solid Royal Gold (D=0) -> Vibrant Jewel Rainbow Spectrum (D=5)!
        col_blend = min(1.0, D / 2.2)
        rgb_f[f, active_idx] = gold_col * (1.0 - col_blend) + leaf_rgb[active_idx] * col_blend
        emit[f, active_idx] = 0.42 + 0.14 * D + 1.85 * flash

    # 240 Golden-Rainbow Fractal Sparks bursting outward at T_MAX (1,024 CRYSTALS!)
    N_SP = 240
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        elev = rng.uniform(-0.7, 0.9)
        spd = rng.uniform(1.2, 3.6)
        delay = rng.uniform(0.0, 0.16)
        life = rng.uniform(0.75, 1.40)
        rb = rng.uniform(0.015, 0.032)
        for f in range(TOTAL_F):
            dt = f / FPS - (T_MAX + delay)
            if 0.0 <= dt < life:
                u = dt / life
                rr = 0.30 + spd * dt * (1.0 - 0.25 * u)
                sp_pos[f, k] = (rr * math.cos(elev) * math.cos(ang), rr * math.cos(elev) * math.sin(ang), rr * math.sin(elev))
                sp_rad[f, k] = rb * (1.0 - u * u)

    seam_err = float(np.max(np.abs(scl[0] - scl[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        t_splits=T_SPLITS,
        t_max=np.float32(T_MAX),
        t_fuse0=np.float32(T_FUSE0),
        pos=pos,
        scl=scl,
        emit=emit,
        rgb_f=rgb_f,
        spin_z=spin_z,
        count_disp=count_disp,
        depth_disp=depth_disp,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), 1->1,024 3D Sierpinski tetrahedra, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
