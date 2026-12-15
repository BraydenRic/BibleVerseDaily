"""Simulation for sort/ — "sorting 64 rainbow crystals by sound" (Comb/Insertion Sort + Iconic Verification Sweep!).

    ~/rifeenv/bin/python sim.py <out.npz>

64 beveled rainbow crystal bars start in vivid chaos, sort live via authentic Comb Sort into
a razor-sharp rainbow staircase (0.20–8.35 s), then fire the iconic left-to-right golden
verification sweep (8.40–10.25 s) before smoothly shuffling back to frame 0 (12.00 s = 720 f, 0.0000 loop!).
"""
import colorsys
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720       # 12.00 s exact!
DUR = TOTAL_F / FPS
N_BARS = 64


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def comb_sort_trace(arr):
    """Run authentic Comb Sort recording every swap event (i, j, arr_snapshot)."""
    a = list(arr)
    n = len(a)
    gap = n
    swapped = True
    events = []   # (i, j, val_i, val_j, snapshot)
    while gap > 1 or swapped:
        gap = max(1, int(gap / 1.32))
        swapped = False
        for i in range(n - gap):
            j = i + gap
            if a[i] > a[j]:
                a[i], a[j] = a[j], a[i]
                swapped = True
                events.append((i, j, a[i], a[j], a.copy()))
    return events


def main():
    out = sys.argv[1]
    rng = np.random.default_rng(8864)
    init_perm = np.arange(N_BARS, dtype=np.int32)
    rng.shuffle(init_perm)

    events = comb_sort_trace(init_perm)
    n_ev = len(events)

    # Timeline (12.00 s = 720 frames):
    T_SORT0 = 0.20
    T_SORT1 = 8.20     # Exact moment bar #64 locks into place -> 100% SORTED!
    T_VER0 = 8.35      # Iconic left-to-right verification sweep starts!
    T_VER1 = 9.95      # Verification sweep completes at bar #63 -> triumph chord!
    T_SHUF0 = 10.75    # Smooth morph back to init_perm for 0.0000 loop!

    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    # Event timestamps with slight organic acceleration (readable start -> dazzling finish!)
    u_ev = np.linspace(0.0, 1.0, n_ev)
    ev_t = (T_SORT0 + (T_SORT1 - T_SORT0) * (u_ev ** 0.92)).astype(np.float32)
    ev_i = np.array([e[0] for e in events], dtype=np.int32)
    ev_j = np.array([e[1] for e in events], dtype=np.int32)
    ev_val = np.array([e[3] for e in events], dtype=np.int32)

    # Bar heights & base RGB by rank 0..63 (Ruby -> Amber -> Gold -> Emerald -> Cyan -> Sapphire -> Violet!)
    rank_h = np.linspace(0.24, 2.55, N_BARS).astype(np.float32)
    rank_rgb = np.zeros((N_BARS, 3), dtype=np.float32)
    for r in range(N_BARS):
        hue = (0.97 - 0.80 * (r / (N_BARS - 1))) % 1.0   # rich ruby-rose -> gold -> emerald -> cyan -> royal violet!
        rank_rgb[r] = colorsys.hsv_to_rgb(hue, 0.86, 0.96)

    bar_x = np.linspace(-1.72, 1.72, N_BARS).astype(np.float32)
    heights = np.zeros((TOTAL_F, N_BARS), dtype=np.float32)
    bar_rgb = np.zeros((TOTAL_F, N_BARS, 3), dtype=np.float32)
    bar_emit = np.zeros((TOTAL_F, N_BARS), dtype=np.float32)
    pct_sorted = np.zeros(TOTAL_F, dtype=np.float32)
    scan_x = np.zeros(TOTAL_F, dtype=np.float32)
    scan_vis = np.zeros(TOTAL_F, dtype=np.float32)

    sorted_perm = np.arange(N_BARS, dtype=np.int32)
    COL_GOLD = np.array([1.00, 0.86, 0.34], dtype=np.float32)

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        if t < T_SORT0:
            perm = init_perm
            heights[f] = rank_h[perm]
            bar_rgb[f] = rank_rgb[perm]
            bar_emit[f] = 0.28
            pct_sorted[f] = 0.0
            scan_x[f] = float(bar_x[0])
            scan_vis[f] = 0.0
        elif t < T_SORT1:
            k = int(np.searchsorted(ev_t, t, side="right")) - 1
            k = max(0, min(k, n_ev - 1))
            perm = np.array(events[k][4], dtype=np.int32)
            heights[f] = rank_h[perm]
            bar_rgb[f] = rank_rgb[perm]
            bar_emit[f] = 0.28
            # Highlight the active swapped bars brightly!
            i_act, j_act = int(ev_i[k]), int(ev_j[k])
            bar_emit[f, i_act] = 3.2
            bar_emit[f, j_act] = 3.2
            bar_rgb[f, i_act] = 0.45 * bar_rgb[f, i_act] + 0.55 * COL_GOLD
            bar_rgb[f, j_act] = 0.45 * bar_rgb[f, j_act] + 0.55 * COL_GOLD
            # Smoothly rising sortedness metric (inversion-free fraction blended with progress!)
            in_place = np.mean(np.abs(perm - sorted_perm) <= 2)
            pct_sorted[f] = float(min(99.0, 100.0 * (0.65 * (k / n_ev) + 0.35 * in_place)))
            scan_x[f] = float(bar_x[j_act])
            scan_vis[f] = 1.0
        elif t < T_VER0:
            heights[f] = rank_h[sorted_perm]
            bar_rgb[f] = rank_rgb[sorted_perm]
            bar_emit[f] = 0.45
            pct_sorted[f] = 100.0
            scan_x[f] = float(bar_x[0])
            scan_vis[f] = 1.0
        elif t < T_VER1:
            u = (t - T_VER0) / (T_VER1 - T_VER0)
            head = u * (N_BARS - 1)
            heights[f] = rank_h[sorted_perm]
            bar_rgb[f] = rank_rgb[sorted_perm]
            idx_a = np.arange(N_BARS, dtype=np.float32)
            passed = idx_a <= head
            crest = np.exp(-((idx_a - head) / 2.2) ** 2)
            # Passed bars shine lush crystal brightness; crest pops champagne gold!
            bar_emit[f] = np.where(passed, 0.72, 0.32) + 2.8 * crest
            bar_rgb[f] = bar_rgb[f] * (1.0 - 0.55 * crest[:, None]) + COL_GOLD[None, :] * (0.55 * crest[:, None])
            pct_sorted[f] = 100.0
            scan_x[f] = float(bar_x[min(int(head), N_BARS - 1)])
            scan_vis[f] = 1.0
        elif t < T_SHUF0:
            dt_v = t - T_VER1
            pulse = math.exp(-dt_v / 0.45)
            heights[f] = rank_h[sorted_perm]
            bar_rgb[f] = rank_rgb[sorted_perm]
            bar_emit[f] = 0.65 + 1.15 * pulse
            pct_sorted[f] = 100.0
            scan_x[f] = float(bar_x[-1])
            scan_vis[f] = max(0.0, 1.0 - dt_v / 0.35)
        else:
            # Smooth rainbow wave morph back to EXACT init_perm for 0.0000 seam!
            u = float(smoothstep((t - T_SHUF0) / (DUR - T_SHUF0)))
            heights[f] = (1.0 - u) * rank_h[sorted_perm] + u * rank_h[init_perm]
            bar_rgb[f] = (1.0 - u) * rank_rgb[sorted_perm] + u * rank_rgb[init_perm]
            bar_emit[f] = 0.28 + 0.35 * math.sin(math.pi * u)
            pct_sorted[f] = float(100.0 * (1.0 - u))
            scan_x[f] = float(bar_x[0])
            scan_vis[f] = 0.0

    seam_err = float(np.max(np.abs(heights[0] - heights[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        bar_x=bar_x,
        heights=heights,
        bar_rgb=bar_rgb,
        bar_emit=bar_emit,
        pct_sorted=pct_sorted,
        scan_x=scan_x,
        scan_vis=scan_vis,
        ev_t=ev_t,
        ev_j=ev_j,
        ev_val=ev_val,
        t_sort1=np.float32(T_SORT1),
        t_ver0=np.float32(T_VER0),
        t_ver1=np.float32(T_VER1),
        t_shuf0=np.float32(T_SHUF0),
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_BARS} crystal bars, {n_ev} Comb Sort swaps, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
