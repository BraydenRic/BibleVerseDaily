"""Simulation for maze/ — "watch light solve a 17x17 crystal maze" (3D BFS Flood-Fill + Golden Solution Surge!).

    ~/rifeenv/bin/python sim.py <out.npz>

Deterministic 17x17 raised brushed-gold crystal labyrinth:
- 0.15–7.55 s: electric cyan light floods every corridor via true Breadth-First Search (BFS),
  branching down forks and cooling dead ends into deep sapphire-indigo
- 7.55 s: wavefront reaches the Golden Exit Diamond! Dead ends dim dark!
- 7.65–9.25 s: blazing molten-gold crystal ribbon + golden orb rockets from Start -> Exit along
  the exact shortest path ("SOLVED!")
- 10.55–12.00 s: golden path sweeps smoothly out the exit -> exact 0.0000 loop seam!
"""
from collections import deque
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720       # 12.00 s exact!
DUR = TOTAL_F / FPS
GRID = 17           # 17x17 (8x8 rooms + borders -> rich winding crystal labyrinth!)


def generate_maze(seed):
    """Generate a perfect maze (0 = corridor, 1 = wall) with a long, dramatic winding path."""
    rng = np.random.default_rng(seed)
    grid = np.ones((GRID, GRID), dtype=np.int32)
    start = (1, 1)
    goal = (GRID - 2, GRID - 2)
    grid[start] = 0
    stack = [start]
    while stack:
        r, c = stack[-1]
        dirs = [(-2, 0), (2, 0), (0, -2), (0, 2)]
        rng.shuffle(dirs)
        carved = False
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if 1 <= nr < GRID - 1 and 1 <= nc < GRID - 1 and grid[nr, nc] == 1:
                grid[r + dr // 2, c + dc // 2] = 0
                grid[nr, nc] = 0
                stack.append((nr, nc))
                carved = True
                break
        if not carved:
            stack.pop()
    return grid, start, goal


def solve_bfs(grid, start, goal):
    """Run true BFS from start, returning step distances and shortest path to goal."""
    dist = np.full((GRID, GRID), -1, dtype=np.int32)
    parent = {}
    q = deque([start])
    dist[start] = 0
    while q:
        r, c = q.popleft()
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < GRID and 0 <= nc < GRID and grid[nr, nc] == 0 and dist[nr, nc] == -1:
                dist[nr, nc] = dist[r, c] + 1
                parent[(nr, nc)] = (r, c)
                q.append((nr, nc))
    # Reconstruct shortest path from start -> goal
    path = []
    cur = goal
    while cur != start:
        path.append(cur)
        cur = parent[cur]
    path.append(start)
    path.reverse()
    return dist, path


def cell_to_xy(r, c, cell_sz=0.22):
    """Map grid (r, c) -> centered world (x, y) where (1,1) is top-left and (15,15) is bottom-right."""
    half = (GRID - 1) * 0.5
    x = (c - half) * cell_sz
    y = (half - r) * cell_sz
    return float(x), float(y)


def main():
    out = sys.argv[1]
    # Search for a gorgeous high-drama maze: long winding shortest path (~48–62 steps)
    # where the BFS reaches the goal near the very end of exploring almost the whole maze!
    best = None
    for seed in range(1, 300):
        grid, start, goal = generate_maze(seed)
        dist, path = solve_bfs(grid, start, goal)
        d_goal = int(dist[goal])
        d_max = int(np.max(dist))
        # We want goal discovered late (>= 88% of d_max) AND a juicy winding path (>= 48 steps)!
        if 48 <= d_goal <= 64 and d_goal >= 0.88 * d_max:
            score = d_goal + 20.0 * (d_goal / max(d_max, 1))
            if best is None or score > best[0]:
                best = (score, seed, grid, start, goal, dist, path)
    if best is None:
        raise RuntimeError("No dramatic maze seed found")
    _, seed, grid, start, goal, dist, path = best
    d_goal = int(dist[goal])
    n_path = len(path)

    # Extract wall cells and corridor cells
    wall_rc = np.argwhere(grid == 1)
    corr_rc = np.argwhere(grid == 0)
    n_walls = len(wall_rc)
    n_corr = len(corr_rc)

    CELL = 0.215
    wall_xy = np.array([cell_to_xy(r, c, CELL) for r, c in wall_rc], dtype=np.float32)
    corr_xy = np.array([cell_to_xy(r, c, CELL) for r, c in corr_rc], dtype=np.float32)
    corr_dist = np.array([dist[r, c] for r, c in corr_rc], dtype=np.int32)

    path_set = {rc: idx for idx, rc in enumerate(path)}
    corr_path_idx = np.array([path_set.get((int(r), int(c)), -1) for r, c in corr_rc], dtype=np.int32)
    path_xy = np.array([cell_to_xy(r, c, CELL) for r, c in path], dtype=np.float32)

    # Timeline (12.00 s = 720 frames):
    T_START = 0.15
    T_FOUND = 7.45       # Exact moment cyan BFS wave hits Golden Exit Diamond!
    T_GOLD0 = 7.65       # Golden solution beam starts rocketing Start -> Exit
    T_GOLD1 = 9.25       # Golden beam slams into Exit Diamond -> victory burst!
    T_CLEAR0 = 10.65     # Golden beam sweeps smoothly out Exit -> spotless loop at 12.00s!
    T_CLEAR1 = 11.82

    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    # Per-frame tile state:
    # tile_rgb: (F, n_corr, 3) & tile_emit: (F, n_corr)
    tile_rgb = np.zeros((TOTAL_F, n_corr, 3), dtype=np.float32)
    tile_emit = np.zeros((TOTAL_F, n_corr), dtype=np.float32)
    wave_step_f = np.zeros(TOTAL_F, dtype=np.float32)
    gold_prog = np.zeros(TOTAL_F, dtype=np.float32)
    gold_tail = np.zeros(TOTAL_F, dtype=np.float32)
    orb_pos = np.full((TOTAL_F, 3), np.array([path_xy[0, 0], path_xy[0, 1], -5.0], dtype=np.float32), dtype=np.float32)
    orb_scale = np.zeros(TOTAL_F, dtype=np.float32)
    goal_burst = np.zeros(TOTAL_F, dtype=np.float32)

    COL_DARK = np.array([0.02, 0.03, 0.06], dtype=np.float32)
    COL_CYAN = np.array([0.12, 0.94, 1.00], dtype=np.float32)
    COL_BLUE = np.array([0.14, 0.34, 0.95], dtype=np.float32)
    COL_GOLD = np.array([1.00, 0.78, 0.22], dtype=np.float32)

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        # Current BFS front distance (smooth float!)
        if t < T_START:
            w_front = -2.0
        elif t < T_FOUND:
            u = (t - T_START) / (T_FOUND - T_START)
            w_front = u * d_goal
        else:
            w_front = float(d_goal + 10)
        wave_step_f[f] = max(0.0, min(float(d_goal), w_front))

        # Solution gold head & tail along 0..n_path-1
        if t < T_GOLD0:
            g_head, g_tail = -1.0, -1.0
        elif t < T_GOLD1:
            u = (t - T_GOLD0) / (T_GOLD1 - T_GOLD0)
            g_head = u * (n_path - 1)
            g_tail = -1.0
        elif t < T_CLEAR0:
            g_head = float(n_path - 1)
            g_tail = -1.0
        elif t < T_CLEAR1:
            u = (t - T_CLEAR0) / (T_CLEAR1 - T_CLEAR0)
            g_head = float(n_path - 1)
            g_tail = u * (n_path + 3.0)
        else:
            g_head, g_tail = -1.0, -1.0

        gold_prog[f] = max(0.0, min(1.0, g_head / max(n_path - 1, 1))) if g_head >= 0 else 0.0
        gold_tail[f] = max(0.0, min(1.0, g_tail / max(n_path - 1, 1))) if g_tail >= 0 else 0.0

        # Golden runner orb riding at g_head during T_GOLD0..T_GOLD1 (and glowing softly at goal until T_CLEAR0!)
        if T_GOLD0 <= t < T_CLEAR0:
            idx_f = max(0.0, min(float(n_path - 1.001), g_head))
            i0 = int(math.floor(idx_f))
            i1 = min(i0 + 1, n_path - 1)
            a = idx_f - i0
            xy = (1.0 - a) * path_xy[i0] + a * path_xy[i1]
            orb_pos[f] = (xy[0], xy[1], 0.16)
            fade_in = min(1.0, (t - T_GOLD0) / 0.12)
            orb_scale[f] = fade_in * (1.0 if t < T_GOLD1 else max(0.0, 1.0 - (t - T_GOLD1) / 0.35))
        else:
            orb_scale[f] = 0.0

        # Goal exit diamond triumph pulse at T_FOUND and T_GOLD1!
        b1 = math.exp(-(t - T_FOUND) / 0.25) if t >= T_FOUND else 0.0
        b2 = 1.45 * math.exp(-(t - T_GOLD1) / 0.55) if (T_GOLD1 <= t < T_CLEAR0) else 0.0
        goal_burst[f] = float(b1 + b2)

        # Fade factor for dead-end cyan/blue tiles right after T_FOUND!
        dead_fade = 1.0 if t < T_FOUND else max(0.0, 1.0 - (t - T_FOUND) / 0.52)

        # Vectorized tile coloring for all n_corr corridor cells!
        age = w_front - corr_dist   # >0 means visited by BFS
        visited = age >= 0.0
        # Bright leading wave flash right at front (age in 0..2.8), cooling to deep sapphire-blue
        front_u = np.clip(1.0 - age / 3.2, 0.0, 1.0) * visited
        cool_u = np.clip(age / 3.2, 0.0, 1.0) * visited

        rgb = np.broadcast_to(COL_DARK, (n_corr, 3)).copy()
        emit = np.zeros(n_corr, dtype=np.float32)

        if np.any(visited) and dead_fade > 0.005:
            c_bfs = COL_CYAN[None, :] * front_u[:, None] + COL_BLUE[None, :] * cool_u[:, None]
            e_bfs = (2.85 * front_u + 0.42 * cool_u) * dead_fade
            rgb = np.where(visited[:, None], c_bfs * dead_fade + COL_DARK[None, :] * (1.0 - dead_fade), rgb)
            emit = np.where(visited, e_bfs, emit)

        # Override with blazing Golden Solution Path!
        if g_head >= 0.0:
            on_path = (corr_path_idx >= 0) & (corr_path_idx <= g_head) & (corr_path_idx >= g_tail)
            if np.any(on_path):
                head_dist = np.clip(1.0 - (g_head - corr_path_idx) / 4.5, 0.0, 1.0)
                tail_fade = np.clip((corr_path_idx - g_tail) / 3.5, 0.0, 1.0) if g_tail >= 0 else np.ones(n_corr, np.float32)
                e_gold = (2.15 + 1.85 * head_dist + 0.9 * b2) * tail_fade
                rgb = np.where(on_path[:, None], COL_GOLD[None, :], rgb)
                emit = np.where(on_path, e_gold, emit)

        tile_rgb[f] = rgb
        tile_emit[f] = emit

    # Audio event list: BFS wave steps (0..d_goal) with centroid X for lush stereo panning!
    step_t = np.linspace(T_START, T_FOUND, d_goal + 1).astype(np.float32)
    step_x = np.zeros(d_goal + 1, dtype=np.float32)
    for s in range(d_goal + 1):
        xs = corr_xy[corr_dist == s, 0]
        step_x[s] = float(np.mean(xs)) if len(xs) > 0 else 0.0

    # Check exact loop seam!
    seam_err = float(np.max(np.abs(tile_emit[0] - tile_emit[-1])))

    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        grid_n=np.int32(GRID),
        cell=np.float32(CELL),
        wall_xy=wall_xy,
        corr_xy=corr_xy,
        path_xy=path_xy,
        start_xy=np.array(cell_to_xy(*start, CELL), dtype=np.float32),
        goal_xy=np.array(cell_to_xy(*goal, CELL), dtype=np.float32),
        tile_rgb=tile_rgb,
        tile_emit=tile_emit,
        wave_step_f=wave_step_f,
        gold_prog=gold_prog,
        gold_tail=gold_tail,
        orb_pos=orb_pos,
        orb_scale=orb_scale,
        goal_burst=goal_burst,
        d_goal=np.int32(d_goal),
        n_path=np.int32(n_path),
        step_t=step_t,
        step_x=step_x,
        t_start=np.float32(T_START),
        t_found=np.float32(T_FOUND),
        t_gold0=np.float32(T_GOLD0),
        t_gold1=np.float32(T_GOLD1),
        t_clear0=np.float32(T_CLEAR0),
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), seed={seed}, walls={n_walls}, corr={n_corr}, shortest_path={n_path} steps (d_goal={d_goal}), seam_err={seam_err:.4f}")


if __name__ == "__main__":
    main()
