"""Exact seamless simulation for hilbert/ — "1 single line fills every crystal · Hilbert curve".

    ~/rifeenv/bin/python sim.py <out.npz>

Exact Order-4 Space-Filling Hilbert Curve (16 x 16 = 256 crystal nodes, 255 unbroken segments):
- 0.25 -> 8.35s: Molten-gold comet traces 1 unbroken path visiting ALL 256 crystals without ever crossing itself!
- 8.35 -> 10.45s: 256 / 256 · 100% SPACE FILLED — rainbow harmonic ripple across the entire fractal labyrinth!
- 10.45 -> 12.00s: Graceful shimmering fade-out & seamless return to node #1 (0.000000 seam)!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
GRID_N = 16
N_PTS = GRID_N * GRID_N  # 256 exact Hilbert curve vertices!


def hilbert_d2xy(n, d):
    """Exact bit-wise mapping from Hilbert curve distance d in [0, n*n-1] to (x, y) in [0, n-1]^2."""
    x = 0
    y = 0
    t = d
    s = 1
    while s < n:
        rx = 1 & (t // 2)
        ry = 1 & (t ^ rx)
        if ry == 0:
            if rx == 1:
                x = s - 1 - x
                y = s - 1 - y
            x, y = y, x
        x += s * rx
        y += s * ry
        t //= 4
        s *= 2
    return x, y


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]

    # Compute exact 256 (x, y) coordinates centered in [-1.72, +1.72] square!
    coords = np.zeros((N_PTS, 2), dtype=np.float64)
    for d_i in range(N_PTS):
        ix, iy = hilbert_d2xy(GRID_N, d_i)
        coords[d_i, 0] = -1.72 + (ix / (GRID_N - 1.0)) * 3.44
        coords[d_i, 1] = -1.72 + (iy / (GRID_N - 1.0)) * 3.44

    # Verify every step has exact Manhattan length = 1 grid cell (never jumps or crosses!)
    diffs = np.linalg.norm(np.diff(coords, axis=0), axis=1)
    step_len = 3.44 / (GRID_N - 1.0)
    assert np.max(np.abs(diffs - step_len)) < 1e-6, "Hilbert continuity check failed!"

    T_DRAW0 = 0.25
    T_DRAW1 = 8.35
    T_HOLD1 = 10.50

    progress = np.zeros(TOTAL, dtype=np.float32)  # continuous index in [0, 255]
    visited = np.zeros(TOTAL, dtype=np.int32)
    orb_xy = np.zeros((TOTAL, 2), dtype=np.float32)
    node_glow = np.zeros((TOTAL, N_PTS), dtype=np.float32)
    seg_alpha = np.zeros((TOTAL, N_PTS - 1), dtype=np.float32)
    cam_tilt = np.zeros(TOTAL, dtype=np.float32)

    idx_arr = np.arange(N_PTS, dtype=np.float64)
    seg_arr = np.arange(N_PTS - 1, dtype=np.float64)

    for f in range(TOTAL):
        tf = f / FPS
        om = 2.0 * np.pi * (tf / DUR)
        cam_tilt[f] = 0.14 * np.sin(om)  # gentle hypnotic 3D perspective breathing (0.000000 seam!)

        fade = 1.0 - smoothstep((tf - T_HOLD1) / (DUR - T_HOLD1 - 0.10))

        if tf < T_DRAW0:
            p = 0.0
            vis = 1
        elif tf <= T_DRAW1:
            u = (tf - T_DRAW0) / (T_DRAW1 - T_DRAW0)
            # Mild accelerating curve (p=1.22) -> readable early Hilbert fractal motifs, electrifying finish!
            p = (u ** 1.22) * (N_PTS - 1.0)
            vis = min(N_PTS, int(np.floor(p)) + 1)
        elif tf <= T_HOLD1:
            p = float(N_PTS - 1)
            vis = N_PTS
        else:
            # Smooth retreat/fade back to node 0 for seamless loop!
            u_r = smoothstep((tf - T_HOLD1) / (DUR - T_HOLD1))
            p = (1.0 - u_r) * (N_PTS - 1.0)
            vis = max(1, int(round((1.0 - u_r) * N_PTS)))

        progress[f] = p
        visited[f] = vis

        # Interpolate orb smoothly along exact Hilbert segment
        i0 = min(N_PTS - 2, int(np.floor(p)))
        frac = p - i0
        orb_xy[f] = ((1.0 - frac) * coords[i0] + frac * coords[i0 + 1]).astype(np.float32)

        # Segment visibility: smooth reveal right behind comet orb, fading smoothly on loop close!
        if tf <= T_HOLD1:
            seg_a = np.clip(p - seg_arr, 0.0, 1.0)
            # Node illumination: warm sustained glow + bright flash right as orb hits node!
            hit_dist = p - idx_arr
            n_g = np.where(hit_dist >= 0.0, 0.42 + 0.85 * np.exp(-hit_dist / 3.5), 0.0)
            if tf >= T_DRAW1:
                # 100% SPACE FILLED shimmering wave across entire Hilbert fractal!
                w_env = smoothstep((tf - T_DRAW1) / 0.25)
                wave = 0.72 + 0.28 * np.sin(2.0 * np.pi * 2.5 * (tf - T_DRAW1) - 0.08 * idx_arr)
                n_g = np.maximum(n_g, w_env * 1.15 * wave)
            seg_alpha[f] = seg_a.astype(np.float32)
            node_glow[f] = n_g.astype(np.float32)
        else:
            seg_alpha[f] = (np.clip(p - seg_arr, 0.0, 1.0) * fade).astype(np.float32)
            node_glow[f] = (0.75 * fade * np.clip(p - idx_arr + 1.0, 0.0, 1.0)).astype(np.float32)

    seam_err = float(np.max(np.abs(orb_xy[0] - orb_xy[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        grid_n=GRID_N,
        coords=coords.astype(np.float32),
        progress=progress,
        visited=visited,
        orb_xy=orb_xy,
        node_glow=node_glow,
        seg_alpha=seg_alpha,
        cam_tilt=cam_tilt,
        t_draw0=np.float32(T_DRAW0),
        t_draw1=np.float32(T_DRAW1),
        t_hold1=np.float32(T_HOLD1),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), exact Order-4 Hilbert Curve ({N_PTS} nodes), seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
