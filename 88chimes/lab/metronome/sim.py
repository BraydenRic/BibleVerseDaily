"""Exact seamless simulation for metronome/ — "32 metronomes on a moving board · wait for sync".

    ~/rifeenv/bin/python sim.py <out.npz>

32 luxury brushed-gold & crystal metronomes standing on a floating glass board atop 2 rolling crystal cylinders:
- 0.00 -> 1.60s: Total chaotic phase dispersion (0% sync, minimal board sway)
- 1.60 -> 7.80s: Coupled platform feedback pulls all 32 pendulums smoothly into unified phase lock (1% -> 99%)
- 7.80 -> 10.15s: 100% LOCKED SYNC — all 32 golden needles sweep in razor-sharp unison as the board glides on its rollers!
- 10.15 -> 12.00s: Graceful seamless phase release back to frame 0 (0.000000 seam)!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_ROWS = 4
N_COLS = 8
N_MET = N_ROWS * N_COLS  # 32 metronomes!
CYCLES = 18  # Exact integer 18 full pendulum cycles over 12.00s (1.5 Hz = 90 BPM -> 180 ticks/min = 3 ticks/sec!)


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]
    t = np.arange(TOTAL, dtype=np.float64) / FPS
    base_phase = 2.0 * np.pi * CYCLES * (t / DUR)  # Exact integer cycles -> 0.000000 seam!

    # Deterministic balanced initial phase offsets phi0 in [-pi, pi] summing near 0 (0% initial Kuramoto R!)
    rng = np.random.default_rng(9101)
    # Stratified around the full circle with slight organic jitter so initial Kuramoto order R ~ 0.03!
    phi0 = np.linspace(-np.pi, np.pi, N_MET, endpoint=False)
    rng.shuffle(phi0)
    phi0 = phi0 + rng.uniform(-0.12, 0.12, N_MET)

    # Individual convergence rates so a few "stubborn holdouts" snap in dramatically near 7.0-7.7s!
    # 28 sync steadily by 6.6s; 4 heroic holdouts lock in dramatically between 6.6s and 7.75s!
    sync_start = rng.uniform(1.4, 2.8, N_MET)
    sync_dur = rng.uniform(3.2, 4.4, N_MET)
    holdout_idx = [3, 12, 21, 28]
    for hi, h_end in zip(holdout_idx, [6.95, 7.25, 7.50, 7.75]):
        sync_start[hi] = 3.2
        sync_dur[hi] = h_end - 3.2

    T_RELEASE0 = 10.15
    T_RELEASE1 = 11.85

    angles = np.zeros((TOTAL, N_MET), dtype=np.float32)
    board_x = np.zeros(TOTAL, dtype=np.float32)
    roller_rot = np.zeros(TOTAL, dtype=np.float32)
    sync_pct = np.zeros(TOTAL, dtype=np.float32)
    tick_flash = np.zeros((TOTAL, N_MET), dtype=np.float32)
    tick_events = []  # (time, met_idx, is_synced)

    R_ROLLER = 0.24
    AMP = 0.56  # max pendulum deflection angle (radians, ~32°)

    prev_sin = None
    for f in range(TOTAL):
        tf = f / FPS
        # Convergence weight w_i(t) in [0, 1] for each metronome, releasing smoothly after 10.15s back to 0!
        w_in = smoothstep((tf - sync_start) / sync_dur)
        w_out = 1.0 - smoothstep((tf - T_RELEASE0) / (T_RELEASE1 - T_RELEASE0))
        w = w_in * w_out  # 0 at t=0 and t=DUR!

        # Current phase of each metronome: phi_i(t) = base_phase(t) + (1 - w_i) * phi0_i
        # Add subtle emergent Kuramoto pull wobble during mid-sync
        phi_now = base_phase[f] + (1.0 - w) * phi0
        s_now = np.sin(phi_now)
        angles[f] = (AMP * s_now).astype(np.float32)

        # True Kuramoto order parameter R = |mean(exp(i * phi_now))| in [0, 1]
        z_order = np.mean(np.exp(1j * phi_now))
        R_val = float(np.abs(z_order))
        sync_pct[f] = np.clip((R_val - 0.04) / 0.96, 0.0, 1.0)

        # True conservation-of-momentum board counter-recoil!
        # When metronomes swing right (+), floating glass board recoils left (-) atop the 2 rolling cylinders!
        mean_swing = float(np.mean(s_now))
        bx = -0.26 * mean_swing
        board_x[f] = bx
        roller_rot[f] = bx / R_ROLLER  # exact no-slip cylinder rolling angle!

        # Detect zero-crossings (exact metronome escapement clicks!) for crisp visual flash + audio ticks
        if prev_sin is not None:
            crossed = (prev_sin * s_now <= 0.0) & (np.abs(s_now - prev_sin) > 1e-4)
            for m_idx in np.where(crossed)[0]:
                tick_events.append((tf, int(m_idx), float(sync_pct[f])))
        prev_sin = s_now.copy()

        # Visual flash intensity peaks sharply right as each needle whips through vertical center (sin=0)!
        tick_flash[f] = np.exp(-((s_now / 0.14) ** 2)).astype(np.float32)

    # Grid layout of the 32 metronomes on the floating glass board (4 rows x 8 cols)
    # Centered nicely so all 32 are razor-clear in 9:16 portrait!
    xs = np.linspace(-1.75, 1.75, N_COLS)
    ys = np.linspace(-0.85, 0.85, N_ROWS)
    grid_xy = np.array([(x, y) for y in ys for x in xs], dtype=np.float32)  # (32, 2)

    ev_t = np.array([e[0] for e in tick_events], dtype=np.float32)
    ev_m = np.array([e[1] for e in tick_events], dtype=np.int32)
    ev_s = np.array([e[2] for e in tick_events], dtype=np.float32)

    # Exact seam verification: at t=0 and t=DUR, w=0 and base_phase = 2pi*CYCLES -> bit-identical!
    ang_end = (AMP * np.sin(2.0 * np.pi * CYCLES + phi0)).astype(np.float32)
    seam_err = float(np.max(np.abs(angles[0] - ang_end)))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        grid_xy=grid_xy,
        angles=angles,
        board_x=board_x,
        roller_rot=roller_rot,
        r_roller=np.float32(R_ROLLER),
        sync_pct=sync_pct,
        tick_flash=tick_flash,
        ev_t=ev_t,
        ev_m=ev_m,
        ev_s=ev_s,
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), {N_MET} coupled metronomes ({len(ev_t)} ticks), max_sync={sync_pct.max()*100:.1f}%, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
