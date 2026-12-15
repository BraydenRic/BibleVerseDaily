"""Exact seamless simulation for butterfly/ — "watch 1 chrysalis bloom into 100 crystal butterflies".

    ~/rifeenv/bin/python sim.py <out.npz>

100 articulated twin-winged sapphire-amethyst-gold crystal morpho butterflies emerging from a glowing chrysalis:
- 0.00 -> 1.80s: Radiant emerald-gold faceted crystal chrysalis pulsing softly in center ("METAMORPHOSIS")
- 1.80 -> 7.20s: Chrysalis petals unfold as 100 crystal butterflies spiral outward in a breathtaking 3D ribbon swirl!
- 7.20 -> 9.80s: 100 / 100 IN FLIGHT — luminous sapphire-gold butterfly crown orbiting gracefully in mid-air!
- 9.80 -> 12.00s: Graceful magical convergence seamlessly back into the glowing chrysalis (0.000000 seam)!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_BFLY = 100


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]
    rng = np.random.default_rng(10101)

    CENTER = np.array([0.0, 0.0, -0.58], dtype=np.float64)

    # Emergence schedule: butterfly 0..99 bursts out cleanly between 1.75s and 6.20s!
    T_OPEN0 = 1.70
    T_BLOOM1 = 7.15
    T_HOLD_END = 9.75

    order = np.linspace(0.0, 1.0, N_BFLY)
    t_emerge = T_OPEN0 + 4.20 * (order ** 0.90)

    # Target flight crown: 2 sweeping golden-sapphire figure-8/crown orbital ribbons filling the 9:16 sky cleanly below HUD!
    s_orb = np.linspace(0.0, 2.0 * np.pi, N_BFLY, endpoint=False)
    rad_orb = rng.uniform(1.15, 2.05, N_BFLY)
    z_band = rng.uniform(-1.35, 1.42, N_BFLY)
    flap_ph = rng.uniform(0.0, 2.0 * np.pi, N_BFLY)
    flap_spd = rng.choice([10, 12, 14], size=N_BFLY)  # exact integer wingbeat cycles over 12s!
    bfly_size = rng.uniform(0.11, 0.175, N_BFLY).astype(np.float32)
    # 3 jewel morpho hues: Electric Morpho Blue (0), Royal Amethyst (1), Molten Gold (2)
    bfly_type = (np.arange(N_BFLY) % 3).astype(np.int32)

    pos = np.zeros((TOTAL, N_BFLY, 3), dtype=np.float32)
    fwd = np.zeros((TOTAL, N_BFLY, 3), dtype=np.float32)
    wing_ang = np.zeros((TOTAL, N_BFLY), dtype=np.float32)
    bfly_scale = np.zeros((TOTAL, N_BFLY), dtype=np.float32)
    cocoon_scale = np.zeros(TOTAL, dtype=np.float32)
    emerged_count = np.zeros(TOTAL, dtype=np.int32)

    def eval_pos(tf):
        om = 2.0 * np.pi * (tf / DUR)
        u_out = smoothstep((tf - t_emerge) / 1.95)
        ret = smoothstep((tf - T_HOLD_END) / (DUR - T_HOLD_END - 0.12))
        w = u_out * (1.0 - ret)

        # Graceful ascending spiral flight path into a 3D crown canopy
        th = s_orb + 1.0 * om + 1.6 * w
        r_now = rad_orb * w
        px = CENTER[0] + r_now * np.cos(th)
        py = CENTER[1] + r_now * np.sin(th) * 0.78
        pz = CENTER[2] + (z_band + 0.25 * np.sin(2.0 * om + s_orb)) * w
        return np.stack([px, py, pz], axis=-1), w

    dt_fd = 1.0 / (FPS * 4.0)
    for f in range(TOTAL):
        tf = f / FPS
        om = 2.0 * np.pi * (tf / DUR)

        p0, w = eval_pos(tf)
        p1, _ = eval_pos((tf + dt_fd) % DUR)
        p_1, _ = eval_pos((tf - dt_fd) % DUR)
        vel = p1 - p_1
        vn = np.linalg.norm(vel, axis=1, keepdims=True)
        # Safe fallback tangent if stationary inside cocoon
        fallback = np.stack([-np.sin(s_orb), np.cos(s_orb), np.zeros(N_BFLY)], axis=-1)
        f_dir = np.where(vn > 1e-4, vel / (vn + 1e-6), fallback)

        pos[f] = p0.astype(np.float32)
        fwd[f] = f_dir.astype(np.float32)
        # Smooth graceful butterfly wing flapping (~15° .. 72°)
        wing_ang[f] = (0.35 + 0.72 * np.sin(flap_spd * om + flap_ph)).astype(np.float32)
        # Butterfly blooms to full wingspan right as it exits cocoon!
        bfly_scale[f] = (bfly_size * smoothstep(w / 0.28)).astype(np.float32)

        # Cocoon pulses warmly at start, opens/shrinks gently as butterflies emerge, reforms cleanly at seam!
        c_open = smoothstep((tf - T_OPEN0) / 1.8)
        c_close = smoothstep((tf - T_HOLD_END) / (DUR - T_HOLD_END - 0.10))
        cocoon_scale[f] = float(1.0 - 0.65 * c_open * (1.0 - c_close) + 0.05 * np.sin(6.0 * om))

        if tf < T_HOLD_END:
            emerged_count[f] = int(np.sum(tf >= t_emerge))
        else:
            emerged_count[f] = int(round((1.0 - c_close) * N_BFLY))

    seam_err = float(np.max(np.abs(pos[0] - pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        center=CENTER.astype(np.float32),
        pos=pos,
        fwd=fwd,
        wing_ang=wing_ang,
        bfly_scale=bfly_scale,
        bfly_type=bfly_type,
        cocoon_scale=cocoon_scale,
        emerged_count=emerged_count,
        t_open0=np.float32(T_OPEN0),
        t_bloom1=np.float32(T_BLOOM1),
        t_hold_end=np.float32(T_HOLD_END),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), {N_BFLY} twin-wing crystal morpho butterflies, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
