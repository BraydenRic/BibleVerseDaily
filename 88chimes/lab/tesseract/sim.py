"""Deterministic 4D stereographic projection sim for tesseract/ — "what a 4D hypercube looks like".

    ~/rifeenv/bin/python sim.py <out.npz>

True 4-dimensional geometry! 16 vertices (+/-1, +/-1, +/-1, +/-1) connected by 32 glowing edges
(2 nested 3D cubes linked by 8 fourth-dimensional W-struts).
Rotates simultaneously through the 4D XW plane (turning the inner cube smoothly INSIDE-OUT to
become the outer cube!) + graceful 3D XZ + YW cosmic showcase rotation!
Exact 2*pi 4D periodic seamless 0.000000 loop!
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

# 16 exact 4D Tesseract vertices in {-1, +1}^4
VERTS_4D = np.array([
    [x, y, z, w]
    for x in (-1.0, 1.0)
    for y in (-1.0, 1.0)
    for z in (-1.0, 1.0)
    for w in (-1.0, 1.0)
], dtype=np.float64)  # (16, 4)

# 32 exact 4D Tesseract edges (pairs differing in exactly 1 coordinate!)
# Tag each edge by which 4D axis it spans: 0=X, 1=Y, 2=Z (cube edges), 3=W (4th-dimension bridges!)
EDGES = []
EDGE_AXIS = []
for i in range(16):
    for j in range(i + 1, 16):
        diff = np.abs(VERTS_4D[i] - VERTS_4D[j])
        if int(np.sum(diff > 0.5)) == 1:
            ax = int(np.argmax(diff))
            EDGES.append((i, j))
            EDGE_AXIS.append(ax)
EDGES = np.array(EDGES, dtype=np.int32)        # (32, 2)
EDGE_AXIS = np.array(EDGE_AXIS, dtype=np.int32) # (32,)


def main():
    out_path = sys.argv[1]
    N_V = 16
    N_E = 32

    v_pos = np.zeros((TOTAL, N_V, 3), dtype=np.float32)
    v_rad = np.zeros((TOTAL, N_V), dtype=np.float32)
    v_rgb = np.zeros((TOTAL, N_V, 3), dtype=np.float32)
    e_rad = np.zeros((TOTAL, N_E), dtype=np.float32)
    e_rgb = np.zeros((TOTAL, N_E, 3), dtype=np.float32)
    deg_4d = np.zeros(TOTAL, dtype=np.float32)

    COL_INNER = np.array([0.20, 0.88, 1.00], dtype=np.float32)  # Inner 4D W=-1: Electric Cyan-Sapphire
    COL_OUTER = np.array([1.00, 0.82, 0.30], dtype=np.float32)  # Outer 4D W=+1: Blazing Liquid Gold
    COL_WBRDG = np.array([0.84, 0.44, 1.00], dtype=np.float32)  # 4th-Dimension W-Struts: Royal Violet-Rose!

    D_4D = 3.15  # 4D projection camera distance (dramatic unmistakable inner/outer cube perspective!)
    SCALE = 1.68

    for f in range(TOTAL):
        frac = f / TOTAL
        # Exact 2*pi 4D rotation angles -> turns inside-out cleanly TWICE (at 90° and 270°) & loops 0.000000!
        a_xw = 2.0 * math.pi * frac          # primary 4D inside-out inversion!
        a_yz = 2.0 * math.pi * frac          # synchronized graceful 3D/4D tumble!
        a_xz = math.radians(24.0) + 0.35 * math.sin(2.0 * math.pi * frac)  # slight clean isometric offset
        deg_4d[f] = 360.0 * frac

        cxw, sxw = math.cos(a_xw), math.sin(a_xw)
        cyz, syz = math.cos(a_yz), math.sin(a_yz)
        cxz, sxz = math.cos(a_xz), math.sin(a_xz)

        w_vals = np.zeros(N_V, dtype=np.float32)
        for i in range(N_V):
            x, y, z, w = VERTS_4D[i]
            # 1. True 4D XW rotation!
            x1 = x * cxw - w * sxw
            w1 = x * sxw + w * cxw
            # 2. Simultaneous YZ rotation!
            y2 = y * cyz - z * syz
            z2 = y * syz + z * cyz
            # 3. Slight showcase XZ rotation so edges never collapse flat onto each other!
            x3 = x1 * cxz - z2 * sxz
            z3 = x1 * sxz + z2 * cxz
            y3 = y2
            w3 = w1

            # True 4D-to-3D stereographic perspective projection!
            pf = SCALE / (D_4D - w3)
            v_pos[f, i] = (x3 * pf, y3 * pf, z3 * pf - 0.06)
            # Depth-cue vertex radius & color smoothly from W=-1 (inner cyan) to W=+1 (outer gold)!
            u_w = float(np.clip((w3 + 1.45) / 2.90, 0.0, 1.0))
            w_vals[i] = u_w
            v_rad[f, i] = 0.064 + 0.048 * u_w
            v_rgb[f, i] = COL_INNER * (1.0 - u_w) + COL_OUTER * u_w

        for e in range(N_E):
            a, b = int(EDGES[e, 0]), int(EDGES[e, 1])
            uw = 0.5 * (w_vals[a] + w_vals[b])
            e_rad[f, e] = 0.018 + 0.016 * uw
            if EDGE_AXIS[e] == 3:
                # 4th-dimension W bridges glow luminous amethyst-gold!
                e_rgb[f, e] = COL_WBRDG * 0.65 + (COL_INNER * (1.0 - uw) + COL_OUTER * uw) * 0.35
            else:
                e_rgb[f, e] = COL_INNER * (1.0 - uw) + COL_OUTER * uw

    step0 = float(np.linalg.norm(v_pos[1, 0] - v_pos[0, 0]))
    step_wrap = float(np.linalg.norm(v_pos[0, 0] - v_pos[-1, 0]))
    seam_err = abs(step_wrap - step0)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        edges=EDGES,
        v_pos=v_pos,
        v_rad=v_rad,
        v_rgb=v_rgb,
        e_rad=e_rad,
        e_rgb=e_rgb,
        deg_4d=deg_4d,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), 16 4D vertices & 32 hypercube edges, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
