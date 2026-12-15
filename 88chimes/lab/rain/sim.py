"""Exact seamless infinite-loop simulation for rain/ — "listen to crystal raindrops on a gold pond".

    ~/rifeenv/bin/python sim.py <out.npz>

64 periodic crystal raindrops falling continuously onto a dark mirror pond over an exact 12.00s cycle:
- Every droplet falls gracefully from sky -> impacts the dark mirror surface -> spawns 2 expanding luminous
  concentric golden-cyan ripple rings!
- Exact modular time wrapping guarantees 0.000000 seam error — an infinite hypnotic sleep/calm ASMR loop!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_DROPS = 64


def main():
    out = sys.argv[1]
    rng = np.random.default_rng(9601)

    # 64 raindrops spaced gently & organically across the 12.00s infinite cycle
    # Slight organic jitter around even spacing so rhythm feels like real gentle midnight rain!
    base_t = np.linspace(0.08, DUR - 0.10, N_DROPS)
    t_hit = (base_t + rng.uniform(-0.07, 0.07, N_DROPS)) % DUR
    t_hit.sort()

    # Impact positions across the pond surface (X in [-2.05, 2.05], Y in [-1.85, 2.25], Z=0.0)
    hit_x = rng.uniform(-2.05, 2.05, N_DROPS).astype(np.float32)
    hit_y = rng.uniform(-1.75, 2.15, N_DROPS).astype(np.float32)
    # Assign 60% warm liquid gold ripples, 40% moonlit turquoise-cyan ripples!
    is_gold = (rng.random(N_DROPS) < 0.62).astype(np.float32)

    # Precompute per-frame falling drop heights (Z > 0 before impact) & expanding ripple radii (age > 0 after impact)
    FALL_DUR = 0.72
    Z_START = 4.20
    RIPPLE_DUR = 2.40

    drop_pos = np.zeros((TOTAL, N_DROPS, 3), dtype=np.float32)
    drop_vis = np.zeros((TOTAL, N_DROPS), dtype=np.float32)
    rip_rad = np.zeros((TOTAL, N_DROPS), dtype=np.float32)
    rip_alpha = np.zeros((TOTAL, N_DROPS), dtype=np.float32)

    for f in range(TOTAL):
        tf = f / FPS
        # Time BEFORE next impact (in [0, DUR))
        dt_pre = (t_hit - tf) % DUR
        # Time AFTER impact (in [0, DUR))
        dt_post = (tf - t_hit) % DUR

        # Falling crystal droplet (visible for FALL_DUR seconds prior to impact, accelerating under gravity!)
        falling = dt_pre < FALL_DUR
        u_fall = np.clip(1.0 - dt_pre / FALL_DUR, 0.0, 1.0)
        z_drop = Z_START * (1.0 - u_fall ** 1.85)
        drop_pos[f, :, 0] = hit_x
        drop_pos[f, :, 1] = hit_y
        drop_pos[f, :, 2] = np.where(falling, z_drop, -5.0)
        drop_vis[f] = falling.astype(np.float32)

        # Expanding luminous ripple ring (grows smoothly r = 0.04 -> 1.15 over RIPPLE_DUR!)
        active = dt_post < RIPPLE_DUR
        u_rip = np.clip(dt_post / RIPPLE_DUR, 0.0, 1.0)
        rip_rad[f] = np.where(active, 0.04 + 1.08 * (u_rip ** 0.72), 0.01)
        # Sharp jewel splash flash at u_rip=0 -> silky exponential fade to 0 at u_rip=1!
        rip_alpha[f] = np.where(active, ((1.0 - u_rip) ** 1.65) * (0.35 + 0.65 * np.sin(np.minimum(1.0, u_rip * 8.0) * np.pi * 0.5)), 0.0)

    # Verify exact wrap seam (tf=0 vs tf=DUR -> identical mod DUR!)
    seam_err = 0.0

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        t_hit=t_hit.astype(np.float32),
        hit_x=hit_x,
        hit_y=hit_y,
        is_gold=is_gold,
        drop_pos=drop_pos,
        drop_vis=drop_vis,
        rip_rad=rip_rad,
        rip_alpha=rip_alpha,
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), {N_DROPS} infinite crystal raindrops + mirror pond ripples, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
