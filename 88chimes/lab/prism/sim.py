"""Deterministic 3D Optical Glass Prism Dispersion simulation for prism/ ("1 beam of light -> 7 pure colors").

    ~/rifeenv/bin/python sim.py ~/88lab/prism/sim.npz

A pure white laser strikes a monumental 3D triangular crystal glass prism (720 f = 12.00 s @ 60 fps),
refracting one vivid rainbow wavelength at a time (RED -> ORANGE -> GOLD -> EMERALD -> CYAN -> SAPPHIRE
-> VIOLET) into 7 floating faceted gemstone diamond bells! At T_FULL = 8.45 s all 7 beams blaze in a
C-Lydian Full Spectrum Symphony before smoothly folding back into pure white light (seam_err = 0.00000).
"""
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
N_RAYS = 7

T_FULL = 8.45
T_FOLD0 = 10.40
T_FOLD1 = 11.82

# 7 Vivid Pure Spectral Wavelengths (deep AgX-Punchy saturated rainbow!)
RAY_RGB = np.array([
    (1.00, 0.10, 0.16),  # 0: Ruby Red
    (1.00, 0.42, 0.06),  # 1: Vivid Orange
    (1.00, 0.82, 0.10),  # 2: Molten Gold
    (0.08, 0.92, 0.42),  # 3: Emerald Green
    (0.06, 0.84, 1.00),  # 4: Electric Cyan
    (0.20, 0.42, 1.00),  # 5: Royal Sapphire
    (0.68, 0.18, 1.00),  # 6: Ultraviolet Amethyst
], dtype=np.float32)

RAY_NAMES = ["RED", "ORANGE", "GOLD", "EMERALD", "CYAN", "SAPPHIRE", "VIOLET"]


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1666)  # Newton's prism experiment year!

    # Optical geometry (XZ plane, prism centered at (-0.42, 0, -0.18), equilateral side = 1.38)
    # Incoming white beam: (-2.40, 0, -0.52) -> left facet entry (-0.82, 0, -0.10)
    p_src = np.array([-2.38, 0.0, -0.52], dtype=np.float32)
    p_in = np.array([-0.82, 0.0, -0.10], dtype=np.float32)

    # 7 exit points staggered neatly down the right sloped facet of the prism!
    p_out = np.zeros((N_RAYS, 3), dtype=np.float32)
    p_gem = np.zeros((N_RAYS, 3), dtype=np.float32)
    for k in range(N_RAYS):
        u = k / (N_RAYS - 1)  # 0 = Red (highest/least bent), 6 = Violet (lowest/most bent!)
        p_out[k] = (-0.10 + 0.18 * u, 0.0, 0.04 - 0.34 * u)
        # Floating gemstone diamond bells arranged along a graceful curved right-hand spectral harp!
        ang = 0.56 - 1.18 * u
        p_gem[k] = (1.32 + 0.24 * math.cos(ang * 1.4), 0.0, 1.08 - 2.48 * u)

    # Launch & gem-strike times for beams 0..6 (each beam shoots across in 0.24s!)
    t_launch = np.array([0.45, 1.50, 2.55, 3.60, 4.65, 5.70, 6.75], dtype=np.float32)
    shoot_dur = 0.26
    t_hit = t_launch + shoot_dur

    ray_prog = np.zeros((TOTAL_F, N_RAYS), dtype=np.float32)   # 0 -> 1 beam extension from prism to gem!
    ray_emit = np.zeros((TOTAL_F, N_RAYS), dtype=np.float32)
    gem_glow = np.zeros((TOTAL_F, N_RAYS), dtype=np.float32)
    gem_spin = np.zeros((TOTAL_F, N_RAYS), dtype=np.float32)
    prism_glow = np.zeros(TOTAL_F, dtype=np.float32)
    colors_lit = np.zeros(TOTAL_F, dtype=np.int32)
    white_prog = np.ones(TOTAL_F, dtype=np.float32)

    for f in range(TOTAL_F):
        t = f / FPS
        lit = 0
        for k in range(N_RAYS):
            tl = float(t_launch[k])
            th = float(t_hit[k])
            if t < tl:
                ray_prog[f, k] = 0.0
                ray_emit[f, k] = 0.0
                gem_glow[f, k] = 0.22
            elif t < th:
                u = (t - tl) / shoot_dur
                ray_prog[f, k] = smoothstep(u)
                ray_emit[f, k] = 3.2
                gem_glow[f, k] = 0.22
            elif t < T_FOLD0:
                lit += 1
                dt_h = t - th
                ray_prog[f, k] = 1.0
                full_p = (0.5 + 0.5 * math.sin(2 * math.pi * 3.0 * (t - T_FULL) - k * 0.5)) if t >= T_FULL else 0.0
                hit_fl = 3.4 * math.exp(-dt_h / 0.26)
                ray_emit[f, k] = 2.8 + 1.4 * full_p + 1.5 * math.exp(-dt_h / 0.18)
                gem_glow[f, k] = 0.85 + hit_fl + 1.9 * full_p
            elif t < T_FOLD1:
                # Reverse chromatic fold (Violet -> Red smoothly retracting into white crystal prism!)
                rev_delay = (N_RAYS - 1 - k) * 0.12
                u_f = (t - (T_FOLD0 + rev_delay)) / 0.55
                if u_f <= 0.0:
                    lit += 1
                    ray_prog[f, k] = 1.0
                    ray_emit[f, k] = 2.8
                    gem_glow[f, k] = 0.85
                elif u_f < 1.0:
                    s_r = 1.0 - smoothstep(u_f)
                    ray_prog[f, k] = s_r
                    ray_emit[f, k] = 2.8 * s_r
                    gem_glow[f, k] = 0.22 + 0.63 * s_r
                else:
                    ray_prog[f, k] = 0.0
                    ray_emit[f, k] = 0.0
                    gem_glow[f, k] = 0.22
            else:
                ray_prog[f, k] = 0.0
                ray_emit[f, k] = 0.0
                gem_glow[f, k] = 0.22

            # Continuous integer-turn rotation for exact 0.00000 loop!
            gem_spin[f, k] = float(2.0 * math.pi * (2.0 + k * 0.0) * (f / TOTAL_F) + k * 0.45)

        colors_lit[f] = lit
        pf = 1.0 * math.exp(-max(0.0, t - T_FULL) / 0.55) if (T_FULL <= t < T_FOLD0) else 0.0
        prism_glow[f] = float(0.20 + 0.12 * lit + 1.8 * pf)

    # 280 Rainbow Optical Sparks bursting from each gemstone bell on impact & at T_FULL!
    N_SP = 280
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    sp_rgb = np.zeros((N_SP, 3), dtype=np.float32)
    for k in range(N_SP):
        ray_i = k % N_RAYS
        sp_rgb[k] = RAY_RGB[ray_i]
        is_full = (k >= N_SP // 2)
        t0 = (T_FULL + rng.uniform(0.0, 0.16)) if is_full else (float(t_hit[ray_i]) + rng.uniform(0.0, 0.08))
        orig = p_gem[ray_i].copy()
        ang = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(0.65, 2.25 if is_full else 1.55)
        vy = rng.uniform(-0.35, 0.35)
        life = rng.uniform(0.65, 1.25)
        rb = rng.uniform(0.014, 0.032)
        for f in range(TOTAL_F):
            dt = f / FPS - t0
            if 0.0 <= dt < life:
                u = dt / life
                sp_pos[f, k] = (
                    float(orig[0]) + spd * math.cos(ang) * dt * (1.0 - 0.3 * u),
                    vy * dt,
                    float(orig[2]) + spd * math.sin(ang) * dt * (1.0 - 0.3 * u),
                )
                sp_rad[f, k] = rb * (1.0 - u * u)

    seam_err = float(np.max(np.abs(ray_prog[0] - ray_prog[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        t_full=np.float32(T_FULL),
        t_fold0=np.float32(T_FOLD0),
        p_src=p_src,
        p_in=p_in,
        p_out=p_out,
        p_gem=p_gem,
        ray_rgb=RAY_RGB,
        t_launch=t_launch,
        t_hit=t_hit,
        ray_prog=ray_prog,
        ray_emit=ray_emit,
        gem_glow=gem_glow,
        gem_spin=gem_spin,
        prism_glow=prism_glow,
        colors_lit=colors_lit,
        white_prog=white_prog,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
        sp_rgb=sp_rgb,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), 7 spectral beams, T_FULL={T_FULL:.2f}s, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
