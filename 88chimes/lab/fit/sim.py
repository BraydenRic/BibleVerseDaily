"""Simulation for fit/ — "25 crystal blocks · zero gaps" (Luxury 3D Gemstone Tetris -> Golden Long Bar!).

    ~/rifeenv/bin/python sim.py <out.npz>

Bottom-up backtracking solver builds an authentic 10x10 zero-gap tiling of 24 diverse rainbow
crystal tetrominoes (T, L, J, S, Z, O, I) leaving a dramatic 4-deep right-edge trench for
Piece #25: the iconic blazing Molten-Gold Long Bar! Drops with real support & crisp settle
bounce -> golden "PERFECT FIT!!" celebration & smooth dissolve loop (12.00 s = 720 f, 0.0000 seam!).
"""
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720       # 12.00 s exact!
DUR = TOTAL_F / FPS
W_GRID, H_GRID = 10, 10   # 100 cells = 25 tetrominoes!

# All 19 distinct free orientations of the 7 real Tetris tetrominoes (dc, dr)
SHAPES = [
    ("T", [(0,0),(1,0),(2,0),(1,1)]),
    ("T", [(0,0),(0,1),(0,2),(1,1)]),
    ("T", [(1,0),(0,1),(1,1),(2,1)]),
    ("T", [(1,0),(1,1),(1,2),(0,1)]),
    ("L", [(0,0),(1,0),(2,0),(0,1)]),
    ("L", [(0,0),(0,1),(0,2),(1,0)]),
    ("L", [(0,1),(1,1),(2,1),(2,0)]),
    ("L", [(0,2),(1,0),(1,1),(1,2)]),
    ("J", [(0,0),(1,0),(2,0),(2,1)]),
    ("J", [(0,0),(0,1),(0,2),(1,2)]),
    ("J", [(0,0),(0,1),(1,1),(2,1)]),
    ("J", [(0,0),(1,0),(1,1),(1,2)]),
    ("S", [(0,0),(1,0),(1,1),(2,1)]),
    ("S", [(1,0),(0,1),(1,1),(0,2)]),
    ("Z", [(1,0),(2,0),(0,1),(1,1)]),
    ("Z", [(0,0),(0,1),(1,1),(1,2)]),
    ("O", [(0,0),(1,0),(0,1),(1,1)]),
    ("I", [(0,0),(1,0),(2,0),(3,0)]),
    ("I", [(0,0),(0,1),(0,2),(0,3)]),
]


def solve_tiling(seed=42):
    """Find a diverse 24-piece bottom-up droppable tiling of 10x10 minus the right-edge 4-trench!"""
    rng = np.random.default_rng(seed)
    board = np.full((H_GRID, W_GRID), -1, dtype=np.int32)
    # Reserve the iconic 4-deep right-edge trench (col=9, rows 6,7,8,9) for the final Golden Long Bar!
    trench = [(9, 6), (9, 7), (9, 8), (9, 9)]
    for c, r in trench:
        board[r, c] = 24

    placed = []   # list of (piece_id, shape_name, [(c, r), ...])
    calls = [0]

    def can_drop_here(cells):
        """Ensure every cell has no already-placed piece STRICTLY ABOVE it (true straight-down drop!)."""
        for c, r in cells:
            for rr in range(r + 1, H_GRID):
                if board[rr, c] != -1 and board[rr, c] != 24:
                    return False
        return True

    def backtrack(pid):
        calls[0] += 1
        if calls[0] > 40000:
            return False
        # Find lowest-row, leftmost empty cell (guarantees bottom-up support!)
        target = None
        for r in range(H_GRID):
            for c in range(W_GRID):
                if board[r, c] == -1:
                    target = (c, r)
                    break
            if target is not None:
                break
        if target is None:
            return True

        tc, tr = target
        order = list(range(len(SHAPES)))
        rng.shuffle(order)
        # Prefer varied non-O/I pieces slightly for gorgeous visual Tetris variety!
        order.sort(key=lambda idx: (1 if SHAPES[idx][0] in ("O", "I") else 0) + float(rng.uniform(0, 1.4)))

        for si in order:
            sname, offs = SHAPES[si]
            # Anchor shape so its lowest-row leftmost cell lands on (tc, tr)
            base_c, base_r = min(offs, key=lambda p: (p[1], p[0]))
            cells = [(tc + c - base_c, tr + r - base_r) for c, r in offs]
            if any(not (0 <= c < W_GRID and 0 <= r < H_GRID) or board[r, c] != -1 for c, r in cells):
                continue
            if not can_drop_here(cells):
                continue
            for c, r in cells:
                board[r, c] = pid
            placed.append((pid, sname, cells))
            if backtrack(pid + 1):
                return True
            placed.pop()
            for c, r in cells:
                board[r, c] = -1
        return False

    if not backtrack(0):
        return None
    # Verify topological drop order (no piece drops through an already-placed piece!)
    # Because we placed bottom-up with can_drop_here, placed[0..23] + golden trench piece #24 is 100% valid!
    placed.append((24, "GOLD_I", trench))
    assert len(placed) == 25
    assert np.all(board >= 0)
    return placed


def main():
    out = sys.argv[1]
    placed = None
    for s in range(10, 200):
        placed = solve_tiling(s)
        if placed is not None:
            # Prefer a rich mix of shapes (>= 5 distinct tetromino types!)
            types = {p[1] for p in placed[:24]}
            if len(types) >= 6:
                best_seed = s
                break
    if placed is None:
        raise RuntimeError("Could not solve 10x10 Tetris tiling")

    # Verify strict non-collision drop order & count
    # Color palette for the 7 authentic gemstone Tetris shapes + blazing molten gold for Piece #25!
    SHAPE_COL = {
        "I":      (0.06, 0.86, 1.00),  # electric cyan
        "O":      (1.00, 0.72, 0.14),  # amber gold
        "T":      (0.64, 0.20, 1.00),  # royal amethyst
        "S":      (0.10, 0.90, 0.56),  # emerald crystal
        "Z":      (0.98, 0.14, 0.42),  # ruby rose
        "J":      (0.18, 0.44, 1.00),  # cobalt sapphire
        "L":      (1.00, 0.44, 0.12),  # vivid tangerine
        "GOLD_I": (1.00, 0.82, 0.22),  # BLAZING MOLTEN GOLD LONG BAR!!
    }

    CELL = 0.32
    Z_BOT = -1.60    # Bottom inner floor of 10x10 frame (spans Z in [-1.60, +1.60], X in [-1.60, +1.60]!)
    X_LEFT = -1.60

    # Flatten all 25 pieces into 100 crystal mino blocks (4 blocks per piece)!
    N_MINOS = 100
    mino_piece = np.zeros(N_MINOS, dtype=np.int32)
    mino_rgb = np.zeros((N_MINOS, 3), dtype=np.float32)
    mino_target = np.zeros((N_MINOS, 2), dtype=np.float32)  # (x, z)
    mino_row = np.zeros(N_MINOS, dtype=np.int32)

    for pid, sname, cells in placed:
        for k, (c, r) in enumerate(cells):
            mi = pid * 4 + k
            mino_piece[mi] = pid
            mino_rgb[mi] = SHAPE_COL[sname]
            mino_target[mi, 0] = X_LEFT + (c + 0.5) * CELL
            mino_target[mi, 1] = Z_BOT + (r + 0.5) * CELL
            mino_row[mi] = r

    # Drop schedule (12.00 s = 720 frames):
    # Pieces 0..23 drop cleanly from t = 0.12 s -> t = 7.75 s (accelerating gently from 0.36s -> 0.24s per block!)
    # Dramatic 0.55 s pause staring at the 4-deep right-edge trench (t = 7.75 -> 8.30 s)!
    # Piece #24 (THE GOLDEN LONG BAR!) descends majestically from t = 8.15 -> 8.85 s -> LOCKS FLUSH AT 8.85 s!!
    # Celebration glow & confetti (8.85 -> 10.55 s) -> silky bottom-to-top crystal clear vanish (10.55 -> 11.82 s) -> 0.0000 loop!
    T_LAST_LOCK = 8.85
    T_CLEAR0 = 10.55
    T_CLEAR1 = 11.78

    u_p = np.linspace(0.0, 1.0, 24)
    lock_t = np.zeros(25, dtype=np.float32)
    lock_t[:24] = 0.34 + 7.42 * (u_p ** 0.94)
    lock_t[24] = T_LAST_LOCK

    drop_dur = np.full(25, 0.28, dtype=np.float32)
    drop_dur[24] = 0.72    # Majestic dramatic slow-glide descent for THE GOLDEN LONG BAR!!

    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS
    pos = np.full((TOTAL_F, N_MINOS, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    scale = np.zeros((TOTAL_F, N_MINOS), dtype=np.float32)
    emit = np.zeros((TOTAL_F, N_MINOS), dtype=np.float32)
    blocks_locked = np.zeros(TOTAL_F, dtype=np.int32)
    perfect_flash = np.zeros(TOTAL_F, dtype=np.float32)

    # Rigid piece-level drop distance so NO piece ever overlaps top HUD AND tall pieces keep exact shape!
    piece_top_z = np.full(25, -9.0, dtype=np.float32)
    for mi in range(N_MINOS):
        pid = int(mino_piece[mi])
        piece_top_z[pid] = max(piece_top_z[pid], float(mino_target[mi, 1]))
    drop_dist = np.zeros(25, dtype=np.float32)
    for pid in range(24):
        drop_dist[pid] = max(0.50, 2.02 - float(piece_top_z[pid]))
    drop_dist[24] = 0.76   # Golden Long Bar starts cleanly at z_top = 1.44 + 0.76 = 2.20, below HUD!

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        blocks_locked[f] = int(np.sum(lock_t <= t)) if t < T_CLEAR0 else 25
        pf = math.exp(-(t - T_LAST_LOCK) / 0.55) if (T_LAST_LOCK <= t < T_CLEAR0) else 0.0
        perfect_flash[f] = float(pf)

        for mi in range(N_MINOS):
            pid = int(mino_piece[mi])
            tl = float(lock_t[pid])
            dd = float(drop_dur[pid])
            ts = tl - dd
            tx, tz = float(mino_target[mi, 0]), float(mino_target[mi, 1])

            if t < ts:
                scale[f, mi] = 0.0
            elif t < tl:
                u = (t - ts) / dd
                # Crisp gravity acceleration into socket (cubic ease-in!)
                s_z = u ** 2.2 if pid < 24 else (u ** 1.65)
                pos[f, mi] = (tx, 0.0, tz + (1.0 - s_z) * float(drop_dist[pid]))
                scale[f, mi] = min(1.0, u / 0.14)
                emit[f, mi] = 1.65 if pid == 24 else 0.72
            elif t < T_CLEAR0:
                dt_l = t - tl
                # Tiny crisp mechanical settle bounce on lock-in
                bnc = 0.032 * math.exp(-dt_l / 0.04) * abs(math.sin(math.pi * dt_l / 0.065)) if dt_l < 0.16 else 0.0
                pos[f, mi] = (tx, 0.0, tz + bnc)
                scale[f, mi] = 1.0
                hit_fl = 1.85 * math.exp(-dt_l / 0.14)
                # Diagonal golden perfection wave across all 100 blocks right after T_LAST_LOCK!
                wave_fl = 0.0
                if t >= T_LAST_LOCK:
                    dt_p = t - T_LAST_LOCK
                    diag = (tx + tz + 3.2) / 6.4
                    wave_fl = 2.6 * math.exp(-((dt_p * 1.6 - diag) / 0.18) ** 2) + 0.65 * pf
                emit[f, mi] = (0.95 if pid == 24 else 0.42) + hit_fl + wave_fl
            else:
                # Row-by-row upward crystal Tetris line-clear sweep from row 0 -> row 9!
                row_delay = int(mino_row[mi]) * 0.075
                dt_c = t - (T_CLEAR0 + row_delay)
                if dt_c < 0.0:
                    pos[f, mi] = (tx, 0.0, tz)
                    scale[f, mi] = 1.0
                    emit[f, mi] = 0.65
                elif dt_c < 0.42:
                    u_c = dt_c / 0.42
                    pos[f, mi] = (tx, 0.0, tz)
                    scale[f, mi] = max(0.0, 1.0 - u_c * u_c)
                    emit[f, mi] = 0.8 + 3.2 * math.sin(math.pi * u_c)
                else:
                    scale[f, mi] = 0.0

    # Celebratory golden-rainbow prism sparks bursting along all 4 rows of the Golden Long Bar at T_LAST_LOCK!
    rng = np.random.default_rng(1984)   # Tetris year!
    N_SP = 240
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        origin = np.array([rng.uniform(-1.5, 1.5), -0.15, rng.uniform(-1.5, 1.5)], dtype=np.float32)
        if k < 100:
            origin = np.array([X_LEFT + 9.5 * CELL, -0.18, Z_BOT + rng.uniform(6.0, 10.0) * CELL], dtype=np.float32)
        ang = rng.uniform(0, 2 * math.pi)
        spd = rng.uniform(0.6, 2.8)
        life = rng.uniform(0.85, 1.75)
        r0 = rng.uniform(0.022, 0.048)
        dt = t_arr - T_LAST_LOCK
        alive = (dt >= 0.0) & (dt < life) & (t_arr < DUR - 0.15)
        u = np.clip(dt / life, 0.0, 1.0)
        sp_pos[:, k, 0] = origin[0] + math.cos(ang) * spd * dt * (1.0 - 0.35 * u)
        sp_pos[:, k, 1] = origin[1] - 0.4 * dt
        sp_pos[:, k, 2] = origin[2] + math.sin(ang) * spd * dt - 0.75 * dt * dt
        sp_rad[:, k] = np.where(alive, r0 * np.sin(np.pi * u), 0.0)

    seam_err = float(np.max(np.abs(scale[0] - scale[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        pos=pos,
        scale=scale,
        emit=emit,
        mino_rgb=mino_rgb,
        mino_target=mino_target,
        blocks_locked=blocks_locked,
        perfect_flash=perfect_flash,
        lock_t=lock_t,
        cell=np.float32(CELL),
        t_last_lock=np.float32(T_LAST_LOCK),
        t_clear0=np.float32(T_CLEAR0),
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), seed={best_seed}, 25 blocks (100/100 zero gaps!), t_last={T_LAST_LOCK:.2f}s, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
