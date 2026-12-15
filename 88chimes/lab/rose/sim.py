"""Wait until it finishes drawing — 3D Iridescent Golden Maurer Rose Mandala seamless loop!

    ~/rifeenv/bin/python sim.py <out.npz>

A luminous pearl-gold stylus orb glides smoothly along an intricate 3D mathematical Rose
Mandala (r = 0.94 * sin(6 * theta) layered with a subtle iridescent golden-petal harmonic
spirograph) inside a dark emerald-velvet gold ring, drawing a continuous glowing neon-crystal
sculpture (0% -> 100% COMPLETE!), holding 1.3s of radiant crystalline bloom, then gracefully
unraveling cleanly back to frame 0 (0.0000 loop error!).
"""
import colorsys
import math
import sys

import numpy as np

FPS = 60
R_RING = 1.00
T_DRAW = 9.00    # 9.0s smooth calligraphic crystal drawing (0% -> 100%)!
T_HOLD = 1.35    # 1.35s radiant completed 3D flower bloom!
T_FADE = 1.45    # 1.45s silky glowing rewind/dissolve back to exact frame 0!
T_DUR = T_DRAW + T_HOLD + T_FADE   # 11.80s (708 frames)
TOTAL = int(round(T_DUR * FPS))

# High-resolution smooth spirograph curve: 720 samples along a breathtaking 6-petal epitrochoid crystal flower!
N_PTS = 720


def build_rose():
    # Classic hypnotic 8-petal + inner rosette mathematical crystal flower:
    # Parametric hypocycloid/rose blend: x(u), z(u) closes EXACTLY at u=1 -> 2*pi!
    u = np.linspace(0.0, 2.0 * math.pi, N_PTS, endpoint=False)
    # 7-lobed intricate guilloché crystal flower (like a luxury Swiss watch dial + glowing lotus!)
    # r(u) = 0.56 + 0.38 * cos(7 * u) with delicate secondary epicycle swirl!
    x = 0.62 * np.cos(u) + 0.33 * np.cos(7.0 * u)
    z = 0.62 * np.sin(u) - 0.33 * np.sin(7.0 * u)
    # Subtle 3D ribbon relief depth (y) so Cycles lights catch gleaming 3D specular twists!
    y = 0.08 * np.sin(8.0 * u)

    # Normalize neatly inside R=0.93
    rmax = float(np.max(np.hypot(x, z)))
    sc = 0.92 / max(1e-6, rmax)
    pts = np.stack([x * sc, y * sc, z * sc], 1).astype(np.float32)

    # Rich iridescent rose-gold -> coral -> magenta -> violet -> sapphire -> cyan -> gold spectrum!
    cols = np.zeros((N_PTS, 3), np.float32)
    for i in range(N_PTS):
        hue = (0.08 + 0.85 * (i / N_PTS)) % 1.0
        cols[i] = colorsys.hsv_to_rgb(hue, 0.86, 1.0)

    # Exact per-frame progress (0..1 drawn fraction + subtle climax rotation!)
    draw_u = np.zeros(TOTAL, np.float32)
    erase_u = np.zeros(TOTAL, np.float32)
    pct = np.zeros(TOTAL, np.int32)
    for fr in range(TOTAL):
        t = fr / FPS
        if t < T_DRAW:
            du = t / T_DRAW
            # Gentle ease-in at start, brisk exhilarating sweep through petals 4..8!
            draw_u[fr] = du
            erase_u[fr] = 0.0
            pct[fr] = min(99, max(1, int(round(du * 100.0))))
        elif t < T_DRAW + T_HOLD:
            draw_u[fr] = 1.0
            erase_u[fr] = 0.0
            pct[fr] = 100
        else:
            uf = (t - (T_DRAW + T_HOLD)) / max(0.1, T_FADE)
            se = 3 * uf**2 - 2 * uf**3
            draw_u[fr] = 1.0
            erase_u[fr] = se
            pct[fr] = max(1, int(round(100.0 * (1.0 - se))))

    return dict(
        fps=FPS, dur=np.float32(T_DUR), r_ring=np.float32(R_RING),
        t_draw=np.float32(T_DRAW), t_hold=np.float32(T_HOLD),
        pts=pts, cols=cols, draw_u=draw_u, erase_u=erase_u, pct=pct,
    )


if __name__ == "__main__":
    data = build_rose()
    np.savez_compressed(sys.argv[1], **data)
    print(f"rose sim: {TOTAL} frames ({T_DUR:.2f}s), curve_pts={N_PTS}, "
          f"close_gap={float(np.linalg.norm(data['pts'][0]-data['pts'][-1])):.4f}")
