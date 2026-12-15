"""Simulation for ode/ — "can you guess the song?" (Beethoven's Ode to Joy, Symphony No. 9, 1824, Public Domain).

    ~/rifeenv/bin/python sim.py <out.npz>

Verbatim 32-beat Ode to Joy theme in original D Major (150 BPM = 24 frames/beat -> 768 f = 12.80 s exact!):
30 beveled sapphire-gold crystal slabs arranged in a 360° circular royal amphitheater whose
elevations trace the exact melodic contour of Beethoven's melody, struck sequentially by a glowing
gold pearl bounding in parabolic arcs around the crown (0.0000 loop!).
"""
import math
import sys
import numpy as np

FPS = 60
BEAT_F = 24         # 24 frames per quarter note = 0.400 s -> 150 BPM exact!
TOTAL_BEATS = 32    # 8 bars of 4/4 = 32 quarter beats!
TOTAL_F = TOTAL_BEATS * BEAT_F   # 768 frames = 12.80 s exact!
DUR = TOTAL_F / FPS

# Verbatim Beethoven Symphony No. 9 "Ode to Joy" in D Major: (beat_start, midi, bass_root_or_0)
SCORE = [
    # Phrase 1 (Bars 1-4: 0..16 beats)
    (0.0,  78, 50),  # F#5 (D)
    (1.0,  78, 0),   # F#5
    (2.0,  79, 55),  # G5  (G/D)
    (3.0,  81, 0),   # A5
    (4.0,  81, 57),  # A5  (A7)
    (5.0,  79, 0),   # G5
    (6.0,  78, 50),  # F#5 (D)
    (7.0,  76, 57),  # E5  (A)
    (8.0,  74, 50),  # D5  (D)
    (9.0,  74, 0),   # D5
    (10.0, 76, 57),  # E5  (A)
    (11.0, 78, 0),   # F#5
    (12.0, 78, 50),  # F#5 (1.5 beats - D)
    (13.5, 76, 57),  # E5  (0.5 beat  - A)
    (14.0, 76, 57),  # E5  (2.0 beats - A half cadence!)
    # Phrase 2 (Bars 5-8: 16..32 beats)
    (16.0, 78, 50),  # F#5 (D)
    (17.0, 78, 0),   # F#5
    (18.0, 79, 55),  # G5  (G)
    (19.0, 81, 0),   # A5
    (20.0, 81, 57),  # A5  (A)
    (21.0, 79, 47),  # G5  (Bm)
    (22.0, 78, 50),  # F#5 (D/A)
    (23.0, 76, 57),  # E5  (A7)
    (24.0, 74, 50),  # D5  (D)
    (25.0, 74, 0),   # D5
    (26.0, 76, 55),  # E5  (G)
    (27.0, 78, 57),  # F#5 (A)
    (28.0, 76, 57),  # E5  (1.5 beats - A7)
    (29.5, 74, 50),  # D5  (0.5 beat  - D)
    (30.0, 74, 50),  # D5  (2.0 beats - D triumphant tonic!)
]

N_STEPS = len(SCORE)  # 30 crystal steps arranged evenly around a 360° golden crown!


def main():
    out = sys.argv[1]
    hit_t = np.array([b * BEAT_F / FPS for b, _, _ in SCORE], dtype=np.float32)
    hit_midi = np.array([m for _, m, _ in SCORE], dtype=np.int32)
    hit_bass = np.array([bm for _, _, bm in SCORE], dtype=np.int32)

    # Circular 360° Pitch-Sculpted Royal Crystal Amphitheater!
    # Angle sweeps clockwise starting from top-back -> front -> right -> back (visually clear!)
    R_RING = 1.88
    step_ang = np.array([math.pi * 0.5 - k * (2.0 * math.pi / N_STEPS) for k in range(N_STEPS)], dtype=np.float32)
    # Pitch height maps D5(74)..A5(81) cleanly onto sculpted pedestal heights 0.35..1.18!
    step_h = np.array([0.38 + 0.115 * (m - 74) for m in hit_midi], dtype=np.float32)
    step_xy = np.stack([R_RING * np.cos(step_ang), R_RING * np.sin(step_ang)], axis=1).astype(np.float32)

    # Parabolic hopping trajectory of the glowing gold pearl around all 30 steps (cyclic 0.0000 seam!)
    orb = np.zeros((TOTAL_F, 3), dtype=np.float32)
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    def top_pt(k):
        return np.array([step_xy[k, 0], step_xy[k, 1], step_h[k] + 0.135], dtype=np.float32)

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        idx_next = int(np.searchsorted(hit_t, t, side="right"))
        if idx_next == 0:
            i0, i1 = N_STEPS - 1, 0
            t0, t1 = float(hit_t[i0]) - DUR, float(hit_t[i1])
        elif idx_next >= N_STEPS:
            i0, i1 = N_STEPS - 1, 0
            t0, t1 = float(hit_t[i0]), float(hit_t[i1]) + DUR
        else:
            i0, i1 = idx_next - 1, idx_next
            t0, t1 = float(hit_t[i0]), float(hit_t[i1])
        span = max(t1 - t0, 1e-4)
        u = np.clip((t - t0) / span, 0.0, 1.0)
        p0, p1 = top_pt(i0), top_pt(i1)
        # Follow ring radius smoothly so leaps trace the golden crown!
        ang0, ang1 = float(step_ang[i0]), float(step_ang[i1])
        dang = (ang1 - ang0 + math.pi) % (2 * math.pi) - math.pi
        ang_u = ang0 + u * dang
        pos = np.array([R_RING * math.cos(ang_u), R_RING * math.sin(ang_u), (1.0 - u) * p0[2] + u * p1[2]], dtype=np.float32)
        # Parabolic gravity bounce arc height scales smoothly with note duration!
        arc_h = 0.28 + 0.52 * min(span, 0.85)
        pos[2] += arc_h * 4.0 * u * (1.0 - u)
        orb[f] = pos

    # Cyclic step glow & spring recoil!
    step_glow = np.zeros((TOTAL_F, N_STEPS), dtype=np.float32)
    step_dip = np.zeros((TOTAL_F, N_STEPS), dtype=np.float32)
    for k in range(N_STEPS):
        dt = (t_arr - float(hit_t[k])) % DUR
        step_glow[:, k] = np.exp(-dt / 0.55) * (dt < 3.5)
        step_dip[:, k] = -0.055 * np.exp(-dt / 0.14) * np.sin(math.pi * np.minimum(dt / 0.22, 1.0)) * (dt < 0.26)

    # Cyclic joyful golden sparkles radiating on every beat!
    rng = np.random.default_rng(1824)
    N_SP = 180
    sp_pos = np.zeros((TOTAL_F, N_SP, 3), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        si = k % N_STEPS
        ht = float(hit_t[si])
        origin = top_pt(si)
        ang = rng.uniform(0, 2 * math.pi)
        spd = rng.uniform(0.25, 0.95)
        vz = rng.uniform(0.40, 1.20)
        life = rng.uniform(0.65, 1.25)
        dt = (t_arr - ht) % DUR
        alive = dt < life
        u = np.clip(dt / life, 0.0, 1.0)
        sp_pos[:, k, 0] = origin[0] + math.cos(ang) * spd * dt
        sp_pos[:, k, 1] = origin[1] + math.sin(ang) * spd * dt
        sp_pos[:, k, 2] = origin[2] + vz * dt - 1.05 * dt * dt
        sp_rad[:, k] = np.where(alive, 0.036 * np.sin(np.pi * u), 0.0)

    seam_err = float(np.linalg.norm(orb[0] - orb[-1]))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        orb=orb,
        step_xy=step_xy,
        step_ang=step_ang,
        step_h=step_h,
        step_glow=step_glow,
        step_dip=step_dip,
        hit_t=hit_t,
        hit_midi=hit_midi,
        hit_bass=hit_bass,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_STEPS} crystal steps (Ode to Joy), seam_err={seam_err:.4f}")


if __name__ == "__main__":
    main()
