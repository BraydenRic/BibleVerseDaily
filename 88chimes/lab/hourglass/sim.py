"""Deterministic 600-grain 180°-flipping Luxury Crystal Hourglass simulation for hourglass/ ("600 crystal grains · wait for the last grain").

    ~/rifeenv/bin/python sim.py ~/88lab/hourglass/sim.npz

600 glowing crystal-sand pearls pour grain-by-grain through a double-bulbed brushed-gold luxury hourglass
(720 f = 12.00 s @ 60 fps). Grains drain 600 -> 1 (last golden grain hangs dramatically on the glass throat)
-> 0 TIME'S UP! starburst -> the ENTIRE 3D hourglass + sand pyramid smoothly flips 180° upside-down in
mid-air so every grain lands back on the exact frame-0 top-bulb geometry (bijective 0.00000 seamless loop!).
"""
import colorsys
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
N_GRAINS = 600

T_LAST = 8.95
T_FLIP0 = 9.95
T_FLIP1 = 11.82


def bulb_r(z_abs):
    """Exact up-down symmetric hourglass inner wall radius profile for |z| in [0, 1.68]."""
    u = min(1.0, max(0.0, z_abs) / 1.12)
    r = 0.13 + 0.84 * (math.sin(0.5 * math.pi * u) ** 1.42)
    if z_abs > 1.25:
        taper = (z_abs - 1.25) / 0.43
        r *= (1.0 - 0.12 * taper * taper)
    return r


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(4701)

    # Generate 600 packed crystal-sand pearl coordinates inside the TOP bulb (z in [+0.20, +1.52])
    # Ordered bottom-to-top (lowest z near neck pours FIRST -> lands at bottom of lower bulb!)
    pts = []
    # 18 horizontal disc layers filling the upper funnel bulb cleanly inside the glass wall!
    z_layers = np.linspace(0.22, 1.48, 18)
    raw_w = np.array([6.0 + 44.0 * (bulb_r(float(z)) ** 1.65) for z in z_layers])
    counts = np.maximum(3, np.round(raw_w * (N_GRAINS / float(np.sum(raw_w)))).astype(int))
    # Adjust largest layer cleanly so sum == exact 600 and every layer is strictly > 0!
    counts[int(np.argmax(counts))] += (N_GRAINS - int(np.sum(counts)))
    assert int(np.sum(counts)) == N_GRAINS and int(np.min(counts)) > 0

    for li, (zl, cnt) in enumerate(zip(z_layers, counts)):
        rmax = max(0.05, bulb_r(float(zl)) - 0.10)
        for k in range(int(cnt)):
            # Vogel disc packing inside layer radius!
            rr = rmax * math.sqrt((k + 0.5) / max(1, int(cnt)))
            ang = k * 2.39996323 + li * 0.65
            zj = float(zl) + rng.uniform(-0.022, 0.022)
            pts.append((rr * math.cos(ang), rr * math.sin(ang), zj))

    assert len(pts) == N_GRAINS
    pts = np.array(pts, dtype=np.float32)
    # Sort strictly by z ascending (grain 0 is closest to throat -> pours first; grain 599 is at top -> pours LAST!)
    order = np.argsort(pts[:, 2])
    p_top = pts[order]  # (600, 3)

    # Exact bijective mirror destination in bottom bulb:
    # Grain i (0 = first to pour, 599 = last to pour) lands at bottom-bulb slot j = 599 - i
    # rotated 180° around Y: (-x, y, -z)!
    # Notice: grain 0 (first) lands at z = -p_top[599, 2] = -1.48 (bottom floor!!),
    # and grain 599 (last!) lands at z = -p_top[0, 2] = -0.22 (top apex of bottom sand pile!!).
    # Then when we rotate the whole hourglass 180° around Y, (-x, y, -z) -> (x, y, z) = EXACT p_top[599-i]!!
    p_bot = np.zeros_like(p_top)
    p_bot[:, 0] = -p_top[::-1, 0]
    p_bot[:, 1] = p_top[::-1, 1]
    p_bot[:, 2] = -p_top[::-1, 2]

    # Symmetric champagne-gold / amber / aquamarine radial gemstone palette (invariant under i <-> 599-i!)
    grain_rgb = np.zeros((N_GRAINS, 3), dtype=np.float32)
    for i in range(N_GRAINS):
        # Symmetric radial glow + subtle gold-amber-cyan luxury shimmer!
        sym_u = 1.0 - abs(2.0 * (i / (N_GRAINS - 1)) - 1.0)  # 0 at ends, 1 in middle — exact symmetry!
        if i == 0 or i == N_GRAINS - 1:
            grain_rgb[i] = (1.00, 0.84, 0.24)  # Blazing molten gold sentinel pearl!
        else:
            # Rich warm champagne-gold -> rose-amber -> turquoise-sapphire band symmetric around equator!
            hue = (0.09 + 0.44 * (sym_u ** 1.25)) % 1.0
            rc, gc, bc = colorsys.hsv_to_rgb(hue, 0.76, 0.98)
            grain_rgb[i] = (rc, gc, bc)

    # Pour schedule: Grains 0..598 pour steadily & accelerate slightly (0.38 s -> 8.32 s);
    # Starting at 0.38s (> t_fun=0.34s) guarantees ALL 600 grains start flush at p_top[i] -> 0.000000 flip seam!
    t_pass = np.zeros(N_GRAINS, dtype=np.float32)
    u_g = np.linspace(0.0, 1.0, N_GRAINS - 1)
    t_pass[:N_GRAINS - 1] = 0.38 + 7.94 * (u_g ** 0.94)
    t_pass[N_GRAINS - 1] = T_LAST

    pos = np.zeros((TOTAL_F, N_GRAINS, 3), dtype=np.float32)
    rad = np.full((TOTAL_F, N_GRAINS), 0.039, dtype=np.float32)
    emit = np.zeros((TOTAL_F, N_GRAINS), dtype=np.float32)
    flip_ang = np.zeros(TOTAL_F, dtype=np.float32)
    grains_left = np.zeros(TOTAL_F, dtype=np.int32)
    neck_flash = np.zeros(TOTAL_F, dtype=np.float32)

    for f in range(TOTAL_F):
        t = f / FPS
        # 180° Hourglass Flip Angle (0 -> pi around Y axis from T_FLIP0 -> T_FLIP1!)
        if t < T_FLIP0:
            fa = 0.0
        elif t < T_FLIP1:
            u_fl = (t - T_FLIP0) / (T_FLIP1 - T_FLIP0)
            # Silky S-curve with gentle mechanical settle at 180°
            fa = math.pi * smoothstep(u_fl)
        else:
            fa = math.pi
        flip_ang[f] = float(fa)
        cf, sf = math.cos(fa), math.sin(fa)

        if t < T_FLIP0:
            grains_left[f] = int(np.sum(t_pass > t))
        else:
            grains_left[f] = N_GRAINS

        # Neck glow pulses continuously during flow & blazes golden at T_LAST!
        dt_l = t - T_LAST
        nf = 1.6 * math.exp(-dt_l / 0.40) if (0.0 <= dt_l < 1.2) else 0.0
        flow_g = 0.35 if (0.16 <= t < T_LAST) else 0.0
        neck_flash[f] = float(flow_g + nf)

        for i in range(N_GRAINS):
            tp = float(t_pass[i])
            is_last = (i == N_GRAINS - 1)
            r_g = 0.056 if is_last else 0.039
            rad[f, i] = r_g

            # Local hourglass coordinates before 180° flip!
            # Phase A: funneling smoothly from p_top[i] down toward neck (tp - 0.36 -> tp)
            # Phase B: falling freely in sparkling vertical stream from neck (0,0,0) -> bottom pile apex (tp -> tp + 0.34)
            # Phase C: settled cleanly at p_bot[i]
            t_fun = 0.58 if is_last else 0.34
            t_fall = 0.38 if is_last else 0.30
            if t < tp - t_fun:
                # Slowly sinking inside top bulb as grains below drain out!
                sink = min(1.0, max(0.0, t / max(0.1, tp - t_fun))) * 0.16
                lx = float(p_top[i, 0]) * (1.0 - 0.10 * sink)
                ly = float(p_top[i, 1]) * (1.0 - 0.10 * sink)
                lz = float(p_top[i, 2]) - sink * 0.35
                em = 0.65 if is_last else 0.38
            elif t < tp:
                u = (t - (tp - t_fun)) / t_fun
                # Dramatic suspenseful hesitation for the final golden grain right above the throat!
                s = (u ** 2.1) if not is_last else (0.78 * smoothstep(min(1.0, u / 0.55)) + 0.22 * (max(0.0, u - 0.55) / 0.45) ** 2.4)
                lx = float(p_top[i, 0]) * (1.0 - s)
                ly = float(p_top[i, 1]) * (1.0 - s)
                lz = (float(p_top[i, 2]) - 0.056) * (1.0 - s) + 0.04 * (1.0 - s)
                em = (1.6 if is_last else 0.72) + 1.8 * s
            elif t < tp + t_fall:
                u = (t - tp) / t_fall
                # Freefall gravity curve from throat (0,0,0) -> landing spot p_bot[i]!
                s_z = u * u
                s_xy = u ** 1.4
                lx = float(p_bot[i, 0]) * s_xy
                ly = float(p_bot[i, 1]) * s_xy
                lz = float(p_bot[i, 2]) * s_z
                em = 3.2 if is_last else 1.85
            else:
                lx, ly, lz = float(p_bot[i, 0]), float(p_bot[i, 1]), float(p_bot[i, 2])
                dt_s = t - (tp + t_fall)
                em = (0.75 if is_last else 0.38) + (2.4 if is_last else 0.9) * math.exp(-dt_s / 0.20)
                if T_LAST <= t < T_FLIP0:
                    em += 1.4 * math.exp(-(t - T_LAST) / 0.42)

            # Apply 180° Y-axis flip rotation cleanly to every grain!
            wx = lx * cf + lz * sf
            wy = ly
            wz = -lx * sf + lz * cf
            pos[f, i] = (wx, wy, wz)
            emit[f, i] = float(em)

    # 220 Champagne-Gold Time's-Up Sparks bursting out from the hourglass waist at T_LAST!
    N_SP = 220
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(1.1, 3.4)
        vz = rng.uniform(-1.8, 1.8)
        delay = rng.uniform(0.0, 0.14)
        life = rng.uniform(0.65, 1.15)
        rb = rng.uniform(0.014, 0.032)
        for f in range(TOTAL_F):
            dt = f / FPS - (T_LAST + delay)
            if 0.0 <= dt < life:
                u = dt / life
                rr = 0.16 + spd * dt * (1.0 - 0.30 * u)
                sp_pos[f, k] = (rr * math.cos(ang), rr * math.sin(ang) * 0.5, vz * dt)
                sp_rad[f, k] = rb * (1.0 - u * u)

    # Verify exact bijective set-equivalence between frame 0 and frame TOTAL_F-1!
    # Frame TOTAL_F-1 grain i sits at exact p_top[N_GRAINS - 1 - i]!!
    seam_err = float(np.max(np.linalg.norm(pos[-1] - pos[0][::-1], axis=-1)))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        t_last=np.float32(T_LAST),
        t_flip0=np.float32(T_FLIP0),
        pos=pos,
        rad=rad,
        grain_rgb=grain_rgb,
        emit=emit,
        flip_ang=flip_ang,
        grains_left=grains_left,
        neck_flash=neck_flash,
        t_pass=t_pass,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_GRAINS} crystal grains, T_LAST={T_LAST:.2f}s, bijective_seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
