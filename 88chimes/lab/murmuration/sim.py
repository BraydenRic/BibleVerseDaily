"""Exact seamless simulation for murmuration/ — "watch 500 golden birds fly as 1 mind".

    ~/rifeenv/bin/python sim.py <out.npz>

500 faceted origami crystal starlings evolving seamlessly over 12.00s (720 frames, 0.000000 seam):
- 0.00 -> 2.80s: Scattered swirling twilight flock (sapphire & silver eddies)
- 2.80 -> 7.40s: Collective coherence rises 0% -> 100% into a 3D Golden Infinity Ribbon
- 7.40 -> 9.80s: 100% ONE MIND — synchronized molten-gold flash wave rippling through all 500 birds!
- 9.80 -> 12.00s: Graceful twilight dispersal seamlessly closing back to frame 0!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_BIRDS = 500


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]
    t = np.arange(TOTAL, dtype=np.float64) / FPS
    u = t / DUR  # [0, 1)
    omega = 2.0 * np.pi * u  # exact 1 full period over 12.00s!

    # Smooth coherence envelope: 0 at t=0, rises 2.2..7.4s -> 1.0 plateau 7.4..9.7s -> smooth return 0 at t=12.0!
    coh_up = smoothstep((t - 1.6) / 5.4)
    coh_dn = 1.0 - smoothstep((t - 9.75) / 2.05)
    coherence = (coh_up * coh_dn).astype(np.float64)  # 0 at t=0 and t=12!

    rng = np.random.default_rng(8701)

    # Individual scattered-flock harmonic parameters (ALL integer cycles in u -> exact 0.000000 seam!)
    k1 = rng.choice([1, 2], size=N_BIRDS)
    k2 = rng.choice([1, 2, 3], size=N_BIRDS)
    ph_x = rng.uniform(0, 2 * np.pi, N_BIRDS)
    ph_y = rng.uniform(0, 2 * np.pi, N_BIRDS)
    ph_z = rng.uniform(0, 2 * np.pi, N_BIRDS)
    ax = rng.uniform(1.15, 2.25, N_BIRDS)
    ay = rng.uniform(0.90, 1.85, N_BIRDS)
    az = rng.uniform(1.30, 2.65, N_BIRDS)
    z_off = rng.uniform(-0.85, 0.55, N_BIRDS)

    # Unified 3D Murmuration Ribbon parameters:
    # Each bird gets an index s_i along the closed 3D infinity-ribbon + small cross-section ribbon offset
    s_bird = np.linspace(0.0, 2.0 * np.pi, N_BIRDS, endpoint=False)
    rib_w = rng.normal(0.0, 0.14, N_BIRDS)   # ribbon width scatter
    rib_h = rng.normal(0.0, 0.10, N_BIRDS)   # ribbon thickness scatter
    flap_ph = rng.uniform(0, 2 * np.pi, N_BIRDS)

    def eval_positions(t_val):
        u_v = t_val / DUR
        om = 2.0 * np.pi * u_v
        c_up = smoothstep((t_val - 1.6) / 5.4)
        c_dn = 1.0 - smoothstep((t_val - 9.75) / 2.05)
        coh = float(c_up * c_dn)

        # 1. Scattered swirling cloud (periodic in om!)
        sx = ax * np.cos(k1 * om + ph_x) + 0.35 * np.sin(k2 * om + ph_y)
        sy = ay * np.sin(k1 * om + ph_y) + 0.30 * np.cos(k2 * om + ph_z)
        sz = z_off + az * np.sin(k1 * om + ph_z) * 0.72 + 0.32 * np.cos(k2 * om + ph_x)

        # 2. Living 3D Figure-8 / Trefoil Murmuration Ribbon!
        # Birds flow rapidly along the ribbon: 2 exact full circuits over 12.00s!
        th = s_bird + 2.0 * om
        # Sweeping vertical-portrait figure-8 ribbon with majestic 3D wave twist!
        rx0 = 1.62 * np.sin(th) * (1.0 + 0.18 * np.cos(2.0 * om))
        ry0 = 1.15 * np.sin(2.0 * th) * np.cos(om) + 0.75 * np.cos(th)
        rz0 = -0.35 + 2.25 * np.sin(th + 0.45 * np.sin(2.0 * th)) * np.cos(0.45 * np.sin(om)) + 0.55 * np.cos(2.0 * th)
        # Rotate whole ribbon smoothly by 1 full turn over 12s for cinematic parallax!
        cr, sr_ = np.cos(om * 1.0), np.sin(om * 1.0)
        rx = rx0 * cr - ry0 * sr_ + rib_w * np.cos(th + om)
        ry = rx0 * sr_ + ry0 * cr + rib_w * np.sin(th + om)
        rz = rz0 + rib_h

        # Blend smoothly from scattered flock -> tight living 3D ribbon!
        px = (1.0 - coh) * sx + coh * rx
        py = (1.0 - coh) * sy + coh * ry
        pz = (1.0 - coh) * sz + coh * rz
        return np.stack([px, py, pz], axis=-1), coh

    pos = np.zeros((TOTAL, N_BIRDS, 3), dtype=np.float32)
    fwd = np.zeros((TOTAL, N_BIRDS, 3), dtype=np.float32)
    flap = np.zeros((TOTAL, N_BIRDS), dtype=np.float32)
    gold = np.zeros((TOTAL, N_BIRDS), dtype=np.float32)

    dt_fd = 1.0 / (FPS * 4.0)
    for f in range(TOTAL):
        tf = f / FPS
        p0, coh = eval_positions(tf)
        p1, _ = eval_positions((tf + dt_fd) % DUR)
        p_1, _ = eval_positions((tf - dt_fd) % DUR)
        vel = p1 - p_1
        vn = np.linalg.norm(vel, axis=1, keepdims=True) + 1e-6
        pos[f] = p0.astype(np.float32)
        fwd[f] = (vel / vn).astype(np.float32)

        # Synchronized wing flap (as coherence -> 1, birds flap in graceful traveling golden wave!)
        om = 2.0 * np.pi * (tf / DUR)
        ph_ind = 18.0 * om + flap_ph
        ph_sync = 18.0 * om - 3.0 * s_bird
        flap[f] = (np.sin(ph_ind) * (1.0 - coh) + np.sin(ph_sync) * coh).astype(np.float32)

        # Golden flash wave sweeping through the coherent ribbon!
        wave = 0.5 + 0.5 * np.sin(6.0 * om - 2.0 * s_bird)
        gold[f] = np.clip(0.10 + 0.65 * coh + 0.35 * coh * (wave ** 1.6), 0.0, 1.0).astype(np.float32)

    # Exact seam check: frame 0 vs t=DUR
    p_end, _ = eval_positions(DUR)
    seam_err = float(np.max(np.abs(pos[0] - p_end)))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        pos=pos,
        fwd=fwd,
        flap=flap,
        gold=gold,
        coherence=coherence.astype(np.float32),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), {N_BIRDS} golden origami starlings, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
