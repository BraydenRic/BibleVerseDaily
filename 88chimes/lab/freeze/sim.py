"""Exact seamless simulation for freeze/ — "watch 1 drop freeze a crystal mirror" (Supercooled Crystallization).

    ~/rifeenv/bin/python sim.py <out.npz>

331 tightly tiled hexagonal crystal facets inside a brushed-gold circular mirror dish:
- 0.00 -> 1.55s: 1 sparkling diamond ice-seed orb drops cleanly into the tranquil dark-sapphire supercooled mirror
- 1.55 -> 7.60s: 6-fold dendritic snowflake frost wave snaps radially outward, raising all 331 facets into gleaming ice jewels!
- 7.60 -> 10.10s: 100% FROZEN SOLID — crystalline 6-fold ice mandala shimmering with arctic aurora light!
- 10.10 -> 12.00s: Graceful warm thaw seamlessly dissolving right back to the dark sapphire mirror (0.000000 seam)!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
HEX_R = 10  # 1 + 3*R*(R+1) = 331 exact hexagonal crystal facets!


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]

    # Exact 6-fold hexagonal lattice (axial coords q, r with |q|, |r|, |q+r| <= HEX_R)
    pts = []
    spacing = 0.195
    for q in range(-HEX_R, HEX_R + 1):
        for r in range(-HEX_R, HEX_R + 1):
            if abs(q + r) <= HEX_R:
                x = spacing * (np.sqrt(3.0) * q + np.sqrt(3.0) * 0.5 * r)
                z = spacing * (1.5 * r)
                pts.append((x, z))
    coords = np.array(pts, dtype=np.float64)  # (331, 2)
    N_HEX = len(coords)

    # Radial distance & exact 6-fold dendritic snowflake anisotropy!
    # Dendritic arms along 0°, 60°, 120°, 180°, 240°, 300° freeze FIRST — just like real supercooled ice!!
    rad = np.linalg.norm(coords, axis=1)
    max_r = float(np.max(rad))
    ang = np.arctan2(coords[:, 1], coords[:, 0])
    # 6-fold star bias: arms freeze ahead of webbing!
    dendrite_lead = 0.28 * np.cos(6.0 * ang) + 0.12 * np.cos(12.0 * ang)
    # Effective freeze arrival order in [0, 1]
    eff_d = np.clip((rad / max_r) - 0.18 * dendrite_lead, 0.0, 1.15)
    eff_d = (eff_d - eff_d.min()) / (eff_d.max() - eff_d.min() + 1e-9)

    T_HIT = 1.55
    T_FROZEN = 7.60
    T_THAW0 = 10.10
    T_THAW1 = 11.85

    # Exact freeze timestamp for every single crystal cell (accelerates slightly as crystallization front grows!)
    t_freeze = T_HIT + (T_FROZEN - T_HIT) * (eff_d ** 0.90)

    frozen_frac = np.zeros((TOTAL, N_HEX), dtype=np.float32)
    frost_flash = np.zeros((TOTAL, N_HEX), dtype=np.float32)
    pct_frozen = np.zeros(TOTAL, dtype=np.float32)
    seed_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    seed_vis = np.zeros(TOTAL, dtype=np.float32)

    for f in range(TOTAL):
        tf = f / FPS
        # Thaw wave smoothly returning everything to 0 before frame 720!
        thaw = smoothstep((tf - T_THAW0) / (T_THAW1 - T_THAW0))

        # Per-cell crystal growth: sharp crisp snap over 0.24s!
        fr_up = smoothstep((tf - t_freeze) / 0.24)
        fr = fr_up * (1.0 - thaw)
        frozen_frac[f] = fr.astype(np.float32)

        # Bright electric-cyan diamond flash right on the advancing crystallization wave front!
        fl = np.exp(-((tf - t_freeze) / 0.18) ** 2) * (1.0 - thaw)
        frost_flash[f] = fl.astype(np.float32)
        pct_frozen[f] = float(np.mean(fr))

        # Falling diamond ice-seed droplet (0.00 -> 1.55s): falls straight into center (0, -0.1, 0) from front/top!
        if tf <= T_HIT:
            u_s = tf / T_HIT
            # Arcs smoothly into center of vertical-tilted crystal mirror!
            seed_pos[f] = [0.0, -2.4 * (1.0 - u_s ** 1.5) - 0.12, 2.0 * (1.0 - u_s ** 1.7)]
            seed_vis[f] = float(smoothstep(tf / 0.25))
        else:
            # Dissolves instantly on impact into the blazing center frost starburst!
            seed_pos[f] = [0.0, -0.12, 0.0]
            seed_vis[f] = float(np.exp(-(tf - T_HIT) / 0.12))

    seam_err = float(np.max(np.abs(frozen_frac[0] - frozen_frac[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        coords=coords.astype(np.float32),
        max_r=np.float32(max_r),
        t_freeze=t_freeze.astype(np.float32),
        t_hit=np.float32(T_HIT),
        t_frozen=np.float32(T_FROZEN),
        t_thaw0=np.float32(T_THAW0),
        frozen_frac=frozen_frac,
        frost_flash=frost_flash,
        pct_frozen=pct_frozen,
        seed_pos=seed_pos,
        seed_vis=seed_vis,
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), {N_HEX}-cell 6-fold dendritic supercooled crystal mirror, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
