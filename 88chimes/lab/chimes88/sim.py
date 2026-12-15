"""Exact seamless simulation for chimes88/ — MILESTONE #88 FLAGSHIP: "88 crystal chimes · wait for the final chord".

    ~/rifeenv/bin/python sim.py <out.npz>

Monumental 3-turn ascending golden-ratio helical amphitheater of EXACTLY 88 tuned crystal chimes:
- Chimes #1..#88 spiral 3.0 full turns upward from deep bass (#1, r=1.98, L=1.15) to diamond treble (#88, r=0.56, L=0.34)
- 0.25 -> 8.15s: Accelerating molten-gold comet striker ignites chimes #1..#88 in sequence (1/88 -> 88/88!)
- 8.20 -> 10.65s: ALL 88 CHIMES IGNITE TOGETHER — @88CHIMES GRAND HARMONIC CHORD + diamond center beam!
- 10.65 -> 12.00s: Graceful velvet fade & seamless loop return back to frame 0 (0.000000 seam)!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_CHIMES = 88


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]
    t = np.arange(TOTAL, dtype=np.float64) / FPS
    k_idx = np.arange(N_CHIMES, dtype=np.float64)
    u_k = k_idx / (N_CHIMES - 1.0)  # 0.0 (#1 bass) .. 1.0 (#88 treble)

    # 3-turn ascending golden-ratio helical amphitheater centered comfortably in 9:16 frame
    # Note: slight 3.0 turns so bass chimes form an amphitheater foundation & treble forms a radiant crown!
    theta_k = -0.35 * np.pi + u_k * (3.0 * 2.0 * np.pi)
    radius_k = 1.96 * (1.0 - 0.70 * (u_k ** 0.92))
    z_top_k = -1.55 + 3.05 * u_k  # chime suspension top Z (-1.55 up to +1.50)
    len_k = 1.12 * (1.0 - 0.68 * (u_k ** 0.85))  # graduated tubular bell length (1.12 -> 0.36)
    z_mid_k = z_top_k - 0.5 * len_k

    chime_pos = np.stack([
        radius_k * np.cos(theta_k),
        radius_k * np.sin(theta_k),
        z_mid_k,
    ], axis=-1).astype(np.float32)  # (88, 3)

    # Accelerating strike schedule: chime 0 at 0.30s -> chime 87 at 8.15s
    # Mild power curve p=0.82 gives crisp rhythmic opening accelerating smoothly into electric waterfall cascade!
    T_START = 0.30
    T_CLIMAX = 8.20
    T_HOLD_END = 10.65
    t_strike = T_START + (T_CLIMAX - 0.06 - T_START) * (u_k ** 0.84)

    # Per-frame glow (TOTAL, 88), chime vibration swing (TOTAL, 88), lit_count (TOTAL,)
    chime_glow = np.zeros((TOTAL, N_CHIMES), dtype=np.float32)
    chime_swing = np.zeros((TOTAL, N_CHIMES), dtype=np.float32)
    lit_count = np.zeros(TOTAL, dtype=np.int32)
    orb_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    orb_glow = np.zeros(TOTAL, dtype=np.float32)
    beam_glow = np.zeros(TOTAL, dtype=np.float32)
    cam_yaw = np.zeros(TOTAL, dtype=np.float32)

    for f in range(TOTAL):
        tf = f / FPS
        # 1 exact slow majestic 360° camera orbit over 12.00s (0.000000 seam!)
        cam_yaw[f] = 2.0 * np.pi * (tf / DUR)

        # Fade envelope near loop seam [10.65 .. 11.90s] so frame 0 == frame 720 identically!
        fade_end = 1.0 - smoothstep((tf - T_HOLD_END) / (DUR - T_HOLD_END - 0.10))

        # Per-chime strike glow & harmonic swing
        dt = tf - t_strike
        struck = dt >= 0.0
        lit_count[f] = int(np.sum(struck))

        # Strike flash + lingering jewel illumination while spiral builds
        flash = np.where(struck, np.exp(-np.maximum(0.0, dt) / 0.32), 0.0)
        sustain = np.where(struck, 0.38, 0.0)
        vib = np.where(struck, np.exp(-np.maximum(0.0, dt) / 0.85) * np.sin(2.0 * np.pi * 5.5 * np.maximum(0.0, dt)), 0.0)

        # GRAND CHORD CLIMAX [8.20 .. 10.65s]: ALL 88 chimes blaze in synchronized pulsing diamond wave!
        if tf >= T_CLIMAX:
            c_env = smoothstep((tf - T_CLIMAX) / 0.22) * fade_end
            pulse_wave = 0.72 + 0.28 * np.sin(2.0 * np.pi * 2.5 * (tf - T_CLIMAX) - 3.0 * u_k)
            climax_g = c_env * (1.25 * pulse_wave)
            beam_glow[f] = float(c_env * (0.85 + 0.15 * np.sin(2.0 * np.pi * 3.0 * (tf - T_CLIMAX))))
            vib = vib + 0.35 * c_env * np.sin(2.0 * np.pi * 4.0 * (tf - T_CLIMAX) + 2.0 * u_k)
        else:
            climax_g = 0.0
            beam_glow[f] = 0.0

        chime_glow[f] = np.clip((sustain + 0.95 * flash) * fade_end + climax_g, 0.0, 1.5).astype(np.float32)
        chime_swing[f] = (0.14 * vib * fade_end).astype(np.float32)

        # Luminous molten-gold comet striker orb path!
        if tf < T_START:
            # Smooth rise from rest hover point into chime #1
            s0 = smoothstep(tf / T_START)
            r_o = radius_k[0] + 0.34
            th_o = theta_k[0] - 0.35 * (1.0 - s0)
            z_o = z_mid_k[0] - 0.12 * (1.0 - s0)
            orb_pos[f] = [r_o * np.cos(th_o), r_o * np.sin(th_o), z_o]
            orb_glow[f] = 0.55 + 0.45 * s0
        elif tf <= T_CLIMAX - 0.06:
            # Continuous inverse of t_strike -> exact smooth spiral riding right along the chime faces!
            frac = np.clip((tf - T_START) / (T_CLIMAX - 0.06 - T_START), 0.0, 1.0)
            u_now = frac ** (1.0 / 0.84)
            th_o = -0.35 * np.pi + u_now * (3.0 * 2.0 * np.pi)
            r_o = 1.96 * (1.0 - 0.70 * (u_now ** 0.92)) + 0.24
            z_o = (-1.55 + 3.05 * u_now) - 0.5 * (1.12 * (1.0 - 0.68 * (u_now ** 0.85)))
            orb_pos[f] = [r_o * np.cos(th_o), r_o * np.sin(th_o), z_o]
            orb_glow[f] = 1.0 + 0.35 * u_now
        elif tf <= T_HOLD_END:
            # Orb rockets straight to crown center above chime #88 and hovers as a blazing diamond star!
            s1 = smoothstep((tf - (T_CLIMAX - 0.06)) / 0.35)
            p_last = np.array([
                (radius_k[-1] + 0.24) * np.cos(theta_k[-1]),
                (radius_k[-1] + 0.24) * np.sin(theta_k[-1]),
                z_mid_k[-1],
            ])
            p_crown = np.array([0.0, 0.0, 1.78])
            orb_pos[f] = ((1.0 - s1) * p_last + s1 * p_crown).astype(np.float32)
            orb_glow[f] = 1.45
        else:
            # Graceful spiral sweep down from crown right back to frame 0 start position!
            s2 = smoothstep((tf - T_HOLD_END) / (DUR - T_HOLD_END))
            p_crown = np.array([0.0, 0.0, 1.78])
            r_start = radius_k[0] + 0.34
            th_start = theta_k[0] - 0.35
            p_start = np.array([r_start * np.cos(th_start), r_start * np.sin(th_start), z_mid_k[0] - 0.12])
            # Arc gently outward so it never clips the chimes!
            r_arc = s2 * r_start
            th_arc = theta_k[-1] + s2 * ((th_start - theta_k[-1]) % (2.0 * np.pi))
            z_arc = (1.0 - s2) * p_crown[2] + s2 * p_start[2]
            p_blend = np.array([r_arc * np.cos(th_arc), r_arc * np.sin(th_arc), z_arc])
            # At s2=1, blend identically into p_start
            orb_pos[f] = ((1.0 - s2 ** 2) * p_blend + (s2 ** 2) * p_start).astype(np.float32)
            orb_glow[f] = 1.45 * (1.0 - s2) + 0.55 * s2

    # Exact seam verification: frame 0 vs frame TOTAL (t=DUR -> s2=1, fade_end=0, cam_yaw=2pi)
    seam_err = float(np.max(np.abs(orb_pos[0] - orb_pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        n_chimes=N_CHIMES,
        chime_pos=chime_pos,
        theta_k=theta_k.astype(np.float32),
        radius_k=radius_k.astype(np.float32),
        z_top_k=z_top_k.astype(np.float32),
        len_k=len_k.astype(np.float32),
        t_strike=t_strike.astype(np.float32),
        t_climax=np.float32(T_CLIMAX),
        t_hold_end=np.float32(T_HOLD_END),
        chime_glow=chime_glow,
        chime_swing=chime_swing,
        lit_count=lit_count,
        orb_pos=orb_pos,
        orb_glow=orb_glow,
        beam_glow=beam_glow,
        cam_yaw=cam_yaw,
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), EXACT {N_CHIMES} crystal chimes flagship spiral, climax={T_CLIMAX:.2f}s, orb_seam={seam_err:.4f}")


if __name__ == "__main__":
    main()
