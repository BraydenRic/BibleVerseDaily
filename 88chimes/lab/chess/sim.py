"""Deterministic Hamiltonian Knight's Tour sim for chess/ — "1 knight · all 64 squares · never repeats".

    ~/rifeenv/bin/python sim.py <out.npz>

Luxury elevated 8x8 Obsidian & Brushed-Gold Crystal Chessboard:
- Exact verified CLOSED 64-square Euler Knight's Tour (every square visited ONCE, move 64 jumps
  cleanly back to square 1 -> exact 0.000000 loop!)
- A gleaming Liquid-Gold & Diamond Crystal Chess Knight leaps in crisp accelerating L-shaped
  parabolic arcs (1/64 -> 64/64 PERFECT TOUR!), lighting each visited glass square with an
  iridescent sapphire-to-gold crystalline glow and weaving a glowing golden silk path across all 64 tiles!
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames


def find_closed_knights_tour():
    """Find a verified closed 64-square Knight's Tour using Warnsdorff's heuristic + closed-cycle check!"""
    MOVES = [(1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)]

    def is_knight_step(a, b):
        return sorted((abs(a[0] - b[0]), abs(a[1] - b[1]))) == [1, 2]

    for seed in range(200):
        rng = np.random.default_rng(8881 + seed)
        board = [[-1] * 8 for _ in range(8)]
        start = (0, 0)
        path = [start]
        board[0][0] = 0
        ok = True
        for step in range(1, 64):
            cx, cy = path[-1]
            cands = []
            for dx, dy in MOVES:
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < 8 and 0 <= ny < 8 and board[nx][ny] == -1:
                    # Warnsdorff degree
                    deg = 0
                    for dx2, dy2 in MOVES:
                        nnx, nny = nx + dx2, ny + dy2
                        if 0 <= nnx < 8 and 0 <= nny < 8 and board[nnx][nny] == -1:
                            deg += 1
                    cands.append((deg, float(rng.random()), nx, ny))
            if not cands:
                ok = False
                break
            cands.sort()
            _, _, nx, ny = cands[0]
            board[nx][ny] = step
            path.append((nx, ny))
        if ok and len(path) == 64 and is_knight_step(path[-1], path[0]):
            assert len(set(path)) == 64
            for k in range(64):
                assert is_knight_step(path[k], path[(k + 1) % 64])
            return path
    raise RuntimeError("Failed to find closed Knight's Tour")


def main():
    out_path = sys.argv[1]
    tour = find_closed_knights_tour()  # 64 (row, col) tuples forming exact closed Hamiltonian cycle!

    TILE_S = 0.38
    # Map (r, c) in [0..7]x[0..7] -> centered board coords X, Y in [-1.33, +1.33]
    def sq_xy(r, c):
        return ((c - 3.5) * TILE_S, (r - 3.5) * TILE_S)

    tour_xy = np.array([sq_xy(r, c) for r, c in tour], dtype=np.float32)  # (64, 2)

    # Timeline:
    # 0.15 .. 8.85s: 64 accelerating L-shaped knight hops visiting all 64 squares (1/64 -> 64/64!)
    # 8.85 .. 10.65s: FULL 64/64 GOLDEN TOUR GLORY + closing final hop back to square 0!
    # 10.65 .. 12.00s: Graceful radial obsidian board reset wave cleanly back to frame 0!
    T0 = 0.15
    T_TOUR1 = 8.85
    T_HOLD1 = 10.65

    # Smooth accelerating hop timing (early moves readable ~0.22s, thrilling crisp finish ~0.095s!)
    hop_t = np.zeros(65, dtype=np.float32)
    for k in range(65):
        u = (k / 64.0) ** 0.82
        hop_t[k] = T0 + (T_TOUR1 - T0) * u

    knight_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    knight_yaw = np.zeros(TOTAL, dtype=np.float32)
    tile_glow = np.zeros((TOTAL, 64), dtype=np.float32)   # indexed by r*8 + c
    tile_lit_u = np.zeros((TOTAL, 64), dtype=np.float32)  # 0 = dark obsidian/ivory, 1 = golden sapphire!
    seg_prog = np.zeros((TOTAL, 64), dtype=np.float32)    # 64 golden silk path links between consecutive tour squares!
    visited_cnt = np.zeros(TOTAL, dtype=np.int32)

    # Order lookup: square_idx (r*8+c) -> tour_step k
    sq_to_step = np.zeros(64, dtype=np.int32)
    for k, (r, c) in enumerate(tour):
        sq_to_step[r * 8 + c] = k

    for f in range(TOTAL):
        t = f / FPS
        fade_out = 1.0 if t <= T_HOLD1 else max(0.0, (11.78 - t) / (11.78 - T_HOLD1))

        # Locate active knight leap k in [0..63]
        if t < T0:
            k_cur = 0
            u_hop = 0.0
            cnt = 1
        elif t < T_TOUR1:
            k_cur = int(np.searchsorted(hop_t, t, side="right")) - 1
            k_cur = max(0, min(63, k_cur))
            u_hop = (t - float(hop_t[k_cur])) / max(float(hop_t[k_cur + 1] - hop_t[k_cur]), 1e-4)
            cnt = k_cur + 1
        else:
            k_cur = 63
            u_hop = 1.0  # Landed squarely back on tour[0] (exact closed loop!!)
            cnt = 64 if t <= T_HOLD1 else max(1, int(round(64 * fade_out)))

        visited_cnt[f] = cnt

        p_a = tour_xy[k_cur]
        p_b = tour_xy[(k_cur + 1) % 64]
        s_h = u_hop * u_hop * (3.0 - 2.0 * u_hop)
        kx = float(p_a[0]) * (1.0 - s_h) + float(p_b[0]) * s_h
        ky = float(p_a[1]) * (1.0 - s_h) + float(p_b[1]) * s_h
        # Snappy chess knight parabolic leap over intermediate pieces!
        kz = 0.06 + (0.48 * (4.0 * u_hop * (1.0 - u_hop)) if (T0 <= t < T_TOUR1) else 0.0)
        knight_pos[f] = (kx, ky, kz)
        # Smoothly face direction of jump!
        dx, dy = float(p_b[0] - p_a[0]), float(p_b[1] - p_a[1])
        knight_yaw[f] = math.atan2(dy, dx) if (T0 <= t < T_TOUR1) else math.atan2(float(tour_xy[1, 1] - tour_xy[0, 1]), float(tour_xy[1, 0] - tour_xy[0, 0]))

        # Tile illumination & golden path links
        for sq in range(64):
            step_k = int(sq_to_step[sq])
            t_hit = float(hop_t[step_k])
            if t >= t_hit and fade_out > 0.0:
                dt = t - t_hit
                flash = 4.6 * math.exp(-dt * 4.0)
                win_boost = 2.0 if (T_TOUR1 <= t <= T_HOLD1) else 0.0
                tile_lit_u[f, sq] = fade_out
                tile_glow[f, sq] = (0.85 + flash + win_boost) * fade_out

        for k in range(64):
            tk0, tk1 = float(hop_t[k]), float(hop_t[k + 1])
            if t < tk0 or fade_out <= 0.0:
                seg_prog[f, k] = 0.0
            elif t < tk1:
                seg_prog[f, k] = (t - tk0) / max(tk1 - tk0, 1e-4)
            else:
                seg_prog[f, k] = fade_out

    seam_err = float(np.linalg.norm(knight_pos[0] - knight_pos[-1])) + float(np.max(np.abs(tile_lit_u[0] - tile_lit_u[-1])))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        tile_s=TILE_S,
        tour_xy=tour_xy,
        knight_pos=knight_pos,
        knight_yaw=knight_yaw,
        tile_glow=tile_glow,
        tile_lit_u=tile_lit_u,
        seg_prog=seg_prog,
        visited_cnt=visited_cnt,
        hop_t=hop_t,
        t_tour1=T_TOUR1,
        t_hold1=T_HOLD1,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), verified 64-square CLOSED Knight's Tour, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
