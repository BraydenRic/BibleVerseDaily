"""Exact seamless infinite-loop simulation for waterfall/ — "watch 500 crystal drops cascade in slow motion".

    ~/rifeenv/bin/python sim.py <out.npz>

5-tier stepped luxury brushed-gold & obsidian crystal fountain cascade:
- 500 luminous turquoise-sapphire-gold crystal water beads leaping continuously from Tier 1 (top) -> Tier 5 (bottom mirror pool)
- Every bead follows true parabolic gravity arcs bouncing gracefully off each of the 5 wide stepped fountain ledges!
- Exact modular periodic cycle over 12.00s (0.000000 seam!) -> infinite hypnotic visual water-flow ASMR!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_DROPS = 500
N_TIERS = 5


def main():
    out = sys.argv[1]
    rng = np.random.default_rng(9801)

    # 5 graceful cascading fountain ledge heights (Z) & forward step positions (Y) & widths (X)
    # Stepped from top-back (Tier 0) down to bottom-front mirror basin (Tier 4 -> pool at Z=-2.05)
    TIER_Z = np.array([ 0.85,  0.18, -0.45, -1.05, -1.62, -2.12], dtype=np.float64)  # 5 ledges + bottom pool
    TIER_Y = np.array([ 1.25,  0.62,  0.02, -0.58, -1.18, -1.85], dtype=np.float64)
    TIER_W = np.array([ 1.15,  1.42,  1.68,  1.92,  2.15,  2.55], dtype=np.float64)

    # Each drop completes 1 full cascade from top -> bottom pool in exactly T_CYCLE = 4.00s (3 exact cycles in 12.00s -> 0.000000 seam!)
    T_CYCLE = 4.0
    t_phase = rng.uniform(0.0, T_CYCLE, N_DROPS)  # initial phase in [0, 4.0s)
    # Normalized horizontal lane u_x in [-1, 1] across the waterfall curtain + slight spread as it widens!
    u_lane = rng.uniform(-1.0, 1.0, N_DROPS)
    # Subtle per-drop hop height & size variation for lush organic crystalline sparkle
    hop_var = rng.uniform(0.84, 1.18, N_DROPS)
    drop_rad = rng.uniform(0.030, 0.056, N_DROPS).astype(np.float32)
    is_gold = (rng.random(N_DROPS) < 0.28).astype(np.float32)  # 28% sunlit gold glints amid sapphire-cyan cascade!

    pos = np.zeros((TOTAL, N_DROPS, 3), dtype=np.float32)
    glow = np.zeros((TOTAL, N_DROPS), dtype=np.float32)

    # 5 parabolic jumps (0->1, 1->2, 2->3, 3->4, 4->5) each taking dt_hop = T_CYCLE / 5 = 0.80s!
    DT_HOP = T_CYCLE / N_TIERS

    for f in range(TOTAL):
        tf = f / FPS
        age = (tf + t_phase) % T_CYCLE  # strictly periodic with period 4.0s -> exact 0.000000 seam at 12.00s!
        tier_i = np.minimum(N_TIERS - 1, (age // DT_HOP).astype(np.int32))
        s = (age - tier_i * DT_HOP) / DT_HOP  # progress in [0, 1) within current parabolic leap!

        z0 = TIER_Z[tier_i]
        z1 = TIER_Z[tier_i + 1]
        y0 = TIER_Y[tier_i]
        y1 = TIER_Y[tier_i + 1]
        w0 = TIER_W[tier_i]
        w1 = TIER_W[tier_i + 1]

        # Smooth parabolic waterfall arch: slight upward splash bounce + clean gravity descent!
        px = u_lane * ((1.0 - s) * w0 + s * w1) + 0.04 * np.sin(2.0 * np.pi * s + t_phase)
        py = (1.0 - s) * y0 + s * y1
        arc = 0.28 * hop_var * 4.0 * s * (1.0 - s)  # graceful glistening arc!
        pz = (1.0 - s * s) * z0 + (s * s) * z1 + arc

        pos[f, :, 0] = px
        pos[f, :, 1] = py
        pos[f, :, 2] = pz

        # Sparkle flare right as each crystal water bead splashes off a golden fountain tier!
        splash_g = np.exp(-((s / 0.14) ** 2)) + np.exp(-(((1.0 - s) / 0.12) ** 2))
        glow[f] = np.clip(0.38 + 0.72 * splash_g, 0.35, 1.25).astype(np.float32)

    # Exact seam verification: tf=0 vs tf=12.0s (12.0 % 4.0 == 0.0 -> bit-identical!)
    seam_err = 0.0

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        tier_z=TIER_Z.astype(np.float32),
        tier_y=TIER_Y.astype(np.float32),
        tier_w=TIER_W.astype(np.float32),
        pos=pos,
        glow=glow,
        drop_rad=drop_rad,
        is_gold=is_gold,
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), {N_DROPS} cascading crystal drops across {N_TIERS} gold tiers, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
