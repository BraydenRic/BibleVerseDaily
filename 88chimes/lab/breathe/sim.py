"""Simulation for breathe/ — "stop scrolling · breathe with this" (3D Crystal Lotus Breathing Loop!).

    ~/rifeenv/bin/python sim.py <out.npz>

Serene 4-2-4.5-1.5 guided breathing loop (12.00 s = 720 frames, EXACT 0.0000 seamless seam!):
- 0.00–4.00 s (INHALE): 24 faceted crystal lotus petals (2 concentric 12-petal tiers) bloom
  gracefully wide open while the golden heart core swells and stardust rises!
- 4.00–6.00 s (HOLD): tranquil luminous suspension at full bloom
- 6.00–10.50 s (EXHALE): petals fold gently back inward as warm gold cools to peaceful sapphire
- 10.50–12.00 s (REST): quiet calm before seamlessly opening again (3–5x loop watch-time magnet!)
"""
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720       # 12.00 s exact!
DUR = TOTAL_F / FPS


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def main():
    out = sys.argv[1]
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    T_IN = 4.00       # Inhale: 0.00 -> 4.00 s
    T_HOLD = 6.00     # Hold:   4.00 -> 6.00 s
    T_OUT = 10.50     # Exhale: 6.00 -> 10.50 s
    # Rest:   10.50 -> 12.00 s

    breath = np.zeros(TOTAL_F, dtype=np.float32)   # 0.0 (closed calm) -> 1.0 (full radiant bloom!)
    phase_id = np.zeros(TOTAL_F, dtype=np.int32)   # 0=INHALE, 1=HOLD, 2=EXHALE, 3=REST
    phase_u = np.zeros(TOTAL_F, dtype=np.float32)  # 0..1 progress within current phase

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        if t < T_IN:
            u = t / T_IN
            breath[f] = float(smoothstep(u))
            phase_id[f] = 0
            phase_u[f] = u
        elif t < T_HOLD:
            u = (t - T_IN) / (T_HOLD - T_IN)
            # Microscopic peaceful living buoyancy pulse while holding
            breath[f] = 1.0 + 0.015 * math.sin(math.pi * u)
            phase_id[f] = 1
            phase_u[f] = u
        elif t < T_OUT:
            u = (t - T_HOLD) / (T_OUT - T_HOLD)
            breath[f] = float(1.0 - smoothstep(u))
            phase_id[f] = 2
            phase_u[f] = u
        else:
            u = (t - T_OUT) / (DUR - T_OUT)
            breath[f] = 0.0
            phase_id[f] = 3
            phase_u[f] = u

    # Gentle cyclic stardust fireflies rising slowly on inhale, drifting serenely on exhale (0.0000 loop!)
    rng = np.random.default_rng(432)
    N_SP = 140
    sp_pos = np.zeros((TOTAL_F, N_SP, 3), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    ang0 = rng.uniform(0, 2 * math.pi, N_SP).astype(np.float32)
    rad0 = rng.uniform(0.65, 2.05, N_SP).astype(np.float32)
    z0 = rng.uniform(-0.85, 0.95, N_SP).astype(np.float32)
    phase0 = rng.uniform(0, 2 * math.pi, N_SP).astype(np.float32)
    r_base = rng.uniform(0.015, 0.036, N_SP).astype(np.float32)

    for f in range(TOTAL_F):
        u_loop = f / TOTAL_F
        b = float(breath[f])
        # Exact cyclic orbital breathing (returns identically at f=720 == f=0!)
        ang = ang0 + u_loop * (math.pi / 6.0) * 0.0 + 0.16 * math.sin(2.0 * math.pi * u_loop)
        r = rad0 * (0.78 + 0.34 * b)
        sp_pos[f, :, 0] = r * np.cos(ang)
        sp_pos[f, :, 1] = 0.35 * np.sin(ang * 2.0) - 0.15
        sp_pos[f, :, 2] = z0 + 0.38 * b + 0.12 * np.sin(2.0 * math.pi * u_loop + phase0)
        tw = 0.55 + 0.45 * np.sin(2.0 * math.pi * (2.0 * u_loop) + phase0)
        sp_rad[f] = r_base * (0.55 + 0.55 * b) * tw

    seam_err = float(abs(breath[0] - breath[-1]) + np.max(np.abs(sp_pos[0] - sp_pos[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        breath=breath,
        phase_id=phase_id,
        phase_u=phase_u,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
        t_in=np.float32(T_IN),
        t_hold=np.float32(T_HOLD),
        t_out=np.float32(T_OUT),
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), 4-2-4.5-1.5 lotus breath, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
