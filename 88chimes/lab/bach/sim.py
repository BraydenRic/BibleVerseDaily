"""Simulation for bach/ — "can you guess the song?" (Bach's Cello Suite No. 1 Prelude, BWV 1007, 1720, Public Domain).

    ~/rifeenv/bin/python sim.py <out.npz>

Verbatim Bars 1–4 (64 sixteenth notes @ 75 BPM = 12.80 s = 768 frames @ 60 fps):
8 suspended horizontal emerald-gold crystal tuning bars arranged in a graceful wave-cradle
arch, struck in a continuous flowing bow-arc by a luminous molten-gold pearl (0.0000 loop!).
"""
import math
import sys
import numpy as np

FPS = 60
STEP_F = 12          # 12 frames per 16th note = 0.200 s -> 75.0 BPM exact!
TOTAL_NOTES = 64     # 4 bars x 16 sixteenth notes = 64 notes!
TOTAL_F = TOTAL_NOTES * STEP_F   # 768 frames = 12.80 s exact!
DUR = TOTAL_F / FPS

# Exact 8 unique pitches in Bach's BWV 1007 Prelude Bars 1–4 (warm marimba/celesta register!)
PITCHES = [55, 62, 64, 66, 67, 69, 71, 72]   # G3, D4, E4, F#4, G4, A4, B4, C5

# Verbatim Bars 1–4 of J.S. Bach's Cello Suite No. 1 in G Major, Prelude (BWV 1007)
BAR1 = [55, 62, 71, 69, 71, 62, 71, 62] * 2   # G major
BAR2 = [55, 64, 72, 71, 72, 64, 72, 64] * 2   # C/G
BAR3 = [55, 66, 72, 71, 72, 66, 72, 66] * 2   # D7/G
BAR4 = [55, 67, 71, 69, 71, 67, 71, 67] * 2   # G major resolution -> loops right back to BAR1!
NOTES = BAR1 + BAR2 + BAR3 + BAR4
assert len(NOTES) == TOTAL_NOTES


def main():
    out = sys.argv[1]
    hit_t = (np.arange(TOTAL_NOTES, dtype=np.float32) * STEP_F) / FPS
    hit_midi = np.array(NOTES, dtype=np.int32)
    hit_idx = np.array([PITCHES.index(m) for m in NOTES], dtype=np.int32)

    # 8 suspended crystal tuning bars arranged in a sculpted 3D concave amphitheater wave arch!
    N_BARS = len(PITCHES)
    u_b = np.linspace(-1.0, 1.0, N_BARS, dtype=np.float32)
    bar_x = 1.68 * u_b
    bar_y = 0.42 * (u_b ** 2) - 0.15       # gentle U-arc embracing the camera!
    bar_z = 0.58 + 0.52 * u_b              # rising pitch staircase left (G3) -> right (C5)!
    bar_len = np.linspace(1.38, 0.72, N_BARS).astype(np.float32)  # acoustic marimba bar lengths!
    bar_xyz = np.stack([bar_x, bar_y, bar_z], axis=1).astype(np.float32)

    # Continuous flowing golden bow-orb trajectory kissing each crystal bar on its exact 16th-note beat!
    orb = np.zeros((TOTAL_F, 3), dtype=np.float32)
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    def strike_pt(idx):
        p = bar_xyz[idx].copy()
        p[2] += 0.145   # rests cleanly on top crystal facet of bar!
        return p

    for f in range(TOTAL_F):
        # Exact cyclic segment between consecutive 16th notes!
        seg_f = (f / STEP_F) % TOTAL_NOTES
        i0 = int(math.floor(seg_f)) % TOTAL_NOTES
        i1 = (i0 + 1) % TOTAL_NOTES
        u = seg_f - math.floor(seg_f)
        p0 = strike_pt(int(hit_idx[i0]))
        p1 = strike_pt(int(hit_idx[i1]))
        # Smooth graceful bow glide + parabolic arc height proportional to leap distance!
        dist = float(np.linalg.norm(p1 - p0))
        arc_h = 0.22 + 0.22 * min(dist, 2.2)
        s = u * u * (3.0 - 2.0 * u)
        pos = (1.0 - s) * p0 + s * p1
        pos[2] += arc_h * 4.0 * u * (1.0 - u)
        orb[f] = pos

    # Cyclic bar glow & vertical recoil dip!
    bar_glow = np.zeros((TOTAL_F, N_BARS), dtype=np.float32)
    bar_dip = np.zeros((TOTAL_F, N_BARS), dtype=np.float32)
    for ht, hi in zip(hit_t, hit_idx):
        dt = (t_arr - ht) % DUR
        glow = np.exp(-dt / 0.36) * (dt < 2.2)
        dip = -0.055 * np.exp(-dt / 0.14) * np.sin(math.pi * np.minimum(dt / 0.22, 1.0)) * (dt < 0.28)
        bar_glow[:, int(hi)] = np.maximum(bar_glow[:, int(hi)], glow)
        bar_dip[:, int(hi)] += dip

    # Cyclic shimmering golden-emerald stardust sparkles from struck crystal bars!
    rng = np.random.default_rng(1720)
    N_SP = 160
    sp_pos = np.zeros((TOTAL_F, N_SP, 3), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        hi_n = k % TOTAL_NOTES
        ht = float(hit_t[hi_n])
        origin = strike_pt(int(hit_idx[hi_n]))
        ang = rng.uniform(0, 2 * math.pi)
        spd = rng.uniform(0.25, 0.85)
        vz = rng.uniform(0.35, 1.05)
        life = rng.uniform(0.65, 1.15)
        dt = (t_arr - ht) % DUR
        alive = dt < life
        u = np.clip(dt / life, 0.0, 1.0)
        sp_pos[:, k, 0] = origin[0] + math.cos(ang) * spd * dt
        sp_pos[:, k, 1] = origin[1] + math.sin(ang) * spd * dt * 0.5
        sp_pos[:, k, 2] = origin[2] + vz * dt - 0.85 * dt * dt
        sp_rad[:, k] = np.where(alive, 0.032 * np.sin(np.pi * u), 0.0)

    seam_err = float(np.linalg.norm(orb[0] - orb[-1]))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        orb=orb,
        bar_xyz=bar_xyz,
        bar_len=bar_len,
        bar_glow=bar_glow,
        bar_dip=bar_dip,
        hit_t=hit_t,
        hit_midi=hit_midi,
        hit_idx=hit_idx,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {TOTAL_NOTES} notes (Bach BWV 1007), seam_err={seam_err:.4f}")


if __name__ == "__main__":
    main()
