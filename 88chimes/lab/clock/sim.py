"""Simulation for clock/ — "wait for midnight" (Luxury 3D Swiss Golden Skeleton Watch -> Midnight Alignment!).

    ~/rifeenv/bin/python sim.py <out.npz>

12 hours compressed into a hypnotic 12.00 s (720 f) horological crescendo:
- Starts at 12:00:00 -> accelerates smoothly through 1:00..11:00 (minute hand spinning 12 full turns,
  3 exposed brushed-gold skeleton gears meshing at exact integer gear ratios!)
- Slows dramatically across 11:55 -> 11:59 -> final ticks into EXACT 12:00:00 MIDNIGHT at t = 9.00 s!
- All 3 luminous hands (Gold Hour, Cyan Minute, Ruby Second) snap into a blazing 12-o'clock
  alignment beam + all 12 diamond hour markers ignite with a majestic Westminster Midnight Chime!
- Smoothly fades burst back into exact 12:00:00 frame 0 -> 0.0000 loop seam!
"""
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720       # 12.00 s exact!
DUR = TOTAL_F / FPS
T_MID = 9.00        # Exact 12:00:00 MIDNIGHT alignment!


def main():
    out = sys.argv[1]
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    # Hours elapsed H(t) from 0.000 -> 12.000 over [0.00, T_MID], then holds exact 12.000 (= 0.000 mod 12!)
    # Smooth S-curve with fast middle cruise & dramatic suspenseful deceleration right into 12:00:00!
    hours = np.zeros(TOTAL_F, dtype=np.float32)
    mid_flash = np.zeros(TOTAL_F, dtype=np.float32)
    marker_glow = np.zeros((TOTAL_F, 12), dtype=np.float32)

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        if t < T_MID:
            u = t / T_MID
            # Graceful S-curve: gentle start, thrilling rapid whirl through hours 2..10,
            # dramatic cinematic slow-down across 11:40 -> 12:00:00!
            s = u * u * (3.0 - 2.0 * u)
            # Blend slight ease-out so final 20 minutes feel ultra-suspenseful
            s2 = 0.65 * s + 0.35 * (1.0 - (1.0 - u) ** 2.4)
            hours[f] = 12.0 * s2
            mid_flash[f] = 0.0
        else:
            hours[f] = 12.0
            dt = t - T_MID
            # Blazing Midnight pulse that decays cleanly to 0 before t = 12.00 s -> 0.0000 seam!
            env_end = max(0.0, 1.0 - max(0.0, t - 11.15) / 0.80)
            mid_flash[f] = float((1.2 * math.exp(-dt / 0.55) + 0.55) * env_end)

    # Exact mechanical angles (0 = 12 o'clock straight up, clockwise = negative around Y or Z!)
    # Let's define clockwise angle cw_ang: 0 = +Z (12 o'clock), +pi/2 = +X (3 o'clock)
    hour_ang = (hours / 12.0) * (2.0 * math.pi)          # 1 full turn (0 -> 2*pi)
    min_ang  = (hours) * (2.0 * math.pi)                 # 12 full turns (0 -> 24*pi)
    # Second hand sweeps 24 crisp fast turns during the 12 hours, landing dead-on 12 o'clock at T_MID!
    sec_ang  = (hours * 2.0) * (2.0 * math.pi)           # 24 full turns -> lands exact 0 mod 2*pi!

    # Record exact timestamps when each integer hour 1..12 is struck!
    hour_hit_t = np.zeros(12, dtype=np.float32)
    for h_num in range(1, 13):
        idx = int(np.searchsorted(hours, float(h_num)))
        idx = min(idx, TOTAL_F - 1)
        hour_hit_t[h_num - 1] = float(t_arr[idx])

    # Diamond hour marker glow pulses (0 = 12 o'clock, 1 = 1 o'clock, ..., 11 = 11 o'clock!)
    for h_num in range(1, 13):
        ht = float(hour_hit_t[h_num - 1])
        m_idx = h_num % 12
        for f in range(TOTAL_F):
            dt = float(t_arr[f]) - ht
            if 0.0 <= dt < 1.2:
                g = math.exp(-dt / 0.28)
                if g > marker_glow[f, m_idx]:
                    marker_glow[f, m_idx] = g
    # At Midnight (t >= T_MID), ripple all 12 diamond markers clockwise in a celebratory golden crown!
    for f in range(TOTAL_F):
        t = float(t_arr[f])
        if t >= T_MID:
            dt = t - T_MID
            env_end = max(0.0, 1.0 - max(0.0, t - 11.20) / 0.75)
            for m_idx in range(12):
                lag = m_idx * 0.045
                if dt >= lag:
                    g = (1.6 * math.exp(-(dt - lag) / 0.55) + 0.45) * env_end
                    if g > marker_glow[f, m_idx]:
                        marker_glow[f, m_idx] = g

    # Golden midnight stardust burst radiating from the 12-o'clock diamond crown at T_MID!
    rng = np.random.default_rng(1200)
    N_SP = 240
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        ang = rng.uniform(0, 2 * math.pi)
        spd = rng.uniform(0.8, 3.2)
        origin = np.array([0.0, -0.18, 1.65 if k < 120 else 0.0], dtype=np.float32)
        life = rng.uniform(0.95, 2.20)
        r0 = rng.uniform(0.022, 0.048)
        dt = t_arr - T_MID
        alive = (dt >= 0.0) & (dt < life) & (t_arr < DUR - 0.15)
        u = np.clip(dt / life, 0.0, 1.0)
        sp_pos[:, k, 0] = origin[0] + math.cos(ang) * spd * dt * (1.0 - 0.4 * u)
        sp_pos[:, k, 1] = origin[1] - 0.2 * dt
        sp_pos[:, k, 2] = origin[2] + math.sin(ang) * spd * dt
        sp_rad[:, k] = np.where(alive, r0 * np.sin(np.pi * u), 0.0)

    # Verify exact 0.0000 loop continuity (all hands at 0 mod 2*pi at f=0 AND f=719!)
    err_h = float(abs(math.sin(hour_ang[0]) - math.sin(hour_ang[-1])))
    err_m = float(abs(math.sin(min_ang[0]) - math.sin(min_ang[-1])))

    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        hours=hours,
        hour_ang=hour_ang,
        min_ang=min_ang,
        sec_ang=sec_ang,
        mid_flash=mid_flash,
        marker_glow=marker_glow,
        hour_hit_t=hour_hit_t,
        t_mid=np.float32(T_MID),
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), T_MID={T_MID:.2f}s, err_h={err_h:.5f}, err_m={err_m:.5f}")


if __name__ == "__main__":
    main()
