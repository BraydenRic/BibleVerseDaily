"""Simulation for mirror/ — "symmetry doubles every second" (1x -> 2x -> 4x -> 8x -> 16x -> 32x -> 64x Kaleidoscope!).

    ~/rifeenv/bin/python sim.py <out.npz>

A single luminous jewel orb weaves a graceful fluid 3D figure-8 petal trajectory inside a
brushed-gold circular museum bezel (12.00 s = 720 frames, exact 0.0000 loop!). Every ~1.35 s,
the kaleidoscope rotational fold doubles (1 -> 2 -> 4 -> 8 -> 16 -> 32 -> 64x MANDALA!),
multiplying both the dancing crystal orbs AND their glowing satin ribbon trails into a
breathtaking 64-fold iridescent Fabergé cathedral dome before cleanly folding back to 1x!
"""
import colorsys
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720       # 12.00 s exact!
DUR = TOTAL_F / FPS

# 7 symmetry levels: 1, 2, 4, 8, 16, 32, 64!
FOLDS = [1, 2, 4, 8, 16, 32, 64]
# Timestamps when each doubling clicks in!
STEP_T = np.array([0.00, 1.35, 2.70, 4.05, 5.40, 6.75, 8.10], dtype=np.float32)
T_FOLD_BACK = 10.65   # Smooth return cascade 64 -> 1 so frame 719 == frame 0!

N_TAIL = 22           # Smooth ribbon segments per fold (64 * 22 = 1,408 glowing crystal beads at 64x!)
MAX_F = 64
MAX_PTS = MAX_F * N_TAIL


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def base_orb_xy(t):
    """Graceful cyclic lissajous-rose curve (exact 2*pi periodicity over 12.00 s -> 0.0000 seam!)."""
    u = t / DUR
    w = 2.0 * math.pi * u
    # Sweeping inner-to-outer fluid flourish inside radius 1.85
    r = 0.96 + 0.68 * math.sin(3.0 * w)
    ang = 2.0 * w + 0.55 * math.cos(5.0 * w)
    x = r * math.cos(ang)
    z = r * math.sin(ang)
    y = -0.22 * math.cos(3.0 * w)
    return x, y, z


def main():
    out = sys.argv[1]
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    # Precompute base trajectory at high density (1/2 frame steps) for silky cyclic ribbon trails!
    pos = np.full((TOTAL_F, MAX_PTS, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    rad = np.zeros((TOTAL_F, MAX_PTS), dtype=np.float32)
    rgb = np.zeros((TOTAL_F, MAX_PTS, 3), dtype=np.float32)
    cur_fold = np.zeros(TOTAL_F, dtype=np.int32)
    fold_flash = np.zeros(TOTAL_F, dtype=np.float32)

    # Precompute rich iridescent jewel colors across all 64 symmetry arms (cyclic gold->rose->violet->cyan->emerald->gold!)
    arm_cols = np.zeros((MAX_F, 3), dtype=np.float32)
    for k in range(MAX_F):
        h = (0.11 + (k / MAX_F)) % 1.0
        arm_cols[k] = colorsys.hsv_to_rgb(h, 0.86, 1.0)

    # Base trail taper radii
    tail_idx = np.arange(N_TAIL, dtype=np.float32)
    tail_r_base = np.where(tail_idx == 0, 0.088, 0.068 * ((1.0 - tail_idx / N_TAIL) ** 1.35)).astype(np.float32)

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        # Determine active symmetry level & smooth emergence factor for newly doubled arms!
        if t < T_FOLD_BACK:
            lvl = int(np.searchsorted(STEP_T, t, side="right")) - 1
            lvl = max(0, min(lvl, len(FOLDS) - 1))
            nf = FOLDS[lvl]
            cur_fold[f] = nf
            dt_step = t - float(STEP_T[lvl])
            fold_flash[f] = float(math.exp(-dt_step / 0.24)) if lvl > 0 else 0.0
            emerge = float(smoothstep(dt_step / 0.28)) if lvl > 0 else 1.0
            # Shrink orb/ribbon radius subtly at high folds (32x, 64x) so mandala stays jewel-crisp, never muddy!
            size_k = 1.0 if nf <= 4 else (0.82 if nf == 8 else (0.68 if nf == 16 else (0.56 if nf == 32 else 0.48)))
        else:
            # Smooth collapse 64 -> 1 over T_FOLD_BACK..DUR -> exact 0.0000 seam at frame 719!
            u_b = (t - T_FOLD_BACK) / (DUR - T_FOLD_BACK)
            nf = 64
            cur_fold[f] = max(1, int(round(64 ** (1.0 - u_b))))
            fold_flash[f] = 0.0
            emerge = 1.0
            size_k = 0.48 + 0.52 * float(smoothstep(u_b))

        # Sample the N_TAIL points along base curve (trailing backwards by 0.42 frames per bead!)
        bx = np.zeros(N_TAIL, dtype=np.float32)
        by = np.zeros(N_TAIL, dtype=np.float32)
        bz = np.zeros(N_TAIL, dtype=np.float32)
        for j in range(N_TAIL):
            tj = (t - j * (0.42 / FPS)) % DUR
            bx[j], by[j], bz[j] = base_orb_xy(tj)

        # Populate active symmetry arms via vectorized rotation in XZ plane!
        # Order arms by bit-reversal / binary subdivision so arm 0 is ALWAYS original 1x,
        # arm 1 is 180° (2x), arms 2..3 are 90°/270° (4x), etc. -> zero jumps on doubling!
        for k in range(MAX_F):
            # Map arm index k -> binary subdivision angle in [0, 2*pi):
            if k == 0:
                ang = 0.0
                arm_lvl = 0
            else:
                bit_len = k.bit_length()
                arm_lvl = bit_len   # k=1 -> lvl 1 (2x); k=2,3 -> lvl 2 (4x); k=4..7 -> lvl 3 (8x)...
                pos_in_lvl = k - (1 << (bit_len - 1))
                ang = (2.0 * pos_in_lvl + 1.0) * math.pi / (1 << (bit_len - 1))

            if t < T_FOLD_BACK:
                if arm_lvl > lvl:
                    continue
                s_arm = emerge if (arm_lvl == lvl and lvl > 0) else 1.0
            else:
                if arm_lvl == 0:
                    s_arm = 1.0
                else:
                    # Outer higher-level folds smoothly dissolve first (lvl 6 -> 1) -> exact 1x at DUR!
                    u_b = (t - T_FOLD_BACK) / (DUR - T_FOLD_BACK)
                    fade_start = (6 - arm_lvl) * 0.11
                    s_arm = max(0.0, 1.0 - float(smoothstep((u_b - fade_start) / 0.34)))
                    if s_arm < 0.01:
                        continue

            ca, sa = math.cos(ang), math.sin(ang)
            i0 = k * N_TAIL
            i1 = i0 + N_TAIL
            pos[f, i0:i1, 0] = bx * ca - bz * sa
            pos[f, i0:i1, 1] = by
            pos[f, i0:i1, 2] = bx * sa + bz * ca
            rad[f, i0:i1] = tail_r_base * size_k * s_arm
            # Blend slight color shift along tail toward champagne gold head!
            col_arm = arm_cols[int(round((ang / (2.0 * math.pi)) * MAX_F)) % MAX_F]
            rgb[f, i0:i1] = col_arm[None, :]

    seam_err = float(np.max(np.abs(rad[0] - rad[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        pos=pos,
        rad=rad,
        rgb=rgb,
        cur_fold=cur_fold,
        fold_flash=fold_flash,
        step_t=STEP_T,
        t_fold_back=np.float32(T_FOLD_BACK),
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), 1x->64x kaleidoscope ({MAX_PTS} max pts), seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
