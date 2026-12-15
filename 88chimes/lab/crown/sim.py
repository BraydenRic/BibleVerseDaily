"""Deterministic emotional assembly sim for crown/ — Milestone #70: "send this to who deserves their crown".

    ~/rifeenv/bin/python sim.py <out.npz>

4th ultra-sendable emotional viral masterpiece:
- 288 luminous gold, diamond, ruby & sapphire faceted crystal shards begin scattered in a dim, heavy
  midnight storm ("they carried so much quietly...")
- Rising in an uplifting golden vortex ("without ever asking for credit..."), all 288 shards snap
  magnetically into an unmistakable 3D SCULPTED ROYAL CROWN (golden circlet band + 8 soaring fleur-de-lis
  golden spires + 8 royal ruby/sapphire/emerald bezel jewels + 8 blazing diamond spire pearls!)
- Holds in radiant rotating glory ("you deserve your crown") before gracefully dispersing back to
  stardust for an exact 0.000000 seamless loop!
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

T_RISE0 = 0.70
T_LOCK1 = 7.40
T_HOLD1 = 10.35

# Build exact 3D Royal Crown target geometry (288 crisp jewel & brushed-gold lattice shards!)
def build_crown_targets():
    pts = []
    cols = []
    rads = []
    order_key = []  # controls bottom-to-top regal assembly sequence!

    GOLD_RICH = np.array([1.00, 0.80, 0.28], dtype=np.float32)
    GOLD_WARM = np.array([1.00, 0.88, 0.44], dtype=np.float32)
    RUBY      = np.array([1.00, 0.18, 0.42], dtype=np.float32)
    SAPPHIRE  = np.array([0.22, 0.62, 1.00], dtype=np.float32)
    DIAMOND   = np.array([0.94, 0.98, 1.00], dtype=np.float32)
    EMERALD   = np.array([0.16, 0.96, 0.62], dtype=np.float32)

    R_BASE = 1.18
    Z_BOT = -0.62

    # 1. Lower & Upper Royal Gold Circlet Rings (2 x 48 = 96 gold shards!)
    for ring_i, (zr, rr, sz) in enumerate([(Z_BOT, R_BASE, 0.068), (Z_BOT + 0.36, R_BASE * 1.04, 0.066)]):
        for k in range(48):
            a = 2.0 * math.pi * k / 48.0
            pts.append((rr * math.cos(a), rr * math.sin(a), zr))
            cols.append(GOLD_RICH if (k % 2 == 0) else GOLD_WARM)
            rads.append(sz)
            order_key.append(0.05 + 0.20 * ring_i + 0.15 * (k / 48.0))

    # 2. Middle Band Filigree Lattice & 8 Large Royal Crown Gemstones (32 gold + 8 big jewels = 40!)
    for k in range(40):
        a = 2.0 * math.pi * k / 40.0
        rr = R_BASE * 1.02
        zm = Z_BOT + 0.18
        if k % 5 == 0:
            j_idx = k // 5
            gem_c = [RUBY, SAPPHIRE, EMERALD, RUBY, SAPPHIRE, EMERALD, RUBY, SAPPHIRE][j_idx]
            pts.append((rr * 1.06 * math.cos(a), rr * 1.06 * math.sin(a), zm))
            cols.append(gem_c)
            rads.append(0.115)  # oversized gleaming royal crown bezel jewels!
            order_key.append(0.68 + 0.02 * j_idx)
        else:
            pts.append((rr * math.cos(a), rr * math.sin(a), zm))
            cols.append(GOLD_RICH)
            rads.append(0.058)
            order_key.append(0.28 + 0.14 * (k / 40.0))

    # 3. 8 Sweeping Sculpted Gothic Crown Arches / Spires (8 spires x 14 shards = 112 gold shards!)
    for sp in range(8):
        a0 = 2.0 * math.pi * sp / 8.0
        a_l = a0 - 0.30
        a_r = a0 + 0.30
        # Tall front/back/side hero spires alternate gracefully with secondary crown peaks!
        h_peak = 1.08 if (sp % 2 == 0) else 0.84
        for side_a in (a_l, a_r):
            for st in range(7):
                u = (st + 1) / 7.0
                ang = side_a * (1.0 - u) + a0 * u
                rr = R_BASE * (1.04 + 0.18 * u)  # flares majestically outward like a true royal crown!
                zz = Z_BOT + 0.36 + h_peak * (u ** 0.88)
                pts.append((rr * math.cos(ang), rr * math.sin(ang), zz))
                cols.append(GOLD_WARM if u > 0.6 else GOLD_RICH)
                rads.append(0.056 * (1.05 - 0.25 * u))
                order_key.append(0.42 + 0.32 * u + 0.04 * (sp / 8.0))

    # 4. 8 Blazing Diamond Crown-Peak Orbs sitting atop every golden spire (8!)
    for sp in range(8):
        a0 = 2.0 * math.pi * sp / 8.0
        h_peak = 1.08 if (sp % 2 == 0) else 0.84
        rr = R_BASE * 1.24
        zz = Z_BOT + 0.36 + h_peak + 0.12
        pts.append((rr * math.cos(a0), rr * math.sin(a0), zz))
        cols.append(DIAMOND)
        rads.append(0.118 if (sp % 2 == 0) else 0.092)
        order_key.append(0.84 + 0.015 * sp)

    # 5. 32 Floating Royal Starlight Halo Motes orbiting the crowned crest (32!) -> Total = 96+40+112+8+32 = 288!
    for k in range(32):
        a = 2.0 * math.pi * k / 32.0
        rr = R_BASE * 1.46 + 0.12 * math.sin(k * 2.5)
        zz = Z_BOT + 0.85 + 0.34 * math.cos(k * 1.7)
        pts.append((rr * math.cos(a), rr * math.sin(a), zz))
        cols.append(GOLD_WARM if (k % 2 == 0) else DIAMOND)
        rads.append(0.032)
        order_key.append(0.90 + 0.08 * (k / 32.0))

    return (
        np.array(pts, dtype=np.float32),
        np.array(cols, dtype=np.float32),
        np.array(rads, dtype=np.float32),
        np.array(order_key, dtype=np.float32),
    )


def main():
    rng = np.random.default_rng(8870)
    out_path = sys.argv[1]

    tgt_pos, tgt_rgb, tgt_rad, order_key = build_crown_targets()
    N = len(tgt_pos)  # 288

    # Initial heavy dark scattered storm cloud (dim charcoal-ember shards drifting low & chaotic!)
    start_pos = np.zeros((N, 3), dtype=np.float32)
    storm_axis = np.zeros((N, 3), dtype=np.float32)
    storm_spd = rng.uniform(1.0, 2.0, size=N).astype(np.float32)
    storm_ph = rng.uniform(0, 2 * math.pi, size=N).astype(np.float32)
    for i in range(N):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.35, 1.92)
        z = rng.uniform(-1.35, 0.85)
        start_pos[i] = (r * math.cos(a), r * math.sin(a) * 0.72, z)
        storm_axis[i] = (rng.uniform(-0.22, 0.22), rng.uniform(-0.18, 0.18), rng.uniform(-0.20, 0.20))

    dim_rgb = np.array([0.24, 0.28, 0.38], dtype=np.float32)

    pos = np.zeros((TOTAL, N, 3), dtype=np.float32)
    rgb = np.zeros((TOTAL, N, 3), dtype=np.float32)
    rad = np.zeros((TOTAL, N), dtype=np.float32)
    emit = np.zeros((TOTAL, N), dtype=np.float32)
    phase_code = np.zeros(TOTAL, dtype=np.int32)

    # Tilt crown elegantly toward camera (+20 deg around X) while gently rotating around Z!
    tx = math.radians(18.0)
    ctx, stx = math.cos(tx), math.sin(tx)

    # Individual arrival schedule for each shard from T_RISE0 -> T_LOCK1
    t_arr_start = T_RISE0 + (T_LOCK1 - T_RISE0 - 1.45) * order_key
    t_arr_end = t_arr_start + 1.45

    for f in range(TOTAL):
        t = f / FPS
        frac = f / TOTAL
        # Exact 2*pi periodic crown yaw rotation!
        yaw = 2.0 * math.pi * frac
        cy, sy = math.cos(yaw), math.sin(yaw)

        if t < 2.80:
            phase_code[f] = 0  # "they carried so much quietly..."
        elif t < 6.40:
            phase_code[f] = 1  # "without ever asking for credit..."
        elif t < T_HOLD1:
            phase_code[f] = 2  # "YOU DESERVE YOUR CROWN"
        else:
            phase_code[f] = 3  # gentle loop dissolve

        # Smooth fade back to scattered storm between T_HOLD1 -> DUR (exact 0.000000 loop!)
        dis_u = 0.0
        if t > T_HOLD1:
            u_d = (t - T_HOLD1) / (DUR - T_HOLD1)
            dis_u = u_d * u_d * (3.0 - 2.0 * u_d)

        for i in range(N):
            # Periodic chaotic storm drift at frame f (exact same at f=0 and f=TOTAL!)
            w_st = 2.0 * math.pi * frac * round(float(storm_spd[i])) + float(storm_ph[i])
            p_storm = start_pos[i] + np.array([
                float(storm_axis[i, 0]) * math.sin(w_st),
                float(storm_axis[i, 1]) * math.cos(w_st),
                float(storm_axis[i, 2]) * math.sin(w_st * 1.0 + 0.7),
            ], dtype=np.float32)

            # Target rotated 3D crown position (yaw around Z, then graceful tilt around X!)
            tx0, ty0, tz0 = float(tgt_pos[i, 0]), float(tgt_pos[i, 1]), float(tgt_pos[i, 2])
            rx = tx0 * cy - ty0 * sy
            ry = tx0 * sy + ty0 * cy
            rz = tz0
            # Tilt X
            ry2 = ry * ctx - rz * stx
            rz2 = ry * stx + rz * ctx
            p_crown = np.array([rx, ry2, rz2 - 0.10], dtype=np.float32)

            # Assembly blend s in [0, 1]
            if t <= t_arr_start[i]:
                s = 0.0
            elif t < t_arr_end[i]:
                u = (t - float(t_arr_start[i])) / (float(t_arr_end[i]) - float(t_arr_start[i]))
                s = u * u * (3.0 - 2.0 * u)
            else:
                s = 1.0

            # Multiply by (1 - dis_u) during gentle reset!
            s_eff = s * (1.0 - dis_u)

            # Graceful upward swirling vortex arc while mid-flight!
            swirl = math.sin(math.pi * s_eff)
            p_mid = p_storm * (1.0 - s_eff) + p_crown * s_eff
            if swirl > 0.01:
                ang_sw = 1.35 * swirl
                cs, ss = math.cos(ang_sw), math.sin(ang_sw)
                p_mid[0], p_mid[1] = p_mid[0] * cs - p_mid[1] * ss, p_mid[0] * ss + p_mid[1] * cs
                p_mid[2] += 0.22 * swirl

            pos[f, i] = p_mid
            # Transition from muted obsidian-slate storm -> blazing royal gold, ruby, sapphire & diamond!
            rgb[f, i] = dim_rgb * (1.0 - s_eff) + tgt_rgb[i] * s_eff
            rad[f, i] = float(tgt_rad[i]) * (0.68 + 0.32 * s_eff)
            # Crown ignition flash right as each shard locks in + radiant royal aura at T_LOCK1!
            lock_flash = 0.0
            if t >= float(t_arr_end[i]) and t < T_HOLD1:
                lock_flash = 4.2 * math.exp(-(t - float(t_arr_end[i])) * 3.5)
            royal_glow = 2.4 * (1.0 - dis_u) if t >= T_LOCK1 else 0.0
            is_gem = (i >= 248) or (96 <= i < 136 and (i - 96) % 5 == 0)
            emit[f, i] = 0.35 * (1.0 - s_eff) + (1.6 + (1.8 if is_gem else 0.4) + lock_flash + royal_glow) * s_eff

    seam_err = float(np.max(np.abs(pos[0] - pos[-1]))) + float(np.max(np.abs(rad[0] - rad[-1])))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        pos=pos,
        rgb=rgb,
        rad=rad,
        emit=emit,
        phase_code=phase_code,
        t_rise0=T_RISE0,
        t_lock1=T_LOCK1,
        t_hold1=T_HOLD1,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {N} Royal Crown jewel shards, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
