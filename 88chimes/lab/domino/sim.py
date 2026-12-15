"""500 crystal dominoes spiraling into a golden core starburst — seamless 3D loop!

    ~/rifeenv/bin/python sim.py <out.npz>

500 gleaming beveled crystal domino slabs arranged along a mathematically smooth 5.5-turn
Archimedean spiral (outer rim R=1.24 -> center R=0.17). An accelerating topple wave sweeps
around every turn (500 -> 0 standing!), striking the floating golden core at 9.20s to burst
420 luminous shards before an outward wave crisply stands all 500 dominoes back up (0.0000 loop!).
"""
import colorsys
import math
import sys

import numpy as np

FPS = 60
N_DOM = 500
TURNS = 5.4
R_OUT = 1.24
R_IN = 0.17
T_CENTER = 9.20    # Domino #500 hits the golden core!
T_DUR = 11.80      # 708 frames @ 60 fps!
TOTAL = int(round(T_DUR * FPS))


def build_spiral():
    """Place N_DOM dominoes with EXACT uniform arc-length spacing along an inward Archimedean spiral!"""
    # Dense parameterization theta in [0, TURNS * 2*pi] (outer -> inner)
    th_max = TURNS * 2.0 * math.pi
    th_grid = np.linspace(0.0, th_max, 20000)
    r_grid = R_OUT - (R_OUT - R_IN) * (th_grid / th_max)
    xg = r_grid * np.cos(th_grid)
    yg = r_grid * np.sin(th_grid)
    ds = np.hypot(np.diff(xg), np.diff(yg))
    s_cum = np.concatenate([[0.0], np.cumsum(ds)])
    s_targets = np.linspace(0.0, s_cum[-1], N_DOM)
    th = np.interp(s_targets, s_cum, th_grid)
    r = R_OUT - (R_OUT - R_IN) * (th / th_max)
    x = (r * np.cos(th)).astype(np.float32)
    y = (r * np.sin(th)).astype(np.float32)

    # Exact forward tangent angle along the inward spiral (direction each domino falls!)
    dx = np.gradient(x)
    dy = np.gradient(y)
    yaw = np.arctan2(dy, dx).astype(np.float32)

    # Vivid aurora rainbow gradient along spiral length (outer sapphire -> cyan -> emerald -> gold -> rose core!)
    cols = np.zeros((N_DOM, 3), np.float32)
    for i in range(N_DOM):
        u = i / (N_DOM - 1)
        hue = (0.62 - 0.68 * u) % 1.0
        cols[i] = colorsys.hsv_to_rgb(hue, 0.88, 0.98)

    # Accelerating trigger times: starts steady & crisp, speeds up exhilaratingly into the tight inner spiral!
    u_i = np.linspace(0.0, 1.0, N_DOM)
    # Power < 1 on inverse -> dt gets shorter as i increases (accelerating domino cadence!)
    t_hit = (T_CENTER * (1.0 - (1.0 - u_i) ** 1.38)).astype(np.float32)

    # Standing count per frame
    standing = np.zeros(TOTAL, np.int32)
    for fr in range(TOTAL):
        t = fr / FPS
        if t < T_CENTER + 0.55:
            standing[fr] = int(np.sum(t_hit > t))
        else:
            # Outward wave stands dominoes cleanly back up from center -> rim!
            ur = (t - (T_CENTER + 0.55)) / max(0.1, (T_DUR - (T_CENTER + 0.55) - 0.15))
            standing[fr] = int(np.clip(round(N_DOM * ur), 0, N_DOM))

    # 420 golden-rainbow core starburst sparks at T_CENTER!
    rng = np.random.default_rng(500)
    N_SP = 420
    sa = rng.uniform(0, 2 * math.pi, N_SP)
    elev = rng.uniform(0.15, 1.15, N_SP)
    spd = rng.uniform(0.65, 2.85, N_SP)
    sp_t = np.full(N_SP, T_CENTER, np.float32)
    sp_vx = (spd * np.cos(elev) * np.cos(sa)).astype(np.float32)
    sp_vy = (spd * np.cos(elev) * np.sin(sa)).astype(np.float32)
    sp_vz = (spd * np.sin(elev) + 0.65).astype(np.float32)
    sp_r = rng.uniform(0.012, 0.028, N_SP).astype(np.float32)
    sp_life = rng.uniform(0.85, 1.85, N_SP).astype(np.float32)
    sp_rgb = np.zeros((N_SP, 3), np.float32)
    for k in range(N_SP):
        if rng.uniform() < 0.55:
            sp_rgb[k] = (1.0, 0.84, 0.36)
        else:
            sp_rgb[k] = colorsys.hsv_to_rgb(float(rng.uniform(0, 1)), 0.85, 1.0)

    return dict(
        fps=FPS, dur=np.float32(T_DUR), t_center=np.float32(T_CENTER), n_dom=np.int32(N_DOM),
        dom_x=x, dom_y=y, dom_yaw=yaw, dom_col=cols, t_hit=t_hit, standing=standing,
        sp_t=sp_t, sp_vx=sp_vx, sp_vy=sp_vy, sp_vz=sp_vz, sp_r=sp_r, sp_life=sp_life, sp_rgb=sp_rgb,
    )


if __name__ == "__main__":
    data = build_spiral()
    np.savez_compressed(sys.argv[1], **data)
    print(f"domino sim: {TOTAL} frames ({T_DUR:.2f}s), n_dom={N_DOM}, t_center={T_CENTER:.2f}s, "
          f"dt_start={float(data['t_hit'][1]-data['t_hit'][0])*1000:.1f}ms -> dt_end={float(data['t_hit'][-1]-data['t_hit'][-2])*1000:.1f}ms")
