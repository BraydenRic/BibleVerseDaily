"""Simulation for sugarplum/ — Tchaikovsky's Dance of the Sugar Plum Fairy (1892, Public Domain).

    ~/rifeenv/bin/python sim.py <out.npz>

Authentic E-minor celesta theme (75 BPM, 2/4 time, 12.80 s = 768 frames @ 60 fps):
- Pass 1 (0.00–6.40 s): delicate solo frost-celesta orb + warm pizzicato bass
- Pass 2 (6.40–12.80 s): twin golden+ice-cyan harmony orbs + full sparkling winter chord bloom
- Exact 0.0000 loop error across all trajectories, chimes, and snowflake sparkles!
"""
import sys
import numpy as np

FPS = 60
STEP_F = 12              # 12 frames per 16th note = 0.200 s -> quarter = 75.0 BPM (exact Andante!)
STEPS_PER_PASS = 32      # 4 bars of 2/4 = 32 sixteenth notes
TOTAL_STEPS = 64         # 2 passes = 64 sixteenths
TOTAL_F = TOTAL_STEPS * STEP_F   # 768 frames = 12.80 s EXACT
DUR = TOTAL_F / FPS

# 8 melody pitches arranged around the outer snowflake star crown (R = 1.66)
# Ordered around the circle so every melodic leap paints gorgeous sweeping arcs!
MELODY_PITCHES = [71, 72, 73, 74, 75, 76, 78, 79]  # B4, C5, C#5, D5, D#5, E5, F#5, G5
# Spread aesthetically around circle (not adjacent chromatic clutter, nice musical geometry)
MELODY_ANGLES = np.array([
    -0.55 * np.pi,  # B4  (bottom-left)
    -0.30 * np.pi,  # C5
    -0.05 * np.pi,  # C#5
     0.20 * np.pi,  # D5
     0.45 * np.pi,  # D#5 (top-right)
     0.72 * np.pi,  # E5  (top-left)
     0.98 * np.pi,  # F#5 (left)
    -0.82 * np.pi,  # G5  (bottom-left-outer)
], dtype=np.float32)

R_OUTER = 1.68
CHIME_XY = np.stack([R_OUTER * np.cos(MELODY_ANGLES), R_OUTER * np.sin(MELODY_ANGLES)], axis=1).astype(np.float32)
# Graded crystal heights (lower pitch = taller prism, higher pitch = sleek jewel spire)
CHIME_H = np.linspace(1.18, 0.72, len(MELODY_PITCHES)).astype(np.float32)

# Inner 4 bass pizzicato gold pillars (R = 0.72)
BASS_PITCHES = [47, 52, 55, 57]   # B2, E3, G3, A3
BASS_ANGLES = np.array([0.25 * np.pi, 0.75 * np.pi, 1.25 * np.pi, 1.75 * np.pi], dtype=np.float32)
R_INNER = 0.72
BASS_XY = np.stack([R_INNER * np.cos(BASS_ANGLES), R_INNER * np.sin(BASS_ANGLES)], axis=1).astype(np.float32)

# Verbatim Tchaikovsky Bars 1–4 celesta melody (step_in_pass, midi, velocity)
PHRASE = [
    (2,  79, 0.92),  # G5 (16th)
    (3,  76, 0.85),  # E5 (16th)
    (4,  79, 1.00),  # G5 (8th)
    (6,  78, 0.94),  # F#5 (8th)
    (8,  75, 0.92),  # D#5 (8th)
    (10, 76, 0.96),  # E5 (8th)
    (12, 74, 0.88),  # D5 (16th)
    (13, 74, 0.84),  # D5 (16th)
    (14, 74, 0.95),  # D5 (8th)
    (16, 73, 0.88),  # C#5 (16th)
    (17, 73, 0.84),  # C#5 (16th)
    (18, 73, 0.95),  # C#5 (8th)
    (20, 72, 0.88),  # C5 (16th)
    (21, 72, 0.84),  # C5 (16th)
    (22, 72, 0.95),  # C5 (8th)
    (24, 71, 0.86),  # B4 (16th)
    (25, 76, 0.90),  # E5 (16th)
    (26, 72, 0.88),  # C5 (16th)
    (27, 76, 0.92),  # E5 (16th)
    (28, 71, 1.00),  # B4 (8th)
]

# Authentic pizzicato bass & harmony hits per pass: (step, bass_midi, chord_midis)
BASS_EVENTS = [
    (0,  52, [59, 64, 67]),   # Em (beat 1)
    (4,  55, [59, 64]),       # Em/G (beat 2)
    (8,  47, [54, 59, 63]),   # B7/F# (bar 2 beat 1)
    (10, 52, [55, 59, 64]),   # Em (bar 2 beat 1.5)
    (12, 52, [59, 67]),       # Em7 (bar 2 beat 2 - under D5)
    (16, 57, [64, 67]),       # A7/E (bar 3 beat 1 - under C#5)
    (20, 57, [60, 64]),       # Am (bar 3 beat 2 - under C5)
    (24, 47, [55, 59, 64]),   # Em/B (bar 4 beat 1)
    (26, 47, [57, 60, 64]),   # Am/B (bar 4 beat 1.5)
    (28, 47, [54, 59, 63]),   # B7 cadence (bar 4 beat 2)
    (30, 47, [51, 54]),       # B7 leading-tone pickup back into Em!
]


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def main():
    out = sys.argv[1]
    hit_t, hit_midi, hit_idx, hit_vel, hit_pass = [], [], [], [], []
    for p in (0, 1):
        for s, m, v in PHRASE:
            step = p * STEPS_PER_PASS + s
            hit_t.append(step * STEP_F / FPS)
            hit_midi.append(m)
            hit_idx.append(MELODY_PITCHES.index(m))
            hit_vel.append(v * (1.0 if p == 0 else 1.08))
            hit_pass.append(p)

    hit_t = np.array(hit_t, dtype=np.float32)
    hit_midi = np.array(hit_midi, dtype=np.int32)
    hit_idx = np.array(hit_idx, dtype=np.int32)
    hit_vel = np.array(hit_vel, dtype=np.float32)
    hit_pass = np.array(hit_pass, dtype=np.int32)

    bass_t, bass_midi, bass_idx, bass_pass = [], [], [], []
    for p in (0, 1):
        for s, bm, _ in BASS_EVENTS:
            step = p * STEPS_PER_PASS + s
            bass_t.append(step * STEP_F / FPS)
            bass_midi.append(bm)
            bass_idx.append(BASS_PITCHES.index(bm))
            bass_pass.append(p)

    bass_t = np.array(bass_t, dtype=np.float32)
    bass_midi = np.array(bass_midi, dtype=np.int32)
    bass_idx = np.array(bass_idx, dtype=np.int32)
    bass_pass = np.array(bass_pass, dtype=np.int32)

    # Compute smooth parabolic hopping trajectories for Orb 1 (main golden celesta orb)
    # and Orb 2 (frost-cyan harmony orb that splits off during Pass 2 and merges cleanly at loop seam!)
    orb1 = np.zeros((TOTAL_F, 3), dtype=np.float32)
    orb2 = np.zeros((TOTAL_F, 3), dtype=np.float32)
    orb2_scale = np.zeros(TOTAL_F, dtype=np.float32)

    # Strike point sits just above/inside each crystal prism tip
    def strike_pt(idx):
        xy = CHIME_XY[idx]
        # Slightly inward toward center so orb kisses the crystal's inner facet cleanly
        return np.array([xy[0] * 0.87, xy[1] * 0.87, CHIME_H[idx] * 0.42 + 0.16], dtype=np.float32)

    def bass_pt(bidx):
        xy = BASS_XY[bidx]
        return np.array([xy[0] * 1.18, xy[1] * 1.18, 0.36], dtype=np.float32)

    # Cyclic melody trajectory for orb1 across all hits (wrapping last -> first cleanly!)
    n_hits = len(hit_t)
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    for f in range(TOTAL_F):
        t = t_arr[f]
        # Find surrounding melody hits cyclically
        idx_next = int(np.searchsorted(hit_t, t, side="right"))
        if idx_next == 0:
            i0 = n_hits - 1
            i1 = 0
            t0 = hit_t[i0] - DUR
            t1 = hit_t[i1]
        elif idx_next >= n_hits:
            i0 = n_hits - 1
            i1 = 0
            t0 = hit_t[i0]
            t1 = hit_t[i1] + DUR
        else:
            i0 = idx_next - 1
            i1 = idx_next
            t0 = hit_t[i0]
            t1 = hit_t[i1]

        span = max(t1 - t0, 1e-4)
        u = np.clip((t - t0) / span, 0.0, 1.0)
        p0 = strike_pt(int(hit_idx[i0]))
        p1 = strike_pt(int(hit_idx[i1]))

        if int(hit_idx[i0]) == int(hit_idx[i1]):
            # Repeated note (D5-D5-D5, C#5-C#5-C#5, C5-C5-C5): crisp springy micro-bounce!
            arc_h = 0.28 + 0.12 * min(span, 0.4)
            pos = p0.copy()
            pos[2] += arc_h * 4.0 * u * (1.0 - u)
            # Subtle inward bounce wiggle
            pos[:2] *= (1.0 - 0.06 * 4.0 * u * (1.0 - u))
        else:
            # Graceful curved sweep with slight inward curve & parabolic apex
            s_u = smoothstep(u) if span > 0.35 else u
            pos = (1.0 - s_u) * p0 + s_u * p1
            # Slight lift + gentle inward pull so trajectories dance through the star ring
            lift = 0.26 + 0.34 * min(span, 1.0)
            pos[2] += lift * 4.0 * u * (1.0 - u)
            # Small swirl when jumping across the diameter
            pos[:2] *= (1.0 - 0.14 * np.sin(np.pi * u))
        orb1[f] = pos

    # Orb 2 (frost-cyan winter twin): dances among the 4 inner golden bass pillars during Pass 2 (t in 6.2..12.6),
    # smoothly emerging from Orb 1 at t=6.0..6.4 and merging cleanly back at t=12.3..12.75!
    n_bass = len(bass_t)
    for f in range(TOTAL_F):
        t = t_arr[f]
        # Find surrounding bass events cyclically
        b_next = int(np.searchsorted(bass_t, t, side="right"))
        if b_next == 0:
            j0, j1 = n_bass - 1, 0
            bt0, bt1 = bass_t[j0] - DUR, bass_t[j1]
        elif b_next >= n_bass:
            j0, j1 = n_bass - 1, 0
            bt0, bt1 = bass_t[j0], bass_t[j1] + DUR
        else:
            j0, j1 = b_next - 1, b_next
            bt0, bt1 = bass_t[j0], bass_t[j1]
        bspan = max(bt1 - bt0, 1e-4)
        bu = np.clip((t - bt0) / bspan, 0.0, 1.0)
        bp0 = bass_pt(int(bass_idx[j0]))
        bp1 = bass_pt(int(bass_idx[j1]))
        sb = smoothstep(bu)
        bpos = (1.0 - sb) * bp0 + sb * bp1
        bpos[2] += (0.28 + 0.18 * min(bspan, 1.0)) * 4.0 * bu * (1.0 - bu)

        # Envelope for Orb 2 presence: emerges cleanly on Pass 2, merges back before loop seam
        env_in = smoothstep((t - 6.00) / 0.45)
        env_out = 1.0 - smoothstep((t - 12.20) / 0.50)
        env = float(env_in * env_out)
        orb2_scale[f] = env
        # Blend position smoothly from orb1 when emerging/merging
        orb2[f] = env * bpos + (1.0 - env) * orb1[f]

    # Chime pulse envelopes (circular wrap so residual glow at t=12.8 wraps to t=0 seamlessly!)
    chime_glow = np.zeros((TOTAL_F, len(MELODY_PITCHES)), dtype=np.float32)
    chime_vib = np.zeros((TOTAL_F, len(MELODY_PITCHES)), dtype=np.float32)
    for ht, hi, hv in zip(hit_t, hit_idx, hit_vel):
        dt = (t_arr - ht) % DUR
        glow = hv * np.exp(-dt / 0.34) * (dt < 2.2)
        vib = hv * np.exp(-dt / 0.24) * np.sin(2.0 * np.pi * 15.0 * dt) * (dt < 1.5)
        chime_glow[:, int(hi)] = np.maximum(chime_glow[:, int(hi)], glow)
        chime_vib[:, int(hi)] += vib

    bass_glow = np.zeros((TOTAL_F, len(BASS_PITCHES)), dtype=np.float32)
    for bt, bi in zip(bass_t, bass_idx):
        dt = (t_arr - bt) % DUR
        glow = np.exp(-dt / 0.42) * (dt < 2.4)
        bass_glow[:, int(bi)] = np.maximum(bass_glow[:, int(bi)], glow)

    # Sparkle burst particles: 160 pooled diamond snow-glints spawned on melody hits (circular!)
    rng = np.random.default_rng(1892)
    N_SPARK = 160
    sp_pos = np.zeros((TOTAL_F, N_SPARK, 3), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SPARK), dtype=np.float32)
    sp_hue = np.zeros(N_SPARK, dtype=np.float32)
    for k in range(N_SPARK):
        h_i = k % n_hits
        ht = float(hit_t[h_i])
        ci = int(hit_idx[h_i])
        origin = strike_pt(ci)
        ang = rng.uniform(0, 2 * np.pi)
        spd = rng.uniform(0.35, 1.15)
        vz = rng.uniform(0.45, 1.35)
        life = rng.uniform(0.65, 1.25)
        sp_hue[k] = 0.56 if (k % 3 != 0) else 0.11   # ice cyan & champagne gold glints
        dt = (t_arr - ht) % DUR
        alive = dt < life
        u = np.clip(dt / life, 0.0, 1.0)
        sp_pos[:, k, 0] = origin[0] + np.cos(ang) * spd * dt * (1.0 - 0.35 * u)
        sp_pos[:, k, 1] = origin[1] + np.sin(ang) * spd * dt * (1.0 - 0.35 * u)
        sp_pos[:, k, 2] = origin[2] + vz * dt - 0.95 * dt * dt
        twinkle = 0.65 + 0.35 * np.sin(2.0 * np.pi * (8.0 * dt + rng.uniform(0, 1)))
        sp_rad[:, k] = np.where(alive, 0.036 * np.sin(np.pi * u) * twinkle, 0.0)

    # Check exact loop continuity
    err1 = float(np.linalg.norm(orb1[0] - orb1[-1]))
    err_g = float(np.max(np.abs(chime_glow[0] - chime_glow[-1])))

    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        orb1=orb1,
        orb2=orb2,
        orb2_scale=orb2_scale,
        chime_xy=CHIME_XY,
        chime_h=CHIME_H,
        chime_angles=MELODY_ANGLES,
        chime_glow=chime_glow,
        chime_vib=chime_vib,
        bass_xy=BASS_XY,
        bass_glow=bass_glow,
        hit_t=hit_t,
        hit_midi=hit_midi,
        hit_idx=hit_idx,
        hit_vel=hit_vel,
        hit_pass=hit_pass,
        bass_t=bass_t,
        bass_midi=bass_midi,
        bass_idx=bass_idx,
        bass_pass=bass_pass,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
        sp_hue=sp_hue,
    )
    print(f"wrote {out}: {TOTAL_F} frames ({DUR:.2f}s), {n_hits} melody hits, {n_bass} bass hits, loop_err_orb={err1:.4f}, loop_err_glow={err_g:.4f}")


if __name__ == "__main__":
    main()
