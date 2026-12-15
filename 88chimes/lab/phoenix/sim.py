"""Exact seamless simulation for phoenix/ — "from ashes to gold · watch it rise".

    ~/rifeenv/bin/python sim.py <out.npz>

360 faceted crystal feather-shards transforming from scattered glowing charcoal ashes into a
soaring, flapping 3D Molten-Gold & Ruby Crystal Phoenix:
- 0.00 -> 2.00s: Smoldering dark crimson-charcoal ash bed resting low in the night
- 2.00 -> 6.75s: Swirling fiery thermal updraft lifts and assembles all 360 shards into a spread-winged Phoenix!
- 6.75 -> 9.80s: RISE AGAIN — the reborn 3D golden crystal Phoenix beats its glowing wings in majestic triumph!
- 9.80 -> 12.00s: Graceful fiery dissolution smoothly closing back to frame 0 (0.000000 seam)!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_SHARDS = 360


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]
    rng = np.random.default_rng(9901)

    # 1. Scattered smoldering ash bed at bottom (Z in [-2.15, -1.65], disk radius 2.05)
    ash_r = np.sqrt(rng.uniform(0.0, 1.0, N_SHARDS)) * 2.05
    ash_th = rng.uniform(0.0, 2.0 * np.pi, N_SHARDS)
    ash_pos = np.stack([
        ash_r * np.cos(ash_th),
        ash_r * np.sin(ash_th) * 0.75,
        -2.05 + rng.uniform(0.0, 0.35, N_SHARDS),
    ], axis=-1)

    # 2. Target 3D SOARING PHOENIX geometry (360 sculpted crystal feathers!)
    # Allocate cleanly:
    #   - 240 wing feathers (120 left wing + 120 right wing: 5 layered rows x 24 feather span!)
    #   - 48 sculpted body + neck + royal crown crest feathers
    #   - 72 flowing triple-ribbon tail plumes trailing gracefully downward!
    px_t = np.zeros(N_SHARDS)
    py_t = np.zeros(N_SHARDS)
    pz_t = np.zeros(N_SHARDS)
    wing_span = np.zeros(N_SHARDS)  # |x| wing lever arm for realistic dynamic wingbeat flapping!
    tail_u = np.zeros(N_SHARDS)     # 0..1 along tail for flowing silk wave!
    part_id = np.zeros(N_SHARDS, dtype=np.int32)  # 0=body, 1=wing, 2=tail
    feather_size = np.zeros(N_SHARDS, dtype=np.float32)

    idx = 0
    # Left & Right sweeping arched eagle/phoenix wings (240 feathers)
    for side in [-1.0, 1.0]:
        for row in range(5):
            r_u = row / 4.0  # 0=leading edge, 1=trailing primary tips
            for col in range(24):
                u = (col + 0.5) / 24.0  # 0=shoulder -> 1=wingtip!
                # Majestic sweeping arched phoenix wing profile!
                x_w = side * (0.24 + 1.88 * u)
                # Sweeps sharply upward near mid-wing and gracefully arcs at primary tips
                z_lead = 0.25 + 1.15 * np.sin(u * np.pi * 0.78) - 0.18 * (u ** 2.2)
                chord = (0.72 * np.sin(u * np.pi * 0.85) + 0.24) * (1.0 - 0.22 * u)
                z_w = z_lead - r_u * chord
                # Subtle 3D backward camber sweep
                y_w = 0.28 * (u ** 1.3) + 0.14 * r_u - 0.12 * np.sin(u * np.pi)

                px_t[idx] = x_w
                py_t[idx] = y_w
                pz_t[idx] = z_w - 0.35  # center Phoenix nicely below HUD!
                wing_span[idx] = u
                part_id[idx] = 1
                feather_size[idx] = 0.065 + 0.055 * (1.0 - 0.3 * r_u) * (0.5 + 0.5 * np.sin(u * np.pi))
                idx += 1

    # Body + proud arched neck + flaming royal crest (48 feathers)
    for k in range(48):
        u = k / 47.0  # 0=lower chest -> 0.72=head -> 1.0=crest plumes
        if u < 0.75:
            s = u / 0.75
            rad = 0.26 * np.sin(s * np.pi) + 0.06
            ang = k * 2.39996  # golden angle wrapping around torso!
            px_t[idx] = rad * np.cos(ang) * 0.85
            py_t[idx] = rad * np.sin(ang) * 0.65 - 0.12
            pz_t[idx] = -0.82 + 1.48 * s
            feather_size[idx] = 0.075
        else:
            # 3-plume flaming crown crest rising proudly from head!
            s = (u - 0.75) / 0.25
            plume = (k % 3) - 1
            px_t[idx] = plume * (0.10 + 0.18 * s)
            py_t[idx] = -0.10 + 0.20 * s
            pz_t[idx] = 0.68 + 0.34 * s
            feather_size[idx] = 0.052
        part_id[idx] = 0
        idx += 1

    # 3 long flowing golden-ruby tail ribbon plumes (72 feathers = 3 ribbons x 24)
    for rib in [-1, 0, 1]:
        for k in range(24):
            u = (k + 1) / 24.0  # 0=base -> 1=flowing tip!
            px_t[idx] = rib * (0.14 + 0.42 * (u ** 1.15)) + 0.10 * np.sin(u * 4.5 + rib)
            py_t[idx] = 0.15 * u + 0.08 * np.cos(u * 3.5)
            pz_t[idx] = -0.82 - 1.48 * u
            tail_u[idx] = u
            part_id[idx] = 2
            feather_size[idx] = 0.062 * (1.0 - 0.32 * u)
            idx += 1

    assert idx == N_SHARDS

    T_RISE0 = 1.90
    T_RISE1 = 6.75
    T_HOLD_END = 9.80

    # Per-shard staggered lift-off order (body & inner wings rise first -> wingtips & tail bloom dramatically!)
    stagger = rng.uniform(0.0, 0.24, N_SHARDS) + 0.18 * wing_span + 0.14 * tail_u
    swirl_ph = rng.uniform(0.0, 2.0 * np.pi, N_SHARDS)

    pos = np.zeros((TOTAL, N_SHARDS, 3), dtype=np.float32)
    heat = np.zeros((TOTAL, N_SHARDS), dtype=np.float32)
    rise_pct = np.zeros(TOTAL, dtype=np.float32)

    for f in range(TOTAL):
        tf = f / FPS
        om = 2.0 * np.pi * (tf / DUR)  # exact 1 full period -> 0.000000 seam!

        # Global rise/fall envelope (0 at t=0 and t=DUR!)
        r_up = smoothstep((tf - T_RISE0) / (T_RISE1 - T_RISE0))
        r_dn = 1.0 - smoothstep((tf - T_HOLD_END) / (DUR - T_HOLD_END - 0.12))
        rise_pct[f] = float(r_up * r_dn)

        # Individual shard assembly progress u_i in [0, 1]
        u_up = smoothstep((tf - (T_RISE0 + stagger * 2.2)) / 3.4)
        u_i = u_up * r_dn

        # Majestic Phoenix dynamic wingbeat flapping & tail silk flutter!
        flap_ang = 0.46 * np.sin(5.0 * om)  # exact 5 full majestic wingbeats over 12.0s!
        flap_dz = wing_span * (0.68 * np.sin(5.0 * om - 0.85 * wing_span))
        flap_dy = wing_span * (0.24 * np.cos(5.0 * om - 0.85 * wing_span))
        hover_z = 0.14 * np.sin(5.0 * om - 0.6)
        tail_dx = tail_u * 0.22 * np.sin(5.0 * om - 3.2 * tail_u)

        targ_x = px_t + tail_dx
        targ_y = py_t + flap_dy
        targ_z = pz_t + flap_dz + hover_z

        # Mid-flight fiery vortex swirl offset (peaks at u_i = 0.5, vanishes at 0 and 1!)
        mid_s = np.sin(np.pi * u_i)
        v_ang = ash_th + 3.6 * u_i
        v_rad = 1.35 * mid_s
        cx = (1.0 - u_i) * ash_pos[:, 0] + u_i * targ_x + v_rad * np.cos(v_ang) * 0.45
        cy = (1.0 - u_i) * ash_pos[:, 1] + u_i * targ_y + v_rad * np.sin(v_ang) * 0.45
        cz = (1.0 - u_i) * ash_pos[:, 2] + u_i * targ_z + 0.32 * mid_s

        pos[f, :, 0] = cx
        pos[f, :, 1] = cy
        pos[f, :, 2] = cz

        # Heat transitions from smoldering dark ash (0.08) -> blazing molten gold & ruby fire (1.0)!
        tw = 0.82 + 0.18 * np.sin(6.0 * om + swirl_ph)
        heat[f] = np.clip(0.08 + 0.92 * (u_i ** 0.85) * tw, 0.05, 1.0).astype(np.float32)

    seam_err = float(np.max(np.abs(pos[0] - pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        pos=pos,
        heat=heat,
        rise_pct=rise_pct,
        part_id=part_id,
        feather_size=feather_size,
        t_rise0=np.float32(T_RISE0),
        t_rise1=np.float32(T_RISE1),
        t_hold_end=np.float32(T_HOLD_END),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), {N_SHARDS}-feather 3D Golden Crystal Phoenix, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
