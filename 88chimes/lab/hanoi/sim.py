"""Deterministic optimal-solver sim for hanoi/ — "6 golden rings · Tower of Hanoi · 63 moves".

    ~/rifeenv/bin/python sim.py <out.npz>

3 tapered brushed-gold obelisk pegs atop an obsidian-marble temple plinth holding 6 graduated
faceted jewel-crystal & gold rings. Executes the exact 63-move optimal recursive Tower of Hanoi
solution (2^6 - 1 = 63 moves, accelerating cleanly from Move 1 -> Move 63 SOLVED!), never placing
a larger ring on a smaller ring, then smoothly gliding the solved stack back to Peg 1 (exact loop!).
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

N_DISCS = 6  # 0 = smallest (top), 5 = largest (bottom) -> 2^6 - 1 = 63 exact moves!
PEG_X = [-1.28, 0.0, 1.28]
BASE_Z = -1.10
DISC_H = 0.165
PEG_TOP_Z = BASE_Z + 1.48


def solve_hanoi(n, src, dst, aux, out):
    if n == 0:
        return
    solve_hanoi(n - 1, src, aux, dst, out)
    out.append((n - 1, src, dst))  # move disc (n-1) from src -> dst
    solve_hanoi(n - 1, aux, dst, src, out)


def main():
    out_path = sys.argv[1]
    moves = []
    solve_hanoi(N_DISCS, 0, 2, 1, moves)
    assert len(moves) == 63

    # Precompute peg stack heights before and after every move (for exact vertical lift & drop!)
    stacks = [list(range(N_DISCS - 1, -1, -1)), [], []]  # bottom-to-top: [5,4,3,2,1,0] on peg 0
    move_specs = []  # (disc_id, src_peg, src_slot, dst_peg, dst_slot)
    for disc, src, dst in moves:
        assert stacks[src][-1] == disc
        src_slot = len(stacks[src]) - 1
        stacks[src].pop()
        if stacks[dst]:
            assert stacks[dst][-1] > disc  # Tower of Hanoi invariant verified!
        dst_slot = len(stacks[dst])
        stacks[dst].append(disc)
        move_specs.append((disc, src, src_slot, dst, dst_slot))
    assert stacks[2] == list(range(N_DISCS - 1, -1, -1))

    # Timeline:
    # 0.18 .. 8.85s: 63 smoothly accelerating optimal Hanoi moves!
    # 8.85 .. 10.45s: 63/63 SOLVED! golden celebration glow on Peg 3
    # 10.45 .. 11.82s: Graceful coordinated levitation-glide carrying all 6 rings smoothly back to Peg 1!
    T0 = 0.18
    T_SOLVED = 8.85
    T_HOLD1 = 10.45
    T_RESET1 = 11.82

    move_t = np.zeros(64, dtype=np.float32)
    for k in range(64):
        u = (k / 63.0) ** 0.84
        move_t[k] = T0 + (T_SOLVED - T0) * u

    # Ring geometry & luxury jewel palette (largest=Royal Sapphire bottom -> smallest=Blazing Gold crown!)
    disc_rad = np.array([0.24, 0.30, 0.36, 0.42, 0.48, 0.54], dtype=np.float32)  # idx 0=top small .. 5=bottom large
    disc_rgb = np.array([
        [1.00, 0.84, 0.28],  # Disc 0 (smallest): Blazing Liquid Gold
        [1.00, 0.34, 0.58],  # Disc 1: Royal Ruby Rose
        [0.74, 0.40, 1.00],  # Disc 2: Amethyst
        [0.20, 0.88, 1.00],  # Disc 3: Electric Cyan
        [0.18, 0.94, 0.62],  # Disc 4: Emerald
        [0.24, 0.54, 1.00],  # Disc 5 (largest): Deep Royal Sapphire
    ], dtype=np.float32)

    disc_pos = np.zeros((TOTAL, N_DISCS, 3), dtype=np.float32)
    disc_glow = np.zeros((TOTAL, N_DISCS), dtype=np.float32)
    move_cnt = np.zeros(TOTAL, dtype=np.int32)

    # Track resting state after each move k in [0..63]
    state_peg = np.zeros((64, N_DISCS), dtype=np.int32)
    state_slot = np.zeros((64, N_DISCS), dtype=np.int32)
    cur_st = [list(range(N_DISCS - 1, -1, -1)), [], []]
    for d_i in range(N_DISCS):
        state_peg[0, d_i] = 0
        state_slot[0, d_i] = N_DISCS - 1 - d_i
    for k, (disc, src, s_slot, dst, d_slot) in enumerate(move_specs):
        state_peg[k + 1] = state_peg[k]
        state_slot[k + 1] = state_slot[k]
        state_peg[k + 1, disc] = dst
        state_slot[k + 1, disc] = d_slot

    for f in range(TOTAL):
        t = f / FPS
        if t < T0:
            for d_i in range(N_DISCS):
                disc_pos[f, d_i] = (PEG_X[0], 0.0, BASE_Z + (N_DISCS - 1 - d_i + 0.5) * DISC_H)
            move_cnt[f] = 0
        elif t < T_SOLVED:
            k = int(np.searchsorted(move_t, t, side="right")) - 1
            k = max(0, min(62, k))
            move_cnt[f] = k + 1
            disc_m, src, s_slot, dst, d_slot = move_specs[k]
            u = (t - float(move_t[k])) / max(float(move_t[k + 1] - move_t[k]), 1e-4)

            # Place all stationary discs neatly on their current pegs
            for d_i in range(N_DISCS):
                if d_i == disc_m:
                    continue
                pg = int(state_peg[k, d_i])
                sl = int(state_slot[k, d_i])
                disc_pos[f, d_i] = (PEG_X[pg], 0.0, BASE_Z + (sl + 0.5) * DISC_H)

            # Active disc: crisp 3-phase museum-smooth Hanoi arc (lift off peg -> glide over -> drop cleanly onto target peg!)
            x0, z0 = PEG_X[src], BASE_Z + (s_slot + 0.5) * DISC_H
            x1, z1 = PEG_X[dst], BASE_Z + (d_slot + 0.5) * DISC_H
            z_clear = PEG_TOP_Z + 0.20
            if u < 0.28:
                ul = u / 0.28
                s = ul * ul * (3.0 - 2.0 * ul)
                px, pz = x0, z0 + (z_clear - z0) * s
            elif u < 0.72:
                ug = (u - 0.28) / 0.44
                s = ug * ug * (3.0 - 2.0 * ug)
                px = x0 + (x1 - x0) * s
                pz = z_clear + 0.14 * math.sin(math.pi * ug)
            else:
                ud = (u - 0.72) / 0.28
                s = ud * ud * (3.0 - 2.0 * ud)
                px, pz = x1, z_clear + (z1 - z_clear) * s
            disc_pos[f, disc_m] = (px, 0.0, pz)
            disc_glow[f, disc_m] = 4.2
        elif t < T_HOLD1:
            move_cnt[f] = 63
            dt_s = t - T_SOLVED
            for d_i in range(N_DISCS):
                disc_pos[f, d_i] = (PEG_X[2], 0.0, BASE_Z + (N_DISCS - 1 - d_i + 0.5) * DISC_H)
                disc_glow[f, d_i] = 2.8 + 3.2 * math.exp(-dt_s * 2.2)
        elif t < T_RESET1:
            # Smooth synchronized golden levitation sweep returning full tower cleanly from Peg 3 -> Peg 1!
            move_cnt[f] = 0
            u = (t - T_HOLD1) / (T_RESET1 - T_HOLD1)
            for d_i in range(N_DISCS):
                # Slight staggered waterfall return!
                ul = float(np.clip((u - 0.04 * d_i) / 0.76, 0.0, 1.0))
                s = ul * ul * (3.0 - 2.0 * ul)
                z_home = BASE_Z + (N_DISCS - 1 - d_i + 0.5) * DISC_H
                px = PEG_X[2] * (1.0 - s) + PEG_X[0] * s
                pz = z_home + (PEG_TOP_Z + 0.35 - z_home) * math.sin(math.pi * ul)
                disc_pos[f, d_i] = (px, 0.0, pz)
                disc_glow[f, d_i] = 2.2 * (1.0 - ul)
        else:
            move_cnt[f] = 0
            for d_i in range(N_DISCS):
                disc_pos[f, d_i] = (PEG_X[0], 0.0, BASE_Z + (N_DISCS - 1 - d_i + 0.5) * DISC_H)

        # Residual landing shimmer for recently placed discs!
        if t < T_SOLVED:
            for k in range(63):
                dt = t - float(move_t[k + 1])
                if 0.0 <= dt < 0.45:
                    dm = move_specs[k][0]
                    disc_glow[f, dm] = max(disc_glow[f, dm], 3.8 * math.exp(-dt * 6.0))

    seam_err = float(np.max(np.abs(disc_pos[0] - disc_pos[-1])))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        peg_x=np.array(PEG_X, dtype=np.float32),
        base_z=BASE_Z,
        peg_top_z=PEG_TOP_Z,
        disc_h=DISC_H,
        disc_rad=disc_rad,
        disc_rgb=disc_rgb,
        disc_pos=disc_pos,
        disc_glow=disc_glow,
        move_cnt=move_cnt,
        move_t=move_t,
        move_discs=np.array([m[0] for m in move_specs], dtype=np.int32),
        move_dsts=np.array([m[3] for m in move_specs], dtype=np.int32),
        t_solved=T_SOLVED,
        t_hold1=T_HOLD1,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), 6-disc 63-move Tower of Hanoi, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
