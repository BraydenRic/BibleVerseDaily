"""Can you guess the song? — Infinite 3D crystal piano-key waterfall playing Beethoven's Fur Elise!

    ~/rifeenv/bin/python sim.py <out.npz>

35 floating beveled crystal keys positioned by musical pitch (X) along a descending vertical
staircase (Z). A gleaming pearl-gold marble follows exact parabolic gravity trajectories from
key i to key i+1, landing on every bar on the exact millisecond of each note in Fur Elise
(public domain, 1810). Periodic staircase wrap gives a mathematically infinite seamless loop!
"""
import colorsys
import math
import sys

import numpy as np

FPS = 60
STEP = 0.22   # 1 sixteenth note in 3/8 (~136 dotted-quarter BPM: crisp, lively, iconic!)
G = 9.2       # crisp bouncy gravity for gorgeous high parabolic arcs!

# Beethoven - Fur Elise (Bagatelle No. 25 in A minor, 1810 - public domain)
# (midi_note, duration_in_steps) -> 35 notes totaling exactly 52 steps = 11.44s!
NOTES = [
    # Phrase 1: E5 D#5 E5 D#5 E5 B4 D5 C5 A4
    (76, 1), (75, 1), (76, 1), (75, 1), (76, 1), (71, 1), (74, 1), (72, 1), (69, 3),
    # Phrase 2: C4 E4 A4 B4
    (60, 1), (64, 1), (69, 1), (71, 3),
    # Phrase 3: E4 G#4 B4 C5
    (64, 1), (68, 1), (71, 1), (72, 3),
    # Phrase 4: E4 E5 D#5 E5 D#5 E5 B4 D5 C5 A4
    (64, 1), (76, 1), (75, 1), (76, 1), (75, 1), (76, 1), (71, 1), (74, 1), (72, 1), (69, 3),
    # Phrase 5: C4 E4 A4 B4
    (60, 1), (64, 1), (69, 1), (71, 3),
    # Phrase 6 (resolution!): E4 C5 B4 A4 (4 steps + 2-step pickup = exact 6/8 unbroken loop!)
    (64, 1), (72, 1), (71, 1), (69, 4),
]

# Left-hand accompaniment bass root (MIDI) on downbeats for lush classical fullness!
# Maps note index -> bass chord MIDI list
BASS_CHORDS = {
    8:  [45, 52, 57],   # A minor (A2 E3 A3) on A4
    12: [40, 47, 52],   # E major (E2 B2 E3) on B4
    16: [45, 52, 57],   # A minor on C5
    26: [45, 52, 57],   # A minor on A4
    30: [40, 47, 52],   # E major on B4
    34: [45, 52, 57, 64],  # Resolution A minor warm chord!
}


def build_song():
    n_notes = len(NOTES)
    # Exact hit times
    hit_t = np.zeros(n_notes, np.float64)
    midi = np.zeros(n_notes, np.int32)
    cur_t = 0.0
    for i, (m, st) in enumerate(NOTES):
        hit_t[i] = cur_t
        midi[i] = m
        cur_t += st * STEP
    dur = cur_t
    total_f = int(round(dur * FPS))
    dur = total_f / FPS  # exact integer frame count for zero-seam wrap!

    # Key X mapped smoothly to piano pitch (C4=60 -> -0.68, E5=76 -> +0.68)
    # Add tiny horizontal offset on alternating E5/D#5 trills so the marble dances visibly!
    key_x = ((midi - 68.0) / 8.0) * 0.68
    for i in range(n_notes):
        if i > 0 and abs(key_x[i] - key_x[i - 1]) < 0.12:
            key_x[i] += 0.14 if (i % 2 == 0) else -0.14

    # Key Z descends linearly with time so camera scrolls downward at constant silky velocity!
    # Vertical drop per full cycle = V_SCROLL * dur
    V_SCROLL = 1.08
    key_z = -hit_t * V_SCROLL
    period_z = dur * V_SCROLL

    # Vivid jewel color per pitch class (golden amber -> rose -> violet -> sapphire -> cyan!)
    key_rgb = np.zeros((n_notes, 3), np.float32)
    for i in range(n_notes):
        u = (midi[i] - 60.0) / 16.0
        hue = (0.58 - 0.50 * u) % 1.0  # low notes deep sapphire-cyan, high notes rose-gold!
        key_rgb[i] = colorsys.hsv_to_rgb(hue, 0.85, 0.98)

    # Exact parabolic gravity trajectory from key i -> key (i+1) (wrapping periodically at end!)
    pos = np.zeros((total_f, 2), np.float32)
    cam_z = np.zeros(total_f, np.float32)
    cur_note = np.zeros(total_f, np.int32)

    for fr in range(total_f):
        t = fr / FPS
        # Find active arc interval [hit_t[i], next_t]
        i = int(np.searchsorted(hit_t, t, side="right")) - 1
        i = max(0, min(n_notes - 1, i))
        cur_note[fr] = i
        t0 = hit_t[i]
        if i < n_notes - 1:
            t1 = hit_t[i + 1]
            x0, z0 = key_x[i], key_z[i]
            x1, z1 = key_x[i + 1], key_z[i + 1]
        else:
            t1 = dur
            x0, z0 = key_x[i], key_z[i]
            x1, z1 = key_x[0], key_z[0] - period_z

        dt_arc = max(1e-4, t1 - t0)
        tau = t - t0
        # Exact constant-vx, exact parabolic gravity vz so marble lands dead-center on key (i+1)!
        vx = (x1 - x0) / dt_arc
        vz0 = (z1 - z0 + 0.5 * G * dt_arc * dt_arc) / dt_arc
        mx = x0 + vx * tau
        mz = z0 + vz0 * tau - 0.5 * G * tau * tau
        pos[fr] = (mx, mz)
        # Camera tracks constant smooth scroll velocity matching the periodic staircase!
        cam_z[fr] = -t * V_SCROLL - 0.05

    # Generate impact sparks on every key strike (wrap-aware!)
    rng = np.random.default_rng(1810)
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_rgb = [], [], [], [], [], [], [], []
    for i in range(n_notes):
        is_cadence = i in BASS_CHORDS
        cnt = 42 if is_cadence else 18
        sa = rng.uniform(0.15, math.pi - 0.15, cnt)
        spd = rng.uniform(0.45, 1.85 if is_cadence else 1.25, cnt)
        life = rng.uniform(0.40, 0.85 if is_cadence else 0.58, cnt)
        rad = rng.uniform(0.007, 0.017, cnt)
        sp_t.append(np.full(cnt, hit_t[i]))
        sp_x.append(np.full(cnt, key_x[i]) + rng.uniform(-0.08, 0.08, cnt))
        sp_z.append(np.full(cnt, key_z[i]) + 0.02)
        sp_vx.append(spd * np.cos(sa)); sp_vz.append(spd * np.sin(sa))
        sp_r.append(rad); sp_life.append(life)
        col = np.tile(key_rgb[i], (cnt, 1))
        gold_m = rng.uniform(0, 1, cnt) < 0.35
        col[gold_m] = np.array([1.0, 0.86, 0.42], np.float32)
        sp_rgb.append(col)

    return dict(
        fps=FPS, dur=np.float32(dur), period_z=np.float32(period_z), v_scroll=np.float32(V_SCROLL),
        ball_r=np.float32(0.052), n_notes=np.int32(n_notes),
        hit_t=hit_t.astype(np.float32), midi=midi,
        key_x=key_x.astype(np.float32), key_z=key_z.astype(np.float32), key_rgb=key_rgb,
        pos=pos, cam_z=cam_z, cur_note=cur_note,
        sp_t=np.concatenate(sp_t).astype(np.float32),
        sp_x=np.concatenate(sp_x).astype(np.float32),
        sp_z=np.concatenate(sp_z).astype(np.float32),
        sp_vx=np.concatenate(sp_vx).astype(np.float32),
        sp_vz=np.concatenate(sp_vz).astype(np.float32),
        sp_r=np.concatenate(sp_r).astype(np.float32),
        sp_life=np.concatenate(sp_life).astype(np.float32),
        sp_rgb=np.vstack(sp_rgb).astype(np.float32),
    )


if __name__ == "__main__":
    data = build_song()
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["pos"])
    # Periodic seam check: pos[-1] shifted up by period_z should match pos[0]!
    p_end_wrap = data["pos"][-1] + np.array([0.0, float(data["period_z"])])
    err = float(np.linalg.norm(data["pos"][0] - p_end_wrap))
    print(f"song sim (Fur Elise): {fr} frames ({fr/FPS:.2f}s), notes={int(data['n_notes'])}, "
          f"period_z={float(data['period_z']):.2f}m, wrap_err={err:.4f}")
