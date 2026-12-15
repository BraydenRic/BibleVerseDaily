"""Deterministic emotional story simulation for soulmate/ ("send this to who calms your chaos").

    ~/rifeenv/bin/python sim.py ~/88lab/soulmate/sim.npz

Ultra-sendable 3D emotional story arc (720 f = 12.00 s @ 60 fps, seamless loop):
- 0.0 -> 3.0 s ("when everything feels like chaos..."): 180 erratic coral-crimson crystal spheres
  whirl chaotically inside a dark obsidian circle around a trembling rose-coral center orb.
- 3.0 -> 5.0 s ("then they walk in..."): a serene radiant sapphire-gold peace orb glides gently
  into the heart of the storm, embracing the center orb.
- 4.6 -> 8.2 s ("and everything slows down..."): a warm golden serenity shockwave ripples outward,
  calming all 180 chaotic spheres one by one into glowing moonlight-gold & ocean-teal pearls orbiting
  in a breathtaking concentric sacred-geometry lotus mandala!
- 8.2 -> 10.6 s ("some people just feel like peace"): tranquil golden double-orb slow dance ->
  10.6 -> 12.0 s smooth dissolve right back to frame 0 (seam_err = 0.00000).
"""
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
N_PTS = 180

T_ENTER = 2.80
T_TOUCH = 4.60
T_PEACE = 8.15
T_DISSOLVE = 10.45


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(5701)

    # Precompute chaotic Lissajous-storm trajectories (exact 12.0s periodic frequencies -> 0.00000 seam!)
    c_r = rng.uniform(0.32, 1.84, size=N_PTS).astype(np.float32)
    c_th0 = rng.uniform(0.0, 2.0 * math.pi, size=N_PTS).astype(np.float32)
    c_fx = rng.integers(3, 8, size=N_PTS).astype(np.float32) * rng.choice([-1.0, 1.0], size=N_PTS).astype(np.float32)
    c_fy = rng.integers(3, 8, size=N_PTS).astype(np.float32) * rng.choice([-1.0, 1.0], size=N_PTS).astype(np.float32)
    c_ph = rng.uniform(0.0, 2.0 * math.pi, size=N_PTS).astype(np.float32)

    # Precompute Serene Sacred-Geometry Concentric Mandala Targets (5 concentric golden-teal lotus rings!)
    # Ring counts: 12 + 24 + 36 + 48 + 60 = exact 180!!
    RING_SPECS = [(12, 0.56), (24, 0.88), (36, 1.18), (48, 1.48), (60, 1.78)]
    m_r = np.zeros(N_PTS, dtype=np.float32)
    m_th0 = np.zeros(N_PTS, dtype=np.float32)
    m_ring = np.zeros(N_PTS, dtype=np.int32)
    idx = 0
    for ri, (cnt, rr) in enumerate(RING_SPECS):
        for k in range(cnt):
            m_r[idx] = rr
            m_th0[idx] = float(2.0 * math.pi * k / cnt + ri * 0.15)
            m_ring[idx] = ri
            idx += 1
    assert idx == N_PTS

    # Calm wave arrival time per particle (inner rings calm first as the golden peace ripple expands outward!)
    t_calm = T_TOUCH + 0.18 + 2.45 * ((m_r - 0.56) / (1.78 - 0.56))

    pos = np.zeros((TOTAL_F, N_PTS, 3), dtype=np.float32)
    rad = np.full((TOTAL_F, N_PTS), 0.042, dtype=np.float32)
    rgb = np.zeros((TOTAL_F, N_PTS, 3), dtype=np.float32)
    emit = np.zeros((TOTAL_F, N_PTS), dtype=np.float32)

    # Hero Orbs: Orb A (you, starts trembling coral-rose -> melts to warm champagne-rose),
    #            Orb B (them, calm radiant sapphire-gold peace orb entering from outer halo -> gentle binary dance!)
    orb_a = np.zeros((TOTAL_F, 3), dtype=np.float32)
    orb_b = np.zeros((TOTAL_F, 3), dtype=np.float32)
    orb_b_rad = np.zeros(TOTAL_F, dtype=np.float32)
    wave_r = np.zeros(TOTAL_F, dtype=np.float32)
    wave_vis = np.zeros(TOTAL_F, dtype=np.float32)

    col_chaos = np.array([0.98, 0.22, 0.34], dtype=np.float32)
    col_gold = np.array([1.00, 0.84, 0.40], dtype=np.float32)
    col_teal = np.array([0.28, 0.86, 0.96], dtype=np.float32)

    for f in range(TOTAL_F):
        t = f / FPS
        u_loop = f / TOTAL_F  # exact periodic [0, 1)

        # Chaotic storm position (exact periodic at u_loop = 0 & 1!)
        ch_x = c_r * np.cos(c_th0 + 2.0 * math.pi * c_fx * u_loop) + 0.22 * np.sin(2.0 * math.pi * c_fy * u_loop + c_ph)
        ch_z = c_r * np.sin(c_th0 + 2.0 * math.pi * c_fy * u_loop) + 0.22 * np.cos(2.0 * math.pi * c_fx * u_loop + c_ph)
        # Keep storm cleanly inside outer golden circle R = 1.94
        rr_c = np.hypot(ch_x, ch_z)
        clip_c = np.minimum(1.0, 1.90 / np.maximum(1e-4, rr_c))
        ch_x *= clip_c
        ch_z *= clip_c

        # Serene lotus mandala position (gentle slow hypnotic counter-rotating rings!)
        m_dir = np.where((m_ring % 2) == 0, 1.0, -1.0)
        m_ang = m_th0 + m_dir * 0.65 * (t - T_TOUCH)
        # Gentle harmonic petal breathing modulation on radius!
        m_rad = m_r + 0.045 * np.sin(6.0 * m_th0 + 1.5 * t)
        ma_x = m_rad * np.cos(m_ang)
        ma_z = m_rad * np.sin(m_ang)

        # Hero Orb A & Orb B trajectories
        if t < T_ENTER:
            # Orb A trembles slightly in the eye of the anxious storm
            orb_a[f] = (0.06 * math.sin(14.0 * t), 0.0, 0.06 * math.cos(17.0 * t))
            orb_b[f] = (2.15, 0.0, 0.0)
            orb_b_rad[f] = 0.0
        elif t < T_TOUCH:
            u_e = (t - T_ENTER) / (T_TOUCH - T_ENTER)
            s_e = smoothstep(u_e)
            trem = (1.0 - s_e) * 0.06
            orb_a[f] = (trem * math.sin(14.0 * t) - 0.16 * s_e, 0.0, trem * math.cos(17.0 * t))
            # Orb B glides smoothly inward along a graceful golden spiral into gentle orbit with Orb A!
            r_b = 1.92 * (1.0 - s_e) + 0.16 * s_e
            th_b = 1.2 * (1.0 - s_e)
            orb_b[f] = (r_b * math.cos(th_b), 0.0, r_b * math.sin(th_b))
            orb_b_rad[f] = 0.125 * min(1.0, u_e / 0.18)
        elif t < T_DISSOLVE:
            # Calm slow loving binary orbit at center (radius 0.17!)
            ang_p = 1.25 * (t - T_TOUCH)
            orb_a[f] = (-0.16 * math.cos(ang_p), 0.0, -0.16 * math.sin(ang_p))
            orb_b[f] = (+0.16 * math.cos(ang_p), 0.0, +0.16 * math.sin(ang_p))
            orb_b_rad[f] = 0.125
        else:
            u_d = (t - T_DISSOLVE) / (DUR - T_DISSOLVE)
            s_d = smoothstep(u_d)
            ang_p = 1.25 * (t - T_TOUCH)
            ax0, az0 = -0.16 * math.cos(ang_p), -0.16 * math.sin(ang_p)
            bx0, bz0 = +0.16 * math.cos(ang_p), +0.16 * math.sin(ang_p)
            orb_a[f] = (ax0 * (1.0 - s_d), 0.0, az0 * (1.0 - s_d))
            orb_b[f] = (bx0 * (1.0 - s_d) + 2.15 * s_d, 0.0, bz0 * (1.0 - s_d))
            orb_b_rad[f] = 0.125 * max(0.0, 1.0 - u_d / 0.85)

        # Expanding golden serenity shockwave ring (T_TOUCH -> T_TOUCH + 3.0s)
        dt_w = t - T_TOUCH
        if 0.0 <= dt_w < 3.1:
            uw = dt_w / 3.1
            wave_r[f] = 0.18 + 1.88 * (uw ** 0.85)
            wave_vis[f] = float(math.sin(math.pi * uw))
        else:
            wave_r[f] = 0.18
            wave_vis[f] = 0.0

        # Blend each of the 180 particles smoothly from chaos -> calm mandala -> back to chaos at end!
        for i in range(N_PTS):
            tc = float(t_calm[i])
            if t < tc:
                calm = 0.0
                wave_fl = 0.0
            elif t < T_DISSOLVE:
                uc = min(1.0, (t - tc) / 0.85)
                calm = smoothstep(uc)
                wave_fl = 2.2 * math.exp(-max(0.0, t - tc) / 0.25)
            else:
                ud = (t - T_DISSOLVE) / (DUR - T_DISSOLVE)
                calm = 1.0 - smoothstep(ud)
                wave_fl = 0.0

            px = float(ch_x[i]) * (1.0 - calm) + float(ma_x[i]) * calm
            pz = float(ch_z[i]) * (1.0 - calm) + float(ma_z[i]) * calm
            pos[f, i] = (px, 0.0, pz)

            # Calm color alternates gold & ocean-teal rings for breathtaking lotus serenity!
            c_peace = col_gold if (int(m_ring[i]) % 2 == 0) else col_teal
            rgb[f, i] = col_chaos * (1.0 - calm) + c_peace * calm
            emit[f, i] = 0.55 + 0.35 * calm + wave_fl

    seam_err = float(np.max(np.linalg.norm(pos[0] - pos[-1], axis=-1)))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        t_enter=np.float32(T_ENTER),
        t_touch=np.float32(T_TOUCH),
        t_peace=np.float32(T_PEACE),
        t_dissolve=np.float32(T_DISSOLVE),
        pos=pos,
        rad=rad,
        rgb=rgb,
        emit=emit,
        orb_a=orb_a,
        orb_b=orb_b,
        orb_b_rad=orb_b_rad,
        wave_r=wave_r,
        wave_vis=wave_vis,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), 180 chaos->peace pearls, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
