"""Simulation for golden/ — "changing the angle by 0.1°" (260-Crystal Golden Angle 137.508° Phyllotaxis!).

    ~/rifeenv/bin/python sim.py <out.npz>

260 beveled luminous crystal seeds placed by Vogel's phyllotaxis formula (r_k = c*sqrt(k),
theta_k = k * angle) on a sculpted 3D domed astrolabe medallion:
- 0.00–7.80 s: angle sweeps smoothly from 136.70° -> 137.508°, twisting through surreal
  rational spoke pinwheels before locking into nature's exact 13/21/34 Fibonacci spirals!
- 7.80–10.35 s: locked at exact 137.508° ("THE GOLDEN ANGLE!") with radial golden harmonic wave!
- 10.35–12.00 s: smooth ease back to 136.70° -> exact 0.0000 loop seam!
"""
import colorsys
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720       # 12.00 s exact!
DUR = TOTAL_F / FPS
N_SEEDS = 260
ANG_START = 136.70
ANG_GOLDEN = 360.0 / (((1.0 + math.sqrt(5.0)) / 2.0) ** 2)   # 137.507764... deg!


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def main():
    out = sys.argv[1]
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    T_LOCK = 7.80
    T_BACK = 10.35

    angles = np.zeros(TOTAL_F, dtype=np.float32)
    lock_glow = np.zeros(TOTAL_F, dtype=np.float32)

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        if t < T_LOCK:
            u = t / T_LOCK
            # Ease gently into 137.508° so the final 0.25° lock-in feels mesmerizing and tactile!
            s = 1.0 - ((1.0 - u) ** 1.55)
            angles[f] = ANG_START + (ANG_GOLDEN - ANG_START) * s
            lock_glow[f] = 0.0
        elif t < T_BACK:
            angles[f] = ANG_GOLDEN
            dt_l = t - T_LOCK
            lock_glow[f] = float(min(1.0, dt_l / 0.45))
        else:
            u = float(smoothstep((t - T_BACK) / (DUR - T_BACK)))
            angles[f] = ANG_GOLDEN + (ANG_START - ANG_GOLDEN) * u
            lock_glow[f] = float(max(0.0, 1.0 - (t - T_BACK) / 0.45))

    # Precompute 3D seed positions, radii, base jewel RGB, and per-frame radial ripple glow!
    k_idx = np.arange(1, N_SEEDS + 1, dtype=np.float32)
    r_norm = np.sqrt(k_idx / N_SEEDS)          # 0..1 radial coordinate
    r_world = 0.08 + 1.82 * r_norm             # 0.08..1.90 world radius
    # Sculpted 3D domed medallion profile + sleek graded crystal bead sizes (smaller core -> jewel outer!)
    y_dome = -0.34 * (1.0 - r_norm * r_norm)   # pops subtly toward camera (-Y) like a Fabergé brooch!
    seed_rad = (0.044 + 0.036 * (r_norm ** 0.85)).astype(np.float32)

    # Rich jewel palette from molten gold core -> warm amber -> rose -> sapphire -> aquamarine outer rim!
    base_rgb = np.zeros((N_SEEDS, 3), dtype=np.float32)
    for k in range(N_SEEDS):
        rn = float(r_norm[k])
        # Deep jewel sunflower spectrum: warm golden core (hue 0.11) -> coral-rose (0.94) -> cyan-sapphire (0.55)
        if rn < 0.45:
            u = rn / 0.45
            c = np.array([1.00, 0.78 - 0.36 * u, 0.16 + 0.28 * u], dtype=np.float32)
        elif rn < 0.75:
            u = (rn - 0.45) / 0.30
            c = np.array([1.00 - 0.48 * u, 0.42 - 0.08 * u, 0.44 + 0.54 * u], dtype=np.float32)
        else:
            u = (rn - 0.75) / 0.25
            c = np.array([0.52 - 0.42 * u, 0.34 + 0.56 * u, 0.98 - 0.06 * u], dtype=np.float32)
        base_rgb[k] = np.clip(c, 0.0, 1.0)

    pos = np.zeros((TOTAL_F, N_SEEDS, 3), dtype=np.float32)
    emit = np.zeros((TOTAL_F, N_SEEDS), dtype=np.float32)

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        ang_rad = math.radians(float(angles[f]))
        # Subtle slow medallion rotation (exact 0 net rotation or full subtle breathing -> 0.0000 seam!)
        spin = 0.0
        theta = k_idx * ang_rad + spin
        pos[f, :, 0] = r_world * np.cos(theta)
        pos[f, :, 1] = y_dome
        pos[f, :, 2] = r_world * np.sin(theta)

        # Base jewel shimmer + radial golden wave exploding outward from center at T_LOCK!
        base_e = 0.42 + 0.25 * (1.0 - r_norm)
        if t >= T_LOCK and t < T_BACK:
            dt_l = t - T_LOCK
            # Outward glowing golden Fibonacci wave (speed = 1.45 radii/sec!)
            wave_r = dt_l * 1.40
            ring_pulse = np.exp(-((r_norm - wave_r) / 0.14) ** 2)
            # Highlight every 21st spiral arm lightly once locked!
            arm_hi = 0.5 + 0.5 * np.cos(2.0 * np.pi * (k_idx % 21) / 21.0 - dt_l * 4.5)
            emit[f] = base_e + 1.85 * ring_pulse + 0.65 * lock_glow[f] * arm_hi
        else:
            # Gentle swirling spoke shimmer during angle sweep!
            prox = max(0.0, 1.0 - abs(float(angles[f]) - ANG_GOLDEN) / 0.80)
            emit[f] = base_e + 0.45 * prox

    seam_err = float(np.max(np.abs(pos[0] - pos[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        pos=pos,
        seed_rad=seed_rad,
        base_rgb=base_rgb,
        emit=emit,
        angles=angles,
        lock_glow=lock_glow,
        t_lock=np.float32(T_LOCK),
        t_back=np.float32(T_BACK),
        ang_golden=np.float32(ANG_GOLDEN),
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_SEEDS} seeds, ang_golden={ANG_GOLDEN:.3f}°, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
