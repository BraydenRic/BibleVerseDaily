"""Exact seamless simulation for ember/ — "send this to who kept your light alive" (6th Emotional Sendable).

    ~/rifeenv/bin/python sim.py <out.npz>

240 icy indigo shards + 1 shivering tiny ember orb + 1 guardian golden flame orb:
- 0.00 -> 2.30s: Fragile lone amber ember shivering amid 240 cold swirling indigo shards ("ALMOST GONE...")
- 2.30 -> 5.20s: Warm golden guardian orb glides in and embraces the tiny ember ("THEN YOU CAME...")
- 5.20 -> 9.75s: Expanding golden warmth ripple ignites all 240 shards into a radiant candlelight halo ("YOU KEPT MY LIGHT ALIVE")
- 9.75 -> 12.00s: Gentle dusk return cleanly closing back to frame 0 (0.000000 seam)!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_SHARDS = 240


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]
    t = np.arange(TOTAL, dtype=np.float64) / FPS

    rng = np.random.default_rng(9401)
    # 240 shards distributed in 3D spherical shell around hearth center (0, 0, -0.45)
    CENTER = np.array([0.0, 0.0, -0.48], dtype=np.float64)
    idx = np.arange(N_SHARDS, dtype=np.float64)
    phi_g = np.pi * (3.0 - np.sqrt(5.0))
    z_u = 1.0 - 2.0 * ((idx + 0.5) / N_SHARDS)
    r_xy = np.sqrt(np.maximum(0.0, 1.0 - z_u * z_u))
    th_u = phi_g * idx

    # Cold storm ring positions (tight threatening dark vortex around lone ember)
    r_cold = rng.uniform(0.95, 2.05, N_SHARDS)
    z_cold = rng.uniform(-1.55, 1.35, N_SHARDS)
    ph_cold = rng.uniform(0.0, 2.0 * np.pi, N_SHARDS)
    spd_cold = rng.choice([1, 2], size=N_SHARDS)

    # Warm hearth bloom positions (serene glowing double-shell golden lantern constellation!)
    r_warm = np.where(idx % 3 == 0, 1.25, 1.92)
    warm_dir = np.stack([r_xy * np.cos(th_u), r_xy * np.sin(th_u), z_u], axis=-1)

    T_ARRIVE0 = 2.15
    T_TOUCH = 5.10
    T_HOLD_END = 9.75

    shard_pos = np.zeros((TOTAL, N_SHARDS, 3), dtype=np.float32)
    shard_warm = np.zeros((TOTAL, N_SHARDS), dtype=np.float32)
    ember_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    ember_scale = np.zeros(TOTAL, dtype=np.float32)
    guard_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    guard_glow = np.zeros(TOTAL, dtype=np.float32)
    wave_rad = np.zeros(TOTAL, dtype=np.float32)

    for f in range(TOTAL):
        tf = f / FPS
        om = 2.0 * np.pi * (tf / DUR)  # exact 1 full period -> 0.000000 seam!

        # Cold storm state (periodic in om!)
        ang_c = ph_cold + spd_cold * om
        p_cold = np.stack([
            r_cold * np.cos(ang_c),
            r_cold * np.sin(ang_c),
            CENTER[2] + z_cold + 0.22 * np.sin(2.0 * om + ph_cold),
        ], axis=-1)

        # Warm bloom state (gently breathing rotating golden constellation!)
        c_rot, s_rot = np.cos(om), np.sin(om)
        wx = (warm_dir[:, 0] * c_rot - warm_dir[:, 1] * s_rot) * r_warm
        wy = (warm_dir[:, 0] * s_rot + warm_dir[:, 1] * c_rot) * r_warm
        wz = CENTER[2] + warm_dir[:, 2] * r_warm * 1.08
        p_warm = np.stack([wx, wy, wz], axis=-1)

        # Bloom wave expanding outward from T_TOUCH (5.10s) and retreating smoothly after T_HOLD_END (9.75s)!
        bloom_up = smoothstep((tf - T_TOUCH) / 2.25)
        bloom_dn = 1.0 - smoothstep((tf - T_HOLD_END) / (DUR - T_HOLD_END - 0.15))
        bloom = bloom_up * bloom_dn  # 0 at t=0 and t=DUR!
        wave_rad[f] = float(bloom * 3.0)

        # Shards ignite outward radially from center as golden warmth wave hits them!
        dist_from_c = np.linalg.norm(p_cold - CENTER[None, :], axis=1)
        w_each = smoothstep((bloom * 2.85 - dist_from_c * 0.85) / 0.55) * bloom_dn
        shard_warm[f] = w_each.astype(np.float32)

        # Blend positions cleanly from dark vortex -> radiant golden lantern hearth
        shard_pos[f] = ((1.0 - w_each)[:, None] * p_cold + w_each[:, None] * p_warm).astype(np.float32)

        # Lone shivering Ember A -> blossoms into twin radiant heart flame with Guardian B!
        shiver = (1.0 - bloom) * 0.045 * np.sin(14.0 * om)
        # During warm bloom, Ember A & Guardian B orbit gracefully in a tight luminous heart dance!
        dance_r = 0.28 * bloom
        dance_ang = 3.0 * om
        ember_pos[f] = [
            CENTER[0] + shiver - dance_r * np.cos(dance_ang),
            CENTER[1] - dance_r * np.sin(dance_ang),
            CENTER[2] + 0.06 * np.sin(2.0 * om),
        ]
        # Starts tiny & dim (0.48), swells radiantly to full warm flame (1.18) when touched!
        flicker = 0.08 * np.sin(10.0 * om) * (1.0 - bloom)
        ember_scale[f] = float(0.46 + 0.72 * bloom + flicker)

        # Guardian B glides in smoothly from upper-right edge [2.15 .. 5.10s], dances with Ember A, fades cleanly back!
        arr = smoothstep((tf - T_ARRIVE0) / (T_TOUCH - T_ARRIVE0))
        dep = 1.0 - smoothstep((tf - T_HOLD_END) / (DUR - T_HOLD_END - 0.12))
        g_vis = arr * dep
        guard_glow[f] = float(g_vis)

        # Glide path from (2.1, -0.5, +1.55) spiraling gently down to embrace Ember A!
        th_in = (1.0 - arr) * 2.2
        r_in = (1.0 - arr) * 2.25
        gx = CENTER[0] + r_in * np.cos(th_in) + dance_r * np.cos(dance_ang)
        gy = CENTER[1] + r_in * np.sin(th_in) * 0.6 + dance_r * np.sin(dance_ang)
        gz = CENTER[2] + (1.0 - arr) * 1.95 + 0.06 * np.sin(2.0 * om)
        guard_pos[f] = [gx, gy, gz]

    # Seam verification (frame 0 vs frame 720 -> bloom=0, g_vis=0, om=2pi -> identical!)
    seam_err = float(np.max(np.abs(shard_pos[0] - shard_pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        center=CENTER.astype(np.float32),
        shard_pos=shard_pos,
        shard_warm=shard_warm,
        ember_pos=ember_pos,
        ember_scale=ember_scale,
        guard_pos=guard_pos,
        guard_glow=guard_glow,
        t_arrive0=np.float32(T_ARRIVE0),
        t_touch=np.float32(T_TOUCH),
        t_hold_end=np.float32(T_HOLD_END),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), 240 cold-to-gold hearth shards, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
