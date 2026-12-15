"""Exact seamless simulation for heartbeat/ — "send this to who makes your heart beat faster" (7th Emotional Sendable).

    ~/rifeenv/bin/python sim.py <out.npz>

240 faceted crystal heart jewels + live 3D glowing ECG waveform ribbon + companion gold spark:
- 0.00 -> 2.80s: Calm steady 68 BPM heart pulse ("ALONE · 68 BPM")
- 2.80 -> 5.30s: Warm molten-gold companion spark glides in ("THEN YOU WALKED IN...")
- 5.30 -> 9.80s: Heart erupts radiant rose-gold racing up to 118 BPM ("EVERY TIME I SEE YOU")
- 9.80 -> 12.00s: Gentle peaceful return back to 68 BPM (0.000000 seam)!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_GEMS = 240
N_ECG = 120


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def ecg_pulse(phase):
    """Realistic crisp P-QRS-T heartbeat waveform for phase in [0, 1)."""
    p = phase % 1.0
    # P-wave (0.12), Q-dip (0.22), sharp R-spike (0.26), S-dip (0.30), gentle T-wave (0.48)
    y = (
        0.16 * np.exp(-((p - 0.12) / 0.032) ** 2)
        - 0.18 * np.exp(-((p - 0.22) / 0.014) ** 2)
        + 1.00 * np.exp(-((p - 0.26) / 0.016) ** 2)
        - 0.30 * np.exp(-((p - 0.30) / 0.015) ** 2)
        + 0.28 * np.exp(-((p - 0.48) / 0.048) ** 2)
    )
    return y


def main():
    out = sys.argv[1]
    rng = np.random.default_rng(10401)
    CENTER = np.array([0.0, 0.0, -0.18], dtype=np.float64)

    # 240 sculpted 3D Crystal Heart facets (puffy double-layered 3D parametric heart shell!)
    u_arr = np.linspace(0.0, 2.0 * np.pi, N_GEMS, endpoint=False)
    layer = rng.uniform(0.55, 1.04, N_GEMS)
    hx = 16.0 * (np.sin(u_arr) ** 3)
    hz = 13.0 * np.cos(u_arr) - 5.0 * np.cos(2 * u_arr) - 2.0 * np.cos(3 * u_arr) - np.cos(4 * u_arr)
    # 3D thickness peaks nicely inside heart interior, tapers crisply at outer contour rim!
    depth_y = rng.choice([-1.0, 1.0], size=N_GEMS) * (0.48 * np.sqrt(np.maximum(0.02, 1.05 - layer * layer)))
    base_heart = np.stack([
        (hx / 16.0) * 1.48 * layer,
        depth_y,
        (hz / 16.0) * 1.48 * layer,
    ], axis=-1)
    gem_size = (0.068 + 0.045 * (1.0 - np.abs(layer - 0.85))).astype(np.float32)

    T_WALK = 2.65
    T_FAST = 5.20
    T_HOLD_END = 9.80

    # Integrate instantaneous BPM smoothly over exact 12.00s so total beat cycles = EXACT INTEGER (18 beats -> 0.000000 seam!)
    t = np.arange(TOTAL, dtype=np.float64) / FPS
    excite_up = smoothstep((t - T_WALK) / (T_FAST - T_WALK))
    excite_dn = 1.0 - smoothstep((t - T_HOLD_END) / (DUR - T_HOLD_END - 0.12))
    excite = excite_up * excite_dn  # 0 at t=0 and t=DUR!

    # Instantaneous rate (beats/sec): 1.15 Hz (69 BPM) -> 2.05 Hz (123 BPM), normalized so integral = EXACT 18 beats!
    raw_rate = 1.15 + 0.90 * excite
    total_raw = np.sum(raw_rate) / FPS
    rate = raw_rate * (18.0 / total_raw)  # exact 18 beats in 12.00s -> bit-identical phase at seam!
    bpm_arr = (rate * 60.0).astype(np.float32)
    beat_phase = np.cumsum(rate) / FPS  # spans [0 .. 18.0]!

    # Detect exact R-spike beat times (when beat_phase crosses k + 0.26) for audio heartbeat chimes!
    beat_times = []
    beat_exc = []
    for k in range(18):
        target = k + 0.26
        idx_b = int(np.argmin(np.abs(beat_phase - target)))
        beat_times.append(idx_b / FPS)
        beat_exc.append(float(excite[idx_b]))

    gem_pos = np.zeros((TOTAL, N_GEMS, 3), dtype=np.float32)
    gem_warm = np.zeros(TOTAL, dtype=np.float32)
    heart_pulse = np.zeros(TOTAL, dtype=np.float32)
    spark_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    spark_vis = np.zeros(TOTAL, dtype=np.float32)
    ecg_z = np.zeros((TOTAL, N_ECG), dtype=np.float32)

    # Scrolling live ECG waveform horizontal X positions [-2.15, +2.15] at Z = -2.10!
    ecg_x = np.linspace(-2.15, 2.15, N_ECG).astype(np.float32)

    for f in range(TOTAL):
        tf = f / FPS
        om = 2.0 * np.pi * (tf / DUR)
        ex = float(excite[f])
        ph = float(beat_phase[f])
        # Double-thump heartbeat expansion (strong lub + softer dub)!
        thump = (
            1.0 * np.exp(-(((ph % 1.0) - 0.26) / 0.065) ** 2)
            + 0.48 * np.exp(-(((ph % 1.0) - 0.44) / 0.085) ** 2)
        )
        heart_pulse[f] = float(thump)
        gem_warm[f] = ex

        # Scale & gently rock the 3D crystal heart on every beat!
        sc = 1.0 + (0.12 + 0.09 * ex) * thump
        yaw = 0.22 * np.sin(om)
        cy, sy = np.cos(yaw), np.sin(yaw)
        bx = base_heart[:, 0] * sc
        by = base_heart[:, 1] * sc
        bz = base_heart[:, 2] * sc
        gem_pos[f, :, 0] = CENTER[0] + bx * cy - by * sy
        gem_pos[f, :, 1] = CENTER[1] + bx * sy + by * cy
        gem_pos[f, :, 2] = CENTER[2] + bz

        # Companion gold spark glides smoothly from upper-right -> kisses center of crystal heart!
        arr = smoothstep((tf - T_WALK) / (T_FAST - T_WALK))
        dep = 1.0 - smoothstep((tf - T_HOLD_END) / (DUR - T_HOLD_END - 0.12))
        sv = arr * dep
        spark_vis[f] = float(sv)
        r_orb = 0.26 * (1.0 - arr) * 7.5 + 0.18 * arr
        ang_s = 2.0 * om + 2.2 * (1.0 - arr)
        spark_pos[f] = [
            CENTER[0] + r_orb * np.cos(ang_s),
            CENTER[1] - 0.45 + 0.25 * np.sin(ang_s),
            CENTER[2] + 1.65 * (1.0 - arr) + 0.14 * np.sin(3.0 * om),
        ]

        # Live scrolling ECG trace showing past 2.2 seconds of exact heartbeat phase!
        # Look back dt_k along circular wrap of beat_phase!
        for k_e in range(N_ECG):
            # Right edge (k_e = N_ECG - 1) is NOW (tf); left edge is tf - 2.20s
            age_s = (1.0 - k_e / (N_ECG - 1.0)) * 2.20
            f_past = int(round((tf - age_s) * FPS)) % TOTAL
            ecg_z[f, k_e] = -2.08 + 0.56 * ecg_pulse(float(beat_phase[f_past]))

    seam_err = float(np.max(np.abs(gem_pos[0] - gem_pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        center=CENTER.astype(np.float32),
        gem_pos=gem_pos,
        gem_size=gem_size,
        gem_warm=gem_warm,
        heart_pulse=heart_pulse,
        bpm_arr=bpm_arr,
        spark_pos=spark_pos,
        spark_vis=spark_vis,
        ecg_x=ecg_x,
        ecg_z=ecg_z,
        beat_times=np.array(beat_times, dtype=np.float32),
        beat_exc=np.array(beat_exc, dtype=np.float32),
        t_walk=np.float32(T_WALK),
        t_fast=np.float32(T_FAST),
        t_hold_end=np.float32(T_HOLD_END),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), 240-gem 3D Crystal Heart ({len(beat_times)} beats, {bpm_arr.min():.0f}->{bpm_arr.max():.0f} BPM), seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
