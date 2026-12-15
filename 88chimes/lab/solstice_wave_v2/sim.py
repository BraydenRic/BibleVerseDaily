"""Physics, 3-Act Harmonic Wave Choreography & D-Major9 Score for `solstice_wave_v2`
("Solstice Harmonic Wave Sanctuary" — 32.00s Seamless Multi-Act Loop @ 60fps = 1,920 frames).

    ~/rifeenv/bin/python sim.py <out.npz>

Architecture & Psychological Escalation (10 Bars @ 75 BPM = 32.000s exact loop!):
  - 9x9 (81) sculpted cylindrical Celadon Jade & Carved Alabaster chimes in machined
    Satin Bronze collars on a 2-tier stepped Roman travertine plinth; center (4,4) is
    the elevated Alabaster Crown Pillar encircled by a 24-segment Diegetic Bronze Halo Ring.
  - A heavy mirror-satin brushed-bronze architectural sphere (r = 0.115 m) physically
    surfs the rising wave crests with zero interpenetration, depressing & illuminating
    each struck pillar in frame-exact sync with the D-major9 marimba/harp/celesta score.

3-Act Arc + Climax:
  - Act I   (0.00–9.60s, Bars 1–3):  Awakening Planar Ripple — serene diagonal ocean swell;
                                     bronze orb glides along crests tapping meditative Dmaj9 chimes.
  - Act II  (9.60–19.20s, Bars 4–6): Interfering Dual Standing Waves — perpendicular wave enters,
                                     sculpting diamond checkerboard lattices; orb sweeps a graceful
                                     Figure-8 resonance path while harp arpeggios & marimba octaves bloom.
  - Act III (19.20–28.80s, Bars 7–9): Spiral Vortex Convergence & Diegetic Crown Build — all 81
                                     pillars lock into a double-arm inward golden spiral funneling
                                     the orb across 3 tightening revolutions into (0, 0) as the
                                     24-segment Bronze Halo Ring fills 0 -> 360 deg!
  - Climax & Seamless Loop (28.80–32.00s, Bar 10): At t=28.80s, orb lands dead-center on the
                                     Crown Pillar apex, physically depressing it into a radiant
                                     full-chord Dmaj9 radial shockwave sweeping symmetrically across
                                     all 81 pillars before gliding seamlessly into Frame 0!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

OUT_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/solstice_wave_v2/sim.npz")

# ---------------------------------------------------------------------------
# 1. Global Constants & 9x9 Architectural Grid Geometry
# ---------------------------------------------------------------------------
FPS = 60
BPM = 75.0
BEAT_S = 60.0 / BPM             # 0.800000 s per beat
BAR_S = 4.0 * BEAT_S            # 3.200000 s per bar
N_BARS = 10
DUR = N_BARS * BAR_S            # 32.000000 s exact seamless loop!
N_FRAMES = int(round(DUR * FPS))  # 1,920 frames @ 60 fps

GRID = 9
N_PIL = GRID * GRID             # 81 pillars
CENTER_IDX = 4 * GRID + 4       # 40 -> central Crown Pillar (4, 4)
PITCH = 0.245                   # 9x9 span = 1.96 m (-0.98..+0.98 m)
DECK_Z = 0.240                  # Stepped plinth upper deck height
COLLAR_TOP_Z = DECK_Z + 0.022   # Base height where pillar shaft emerges from collar
R_ORB = 0.115                   # Mirror-satin brushed-bronze architectural sphere radius
R_PIL = 0.062                   # Standard jade/alabaster cylinder radius
R_CROWN = 0.068                 # Slightly grander central Alabaster Crown Pillar radius

# Exact act & story-beat timestamps
T_ACT2 = 3.0 * BAR_S            # 9.60s  (Bar 4 Beat 1: Dual Standing Waves + Figure-8)
T_ACT3 = 6.0 * BAR_S            # 19.20s (Bar 7 Beat 1: Inward Spiral Vortex Convergence)
T_CLIMAX = 9.0 * BAR_S          # 28.80s (Bar 10 Beat 1: Crown Apex Press & Radial Shockwave!)

# Build 9x9 grid coordinates
coords = np.linspace(-4.0 * PITCH, 4.0 * PITCH, GRID, dtype=np.float64)
gx, gy = np.meshgrid(coords, coords, indexing="ij")
px = gx.ravel()
py = gy.ravel()
ix_arr = np.repeat(np.arange(GRID, dtype=np.int32), GRID)
iy_arr = np.tile(np.arange(GRID, dtype=np.int32), GRID)

# Orthonormal camera-screen basis (camera sits in +X, -Y looking toward -X, +Y):
#   u_sc = (x + y) / sqrt(2)   -> screen Left-to-Right horizontal axis!
#   v_sc = (-x + y) / sqrt(2)  -> screen Front-to-Back depth axis!
INV_SQRT2 = 1.0 / math.sqrt(2.0)
u_sc_pil = (px + py) * INV_SQRT2
v_sc_pil = (-px + py) * INV_SQRT2
rr_pil = np.hypot(px, py)
th_pil = np.arctan2(py, px)

# Material assignment: Carved Alabaster forms the regal central sightline spine (ix + iy == 8)
# and flanking parallel architectural diagonals ((ix + iy - 8) % 3 == 0 -> 27 Alabaster, 54 Celadon Jade!)
is_alabaster = (((ix_arr + iy_arr - 8) % 3) == 0).astype(np.int32)
is_crown = (np.arange(N_PIL) == CENTER_IDX).astype(np.int32)
pil_radii = np.where(is_crown == 1, R_CROWN, R_PIL).astype(np.float64)


# ---------------------------------------------------------------------------
# 2. Smooth Periodic Envelope Helpers (C2 Quintic Smoothstep)
# ---------------------------------------------------------------------------
def s5(x: float | np.ndarray) -> float | np.ndarray:
    u = np.clip(x, 0.0, 1.0)
    return u * u * u * (10.0 - 15.0 * u + 6.0 * u * u)


def band_env(t: np.ndarray, t_in0: float, t_in1: float, t_out0: float, t_out1: float) -> np.ndarray:
    rise = s5((t - t_in0) / max(1e-6, t_in1 - t_in0))
    fall = 1.0 - s5((t - t_out0) / max(1e-6, t_out1 - t_out0))
    return rise * fall


# ---------------------------------------------------------------------------
# 3. 3-Act Surfing Bronze Sphere Trajectory (sx, sy) — 100% Periodic & C2 Smooth
# ---------------------------------------------------------------------------
t_frames = np.arange(N_FRAMES, dtype=np.float64) / FPS


def _screen_to_world(u: float, v: float) -> tuple[float, float]:
    return (u - v) * INV_SQRT2, (u + v) * INV_SQRT2


def _eval_act1_uv(t: float) -> tuple[float, float]:
    """Calm diagonal wave-surfing S-sweep across the sanctuary (Act I: 0..9.6s)."""
    # Smooth figure-S sweeping gracefully left -> right -> upper-left along rising planar swells
    ph = (t / T_ACT2) * math.pi * 2.0
    u = -0.68 * math.cos(0.75 * ph) + 0.12 * math.sin(1.5 * ph)
    v = -0.22 * math.cos(0.5 * ph) + 0.24 * math.sin(ph)
    return u, v


def _eval_act2_uv(t: float) -> tuple[float, float]:
    """Sweeping Lissajous Figure-8 resonance path across interfering standing waves (Act II: 9.6..19.2s)."""
    p = (t - T_ACT2) / (T_ACT3 - T_ACT2)  # 0..1 across Act II
    # 1.25 lush figure-8 cycles, entering cleanly from left-mid and exiting onto outer spiral rim!
    ang = -0.35 * math.pi + p * (2.50 * math.pi)
    u = 0.80 * math.sin(ang)
    v = 0.56 * math.sin(2.0 * ang)
    return u, v


def _eval_act3_uv(t: float) -> tuple[float, float]:
    """3-revolution accelerating inward golden spiral pulling dead-center into (0, 0) at t=28.80s."""
    p = max(0.0, min(1.0, (t - T_ACT3) / (T_CLIMAX - T_ACT3)))
    # Keep wide dramatic sweeping spiral right through 28.3s, then crisp inward plunge during apex hop!
    r = 0.86 * ((1.0 - p) ** 0.78)
    if p > 0.94:
        q = (p - 0.94) / 0.06
        r *= (1.0 - s5(q))
    # Accelerating angular speed (conservation of angular momentum as vortex tightens!)
    u_exit, v_exit = _eval_act2_uv(T_ACT3)
    th0 = math.atan2(v_exit, u_exit)
    # 3.0 full revolutions clockwise
    dth = -2.0 * math.pi * (2.05 * p + 0.95 * (p ** 1.75))
    th = th0 + dth
    return r * math.cos(th), r * math.sin(th)


# Compute exact Frame-0 position & tangent velocity for exact C1 seamless return spline!
_dt_eps = 1e-4
_u0, _v0 = _eval_act1_uv(0.0)
_u0_p, _v0_p = _eval_act1_uv(_dt_eps)
_du0 = (_u0_p - _u0) / _dt_eps
_dv0 = (_v0_p - _v0) / _dt_eps

T_HOLD_END = T_CLIMAX + 0.65  # 29.45s: sphere holds dead-center pressing Crown Pillar during shockwave birth!

u_orb = np.zeros(N_FRAMES, dtype=np.float64)
v_orb = np.zeros(N_FRAMES, dtype=np.float64)

for fr, t in enumerate(t_frames):
    if t < T_ACT2 - 0.85:
        u_o, v_o = _eval_act1_uv(t)
    elif t < T_ACT2 + 0.85:
        w = float(s5((t - (T_ACT2 - 0.85)) / 1.70))
        u1, v1 = _eval_act1_uv(t)
        u2, v2 = _eval_act2_uv(t)
        u_o = u1 * (1.0 - w) + u2 * w
        v_o = v1 * (1.0 - w) + v2 * w
    elif t < T_ACT3 - 0.85:
        u_o, v_o = _eval_act2_uv(t)
    elif t < T_ACT3 + 0.85:
        w = float(s5((t - (T_ACT3 - 0.85)) / 1.70))
        u2, v2 = _eval_act2_uv(t)
        u3, v3 = _eval_act3_uv(t)
        u_o = u2 * (1.0 - w) + u3 * w
        v_o = v2 * (1.0 - w) + v3 * w
    elif t < T_CLIMAX:
        u_o, v_o = _eval_act3_uv(t)
    elif t < T_HOLD_END:
        # Locked dead-center on depressed Crown Pillar!
        u_o, v_o = 0.0, 0.0
    else:
        # Cubic Hermite seamless glide-out from (0, 0) with vel (0, 0) to (_u0, _v0) with exact vel (_du0, _dv0)!
        span = DUR - T_HOLD_END
        s = (t - T_HOLD_END) / span
        h00 = 2.0 * s**3 - 3.0 * s**2 + 1.0
        h10 = s**3 - 2.0 * s**2 + s
        h01 = -2.0 * s**3 + 3.0 * s**2
        h11 = s**3 - s**2
        u_o = h01 * _u0 + h11 * (_du0 * span)
        v_o = h01 * _v0 + h11 * (_dv0 * span)
    u_orb[fr] = u_o
    v_orb[fr] = v_o

# Periodic gentle Gaussian polish (sigma = 2.2 frames = 36ms) for silky C2 motion everywhere,
# while preserving exact dead-center (0, 0) lock during Climax crown press [28.78..29.38s]!
u_smooth = gaussian_filter1d(u_orb, sigma=2.2, mode="wrap")
v_smooth = gaussian_filter1d(v_orb, sigma=2.2, mode="wrap")
lock_mask = band_env(t_frames, T_CLIMAX - 0.08, T_CLIMAX + 0.02, T_HOLD_END - 0.14, T_HOLD_END + 0.08)
u_orb = u_smooth * (1.0 - lock_mask)
v_orb = v_smooth * (1.0 - lock_mask)

orb_x = (u_orb - v_orb) * INV_SQRT2
orb_y = (u_orb + v_orb) * INV_SQRT2

# Compute orb speed (periodic central difference) for rolling-marble ASMR foley & rolling rotation!
vx_orb = (np.roll(orb_x, -1) - np.roll(orb_x, 1)) * (0.5 * FPS)
vy_orb = (np.roll(orb_y, -1) - np.roll(orb_y, 1)) * (0.5 * FPS)
orb_speed = np.hypot(vx_orb, vy_orb).astype(np.float32)

# ---------------------------------------------------------------------------
# 4. 10-Bar D-Major9 Architectural Sanctuary Score (75 BPM = 32.000s Exact!)
# ---------------------------------------------------------------------------
# Each melodic strike event: (beat_f, midi_note, vel, voice_role)
#   voice_role: 0 = Act I meditative marimba+soft harp,
#               1 = Act II dual-wave marimba+harp+octave shimmer,
#               2 = Act III spiral vortex escalating weave,
#               3 = Climax Crown Impact & Radial Shockwave rings,
#               4 = Gentle loop-reset exhale
MELODY_SCORE: list[tuple[float, int, float, int]] = [
    # --- ACT I: Awakening Planar Ripple (Bars 1–3, 0.00–9.60s) ---
    # Bar 1: Dmaj9 — serene sunlit opening motif
    ( 0.00, 62, 0.66, 0),  # D4
    ( 1.00, 69, 0.60, 0),  # A4
    ( 2.00, 78, 0.72, 0),  # F#5
    ( 2.50, 76, 0.62, 0),  # E5
    ( 3.00, 69, 0.58, 0),  # A4
    # Bar 2: Bm11 — tender warm shade
    ( 4.00, 59, 0.64, 0),  # B3
    ( 5.00, 66, 0.58, 0),  # F#4
    ( 6.00, 74, 0.70, 0),  # D5
    ( 6.50, 76, 0.64, 0),  # E5
    ( 7.00, 78, 0.72, 0),  # F#5
    # Bar 3: Gmaj9 -> A6/9 — sunlit lift toward Act II
    ( 8.00, 67, 0.68, 0),  # G4
    ( 9.00, 71, 0.64, 0),  # B4
    ( 9.50, 74, 0.68, 0),  # D5
    (10.00, 69, 0.70, 0),  # A4
    (11.00, 76, 0.74, 0),  # E5
    (11.50, 78, 0.76, 0),  # F#5

    # --- ACT II: Interfering Dual Standing Waves (Bars 4–6, 9.60–19.20s) ---
    # Bar 4: Dmaj9 — flowing 8th-note diamond lattice resonance!
    (12.00, 62, 0.78, 1),  # D4
    (12.50, 69, 0.68, 1),  # A4
    (13.00, 76, 0.76, 1),  # E5
    (13.50, 78, 0.80, 1),  # F#5
    (14.00, 81, 0.84, 1),  # A5 (luminous peak!)
    (14.50, 78, 0.72, 1),  # F#5
    (15.00, 76, 0.74, 1),  # E5
    (15.50, 69, 0.66, 1),  # A4
    # Bar 5: F#m11 -> Bm9 — lush harmonic shimmer
    (16.00, 66, 0.76, 1),  # F#4
    (16.50, 73, 0.70, 1),  # C#5
    (17.00, 76, 0.78, 1),  # E5
    (17.50, 81, 0.82, 1),  # A5
    (18.00, 71, 0.78, 1),  # B4
    (18.50, 78, 0.74, 1),  # F#5
    (19.00, 74, 0.76, 1),  # D5
    (19.50, 69, 0.68, 1),  # A4
    # Bar 6: Gmaj9 -> A9sus4 — radiant summit before vortex
    (20.00, 67, 0.80, 1),  # G4
    (20.50, 74, 0.72, 1),  # D5
    (21.00, 78, 0.82, 1),  # F#5
    (21.50, 83, 0.86, 1),  # B5
    (22.00, 69, 0.78, 1),  # A4
    (22.50, 76, 0.74, 1),  # E5
    (23.00, 79, 0.80, 1),  # G5
    (23.50, 81, 0.84, 1),  # A5

    # --- ACT III: Spiral Vortex Convergence & Diegetic Crown Build (Bars 7–9, 19.20–28.80s) ---
    # Bar 7: Gmaj9/D -> A6/D — Spiral Revolution 1 (driving 8ths + pickup 16ths)
    (24.00, 62, 0.82, 2),  # D4
    (24.50, 67, 0.74, 2),  # G4
    (25.00, 71, 0.80, 2),  # B4
    (25.50, 74, 0.76, 2),  # D5
    (26.00, 78, 0.84, 2),  # F#5
    (26.50, 79, 0.78, 2),  # G5
    (27.00, 81, 0.86, 2),  # A5
    (27.50, 78, 0.80, 2),  # F#5
    (27.75, 76, 0.74, 2),  # E5 (pickup!)
    # Bar 8: Bm9 -> Gmaj9 — Spiral Revolution 2 (silky accelerating triplets!)
    (28.00, 59, 0.84, 2),          # B3
    (28.00 + 1/3, 66, 0.74, 2),    # F#4
    (28.00 + 2/3, 69, 0.76, 2),    # A4
    (29.00, 74, 0.84, 2),          # D5
    (29.00 + 1/3, 78, 0.78, 2),    # F#5
    (29.00 + 2/3, 81, 0.82, 2),    # A5
    (30.00, 67, 0.86, 2),          # G4
    (30.00 + 1/3, 74, 0.78, 2),    # D5
    (30.00 + 2/3, 78, 0.82, 2),    # F#5
    (31.00, 83, 0.88, 2),          # B5
    (31.00 + 1/3, 81, 0.82, 2),    # A5
    (31.00 + 2/3, 78, 0.80, 2),    # F#5
    # Bar 9: Em11 -> A13sus4 -> A9 — Spiral Revolution 3 (glistening 16th vortex ascent!)
    (32.00, 64, 0.84, 2),  # E4
    (32.25, 67, 0.76, 2),  # G4
    (32.50, 71, 0.80, 2),  # B4
    (32.75, 74, 0.80, 2),  # D5
    (33.00, 76, 0.86, 2),  # E5
    (33.25, 79, 0.80, 2),  # G5
    (33.50, 81, 0.84, 2),  # A5
    (33.75, 78, 0.80, 2),  # F#5
    (34.00, 69, 0.88, 2),  # A4
    (34.25, 73, 0.82, 2),  # C#5
    (34.50, 76, 0.86, 2),  # E5
    (34.75, 79, 0.86, 2),  # G5
    (35.00, 81, 0.90, 2),  # A5
    (35.25, 83, 0.92, 2),  # B5
    (35.50, 85, 0.95, 2),  # C#6 (radiant leading-tone apex!)
    (35.75, 81, 0.88, 2),  # A5 (0.20s hover breath into Crown Impact!)

    # --- CLIMAX & SEAMLESS LOOP RESOLUTION (Bar 10, 28.80–32.00s) ---
    (36.00, 74, 1.00, 3),  # 28.80s: CROWN IMPACT! Center D5 (full Dmaj9 chord triggers here!)
    # Radial shockwave ring echoes as the golden ripple crosses rings 1..4
    (36.22, 78, 0.84, 3),  # 28.98s: Ring 1 F#5
    (36.52, 81, 0.78, 3),  # 29.22s: Ring 2 A5
    (36.88, 86, 0.74, 3),  # 29.50s: Ring 3 D6
    (37.28, 85, 0.66, 3),  # 29.82s: Ring 4 C#6
    # Serene sunlit exhale gliding back into Frame 0 (Beat 0 = D4!)
    (38.00, 76, 0.64, 4),  # 30.40s: E5
    (38.50, 78, 0.60, 4),  # 30.80s: F#5
    (39.00, 69, 0.58, 4),  # 31.20s: A4 (dominant breath straight back to Beat 0 D4!)
]

# Warm resonant bass foundation chords: (beat_f, dur_beats, [midi_notes], vel)
BASS_CHORDS: list[tuple[float, float, list[int], float]] = [
    ( 0.0, 4.0, [50, 57], 0.68),        # Bar 1: D3 + A3
    ( 4.0, 4.0, [47, 54], 0.64),        # Bar 2: B2 + F#3
    ( 8.0, 2.0, [43, 50], 0.68),        # Bar 3a: G2 + D3
    (10.0, 2.0, [45, 52], 0.72),        # Bar 3b: A2 + E3
    (12.0, 4.0, [50, 57, 64], 0.78),    # Bar 4: D3 + A3 + E4 (Act II bloom!)
    (16.0, 2.0, [42, 49, 57], 0.74),    # Bar 5a: F#2 + C#3 + A3
    (18.0, 2.0, [47, 54, 61], 0.76),    # Bar 5b: B2 + F#3 + C#4
    (20.0, 2.0, [43, 50, 59], 0.80),    # Bar 6a: G2 + D3 + B3
    (22.0, 2.0, [45, 52, 62], 0.82),    # Bar 6b: A2 + E3 + D4
    (24.0, 4.0, [38, 50, 57], 0.84),    # Bar 7: D2 + D3 + A3 (Act III pedal vortex!)
    (28.0, 2.0, [47, 54, 62], 0.84),    # Bar 8a: B2 + F#3 + D4
    (30.0, 2.0, [43, 50, 59], 0.86),    # Bar 8b: G2 + D3 + B3
    (32.0, 2.0, [40, 47, 55], 0.86),    # Bar 9a: E2 + B2 + G3
    (34.0, 2.0, [45, 52, 57], 0.92),    # Bar 9b: A2 + E3 + A3 (dominant crest!)
    (36.0, 4.0, [38, 50, 57], 0.96),    # Bar 10: D2 + D3 + A3 (CLIMAX Dmaj9!)
]

# Map each melodic strike event to the exact pillar physically beneath the surfing bronze sphere!
hit_t_list: list[float] = []
hit_midi_list: list[int] = []
hit_vel_list: list[float] = []
hit_role_list: list[int] = []
hit_pil_list: list[int] = []
hit_pan_list: list[float] = []

last_pil_hit_t = np.full(N_PIL, -99.0, dtype=np.float64)

for beat_f, midi, vel, role in MELODY_SCORE:
    t0 = beat_f * BEAT_S
    fr0 = int(round(t0 * FPS)) % N_FRAMES
    sx, sy = orb_x[fr0], orb_y[fr0]
    vx, vy = vx_orb[fr0], vy_orb[fr0]

    if role == 3 and abs(t0 - T_CLIMAX) < 0.05:
        p_idx = CENTER_IDX
    elif role == 3:
        # Radial shockwave echoes: pick representative pillars expanding outward from center
        ring_target = {36.22: 0.30, 36.52: 0.62, 36.88: 0.92, 37.28: 1.24}.get(round(beat_f, 2), 0.70)
        p_idx = int(np.argmin(np.abs(rr_pil - ring_target)))
    else:
        dists = np.hypot(px - sx, py - sy)
        # Prefer nearest pillar beneath the sphere; if struck <0.16s ago, favor pillar slightly ahead along velocity!
        order = np.argsort(dists)
        p_idx = int(order[0])
        if (t0 - last_pil_hit_t[p_idx]) < 0.16:
            # Look slightly forward along travel direction for crisp visual progression
            spd = max(1e-4, math.hypot(vx, vy))
            ahead_x = sx + (vx / spd) * 0.12
            ahead_y = sy + (vy / spd) * 0.12
            d_ahead = np.hypot(px - ahead_x, py - ahead_y)
            for cand in np.argsort(d_ahead)[:4]:
                if (t0 - last_pil_hit_t[int(cand)]) >= 0.14:
                    p_idx = int(cand)
                    break

    last_pil_hit_t[p_idx] = t0
    pan = float(np.clip(u_sc_pil[p_idx] * 0.56, -0.76, 0.76))
    if role == 3 and p_idx == CENTER_IDX:
        pan = 0.0

    hit_t_list.append(t0)
    hit_midi_list.append(midi)
    hit_vel_list.append(vel)
    hit_role_list.append(role)
    hit_pil_list.append(p_idx)
    hit_pan_list.append(pan)

hit_t = np.array(hit_t_list, dtype=np.float64)
hit_midi = np.array(hit_midi_list, dtype=np.int32)
hit_vel = np.array(hit_vel_list, dtype=np.float32)
hit_role = np.array(hit_role_list, dtype=np.int32)
hit_pil = np.array(hit_pil_list, dtype=np.int32)
hit_pan = np.array(hit_pan_list, dtype=np.float32)

bass_t = np.array([b[0] * BEAT_S for b in BASS_CHORDS], dtype=np.float64)
bass_dur = np.array([b[1] * BEAT_S for b in BASS_CHORDS], dtype=np.float64)
bass_notes = np.array([b[2] + [-1] * (3 - len(b[2])) for b in BASS_CHORDS], dtype=np.int32)
bass_vel = np.array([b[3] for b in BASS_CHORDS], dtype=np.float32)

# Pre-index hit timestamps per pillar (with wrapped periodic copies at t - DUR so t=0 has exact seamless decay!)
pil_hit_times: list[np.ndarray] = []
pil_hit_vels: list[np.ndarray] = []
for p in range(N_PIL):
    mask = hit_pil == p
    ts = hit_t[mask]
    vs = hit_vel[mask]
    # Add wrapped events from previous cycle (t - DUR) for 100% seamless loop decay across Frame 0!
    if len(ts):
        ts_wrap = np.concatenate([ts - DUR, ts])
        vs_wrap = np.concatenate([vs, vs])
    else:
        ts_wrap = np.empty(0, dtype=np.float64)
        vs_wrap = np.empty(0, dtype=np.float32)
    pil_hit_times.append(ts_wrap)
    pil_hit_vels.append(vs_wrap)

# ---------------------------------------------------------------------------
# 5. Compute 3-Act Wave Heights, Damped Pillar Recoil, Glow & Non-Interpenetrating Orb Z
# ---------------------------------------------------------------------------
heights = np.zeros((N_FRAMES, N_PIL), dtype=np.float32)       # exposed height above COLLAR_TOP_Z
glows = np.zeros((N_FRAMES, N_PIL), dtype=np.float32)         # 0..1 internal honey-gold SSS glow
halo_fill = np.zeros(N_FRAMES, dtype=np.float32)              # 0..1 diegetic 24-segment ring fill
halo_pulse = np.zeros(N_FRAMES, dtype=np.float32)             # 0..1 climax golden flare
shock_ring_r = np.zeros(N_FRAMES, dtype=np.float32)           # expanding radial shockwave radius
orb_z = np.zeros(N_FRAMES, dtype=np.float64)
act_id = np.zeros(N_FRAMES, dtype=np.int32)

# Precompute periodic smooth Act blend weights
w_act2_arr = band_env(t_frames, T_ACT2 - 1.10, T_ACT2 + 0.90, T_ACT3 - 1.10, T_ACT3 + 0.90)
w_act3_arr = band_env(t_frames, T_ACT3 - 1.10, T_ACT3 + 0.90, T_CLIMAX + 0.06, T_CLIMAX + 1.25)
w_act1_arr = np.clip(1.0 - w_act2_arr - w_act3_arr, 0.0, 1.0)
# Normalize sum to 1.0 cleanly
w_sum = w_act1_arr + w_act2_arr + w_act3_arr + 1e-12
w_act1_arr /= w_sum
w_act2_arr /= w_sum
w_act3_arr /= w_sum

for fr, t in enumerate(t_frames):
    u_cyc = t / DUR
    w1 = float(w_act1_arr[fr])
    w2 = float(w_act2_arr[fr])
    w3 = float(w_act3_arr[fr])

    if t < T_ACT2:
        act_id[fr] = 1
    elif t < T_ACT3:
        act_id[fr] = 2
    elif t < T_CLIMAX:
        act_id[fr] = 3
    else:
        act_id[fr] = 4

    # --- Base Wave Field (ALL exact integer cycles over DUR -> exact loop!) ---
    # Act I: Serene diagonal ocean swell traveling left-to-right across the sunlit courtyard
    wave1 = 0.50 + 0.50 * np.cos(2.60 * u_sc_pil - 2.0 * math.pi * 8.0 * u_cyc + 0.42 * v_sc_pil)
    h1 = 0.23 + 0.33 * wave1

    # Act II: Interfering perpendicular dual standing waves -> diamond checkerboard lattices!
    wa = np.cos(3.35 * u_sc_pil - 2.0 * math.pi * 10.0 * u_cyc)
    wb = np.cos(3.35 * v_sc_pil + 2.0 * math.pi * 10.0 * u_cyc)
    wc = np.cos(3.35 * u_sc_pil) * np.cos(3.35 * v_sc_pil) * np.cos(2.0 * math.pi * 12.0 * u_cyc)
    wave2 = np.clip(0.50 + 0.16 * (wa + wb) + 0.36 * wc, 0.0, 1.0)
    h2 = 0.19 + 0.48 * wave2

    # Act III: Double-arm inward-spiraling golden vortex funneling energy into (0, 0)!
    # Phase (+4.35*rr + 2*pi*16*u) moves crests INWARD toward rr=0 as time advances!
    wave3 = 0.50 + 0.50 * np.cos(2.0 * th_pil + 4.35 * rr_pil + 2.0 * math.pi * 16.0 * u_cyc)
    tight = float(np.clip((t - T_ACT3) / (T_CLIMAX - T_ACT3), 0.0, 1.0)) if t >= T_ACT3 else 0.0
    if t >= T_CLIMAX:
        tight = float(max(0.0, 1.0 - (t - T_CLIMAX) / 1.10))
    dome = (0.14 + 0.22 * s5(tight)) * np.exp(-((rr_pil / 0.58) ** 2))
    h3 = 0.18 + 0.44 * wave3 + dome

    h_field = w1 * h1 + w2 * h2 + w3 * h3

    # Subtle architectural elevation pride for the central Carved Alabaster Crown Pillar (4,4)
    # Rises prominently as Act III tightens to await the bronze sphere!
    crown_rise = 0.09 + 0.17 * s5(tight)
    h_field[CENTER_IDX] += crown_rise

    # --- Climax Crown Depression & Symmetric Outward Radial Shockwave (t = 28.80..31.85s) ---
    shock_glow = np.zeros(N_PIL, dtype=np.float64)
    if t >= T_CLIMAX - 0.01:
        dt = max(0.0, t - T_CLIMAX)
        # Smooth window vanishing cleanly to 0.0 before t = 31.85s (zero loop seam!)
        win = float(1.0 - s5((dt - 2.10) / 0.90))
        if win > 0.0:
            # 1) Deep hydraulic piston press on the central Crown Pillar under the orb's weight!
            press_in = float(s5(dt / 0.11))
            press_rebound = math.exp(-max(0.0, dt - 0.16) / 0.58)
            h_field[CENTER_IDX] -= 0.34 * press_in * press_rebound * win

            # 2) Primary symmetric radial shockwave crest sweeping outward across all 81 pillars!
            r_front = 1.28 * dt
            shock_ring_r[fr] = float(r_front)
            ring_mask = 1.0 - np.exp(-((rr_pil / 0.16) ** 2))
            crest1 = np.exp(-(((rr_pil - r_front) / 0.24) ** 2)) * math.exp(-dt / 1.18) * ring_mask * win
            h_field += 0.38 * crest1
            shock_glow += 1.05 * crest1

            # 3) Silky harmonic secondary ripple trailing 0.48s behind
            if dt > 0.46:
                dt2 = dt - 0.46
                r_front2 = 1.08 * dt2
                crest2 = np.exp(-(((rr_pil - r_front2) / 0.24) ** 2)) * math.exp(-dt2 / 0.92) * ring_mask * win
                h_field += 0.15 * crest2
                shock_glow += 0.48 * crest2

            # Crown pillar itself radiates warm golden honey light throughout impact & rebound
            shock_glow[CENTER_IDX] = max(shock_glow[CENTER_IDX], 1.15 * math.exp(-dt / 0.85) * win)

    # --- Per-Pillar Physical Strike Recoil & Warm Internal Honey-Gold Glow ---
    recoil = np.zeros(N_PIL, dtype=np.float64)
    strike_glow = np.zeros(N_PIL, dtype=np.float64)
    for p in range(N_PIL):
        ts = pil_hit_times[p]
        if len(ts) == 0:
            continue
        # Most recent past hit (including wrapped previous cycle!)
        past_idx = int(np.searchsorted(ts, t, side="right")) - 1
        if past_idx >= 0:
            age = t - float(ts[past_idx])
            if age < 4.5:
                vel = float(pil_hit_vels[p][past_idx])
                # Crisp damped tactile vertical recoil (skip crown at climax since it has the deep press!)
                if not (p == CENTER_IDX and t >= T_CLIMAX - 0.02 and age < 1.8):
                    recoil[p] = -0.032 * vel * math.exp(-age / 0.19) * math.cos(age * 25.0)
                strike_glow[p] = vel * math.exp(-age / 0.62)

    # Subtle tactile weight dimple directly beneath the rolling bronze sphere
    d_orb = np.hypot(px - orb_x[fr], py - orb_y[fr])
    # Zero dimple during the brief pre-climax apex hop
    hop_u = (t - (T_CLIMAX - 0.34)) / 0.34
    in_hop = (0.0 < hop_u < 1.0)
    weight_fac = 0.0 if in_hop else 1.0
    roll_dimple = -0.018 * weight_fac * np.exp(-((d_orb / 0.145) ** 2))
    # Subtle warm proximity luminescence right beneath the surfing bronze sphere
    prox_glow = 0.26 * weight_fac * np.exp(-((d_orb / 0.19) ** 2))

    h_final = np.clip(h_field + recoil + roll_dimple, 0.14, 0.94)
    heights[fr] = h_final.astype(np.float32)

    # Combine internal honey-gold SSS glow (tasteful, warm, sunlit — zero harsh neon!)
    # Subtle ambient wave-crest sheen in Act III vortex adds unmistakable momentum
    vortex_crest_glow = 0.16 * w3 * (wave3 ** 2.2) * (0.4 + 0.6 * s5(tight))
    g_final = np.clip(strike_glow + shock_glow + prox_glow + vortex_crest_glow, 0.0, 1.25)
    glows[fr] = g_final.astype(np.float32)

    # --- Exact Non-Interpenetrating Support Height for Mirror-Satin Bronze Sphere ---
    z_top = COLLAR_TOP_Z + h_final
    dr = np.maximum(0.0, d_orb - pil_radii)
    inside = dr < R_ORB
    z_req = np.where(inside, z_top + np.sqrt(np.maximum(0.0, R_ORB**2 - dr**2)), -10.0)
    z_sup = float(np.max(z_req))

    # Graceful 0.085m apex arc hop right onto the Crown Pillar at t = 28.46..28.80s!
    if in_hop:
        z_sup += 0.085 * (math.sin(math.pi * hop_u) ** 1.35)
    orb_z[fr] = z_sup

    # --- Diegetic 24-Segment Bronze Halo Ring Fill (0.06 -> 1.00 at Climax -> 0.06 seamless!) ---
    if t < T_ACT2:
        hf = 0.06 + 0.16 * float(s5(t / T_ACT2))
        hp = 0.0
    elif t < T_ACT3:
        hf = 0.22 + 0.34 * float(s5((t - T_ACT2) / (T_ACT3 - T_ACT2)))
        hp = 0.0
    elif t < T_CLIMAX:
        # Fills smoothly & urgently 0.56 -> 1.00 across Act III spiral convergence!
        p3 = (t - T_ACT3) / (T_CLIMAX - T_ACT3)
        hf = 0.56 + 0.44 * (p3 ** 0.92)
        hp = 0.22 * (p3 ** 3.0)
    else:
        dt = t - T_CLIMAX
        hp = float(math.exp(-dt / 0.72) * (1.0 - s5((dt - 2.0) / 0.95)))
        # Holds full golden crown briefly during shockwave, then eases smoothly back to 0.06!
        ret = float(s5((dt - 0.55) / (DUR - T_CLIMAX - 0.65)))
        hf = 1.00 * (1.0 - ret) + 0.06 * ret
    halo_fill[fr] = float(np.clip(hf, 0.0, 1.0))
    halo_pulse[fr] = float(np.clip(hp, 0.0, 1.0))

# Polish orb_z with a tiny non-penetrating upper envelope (eliminates micro-jitter, NEVER penetrates!)
orb_z_smooth = gaussian_filter1d(orb_z, sigma=1.8, mode="wrap")
orb_z_final = np.maximum(orb_z + 0.0015, orb_z_smooth)
orb_pos = np.stack([orb_x, orb_y, orb_z_final], axis=1).astype(np.float32)

# ---------------------------------------------------------------------------
# 6. Physical Rolling Rotation for Bronze Sphere (100% Periodic!)
# ---------------------------------------------------------------------------
# Integrate incremental axis-angle rolling rotation as sphere rolls over pillars,
# then smoothly unwind the residual angle over the 2.5s return glide so q(0) == q(N)!
def _quat_mul(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return np.array([
        w1*w2 - x1*x2 - y1*y2 - z1*z2,
        w1*x2 + x1*w2 + y1*z2 - z1*y2,
        w1*y2 - x1*z2 + y1*w2 + z1*x2,
        w1*z2 + x1*y2 - y1*x2 + z1*w2,
    ], dtype=np.float64)


def _axis_angle_quat(ax: float, ay: float, az: float, ang: float) -> np.ndarray:
    ha = 0.5 * ang
    s = math.sin(ha)
    return np.array([math.cos(ha), ax * s, ay * s, az * s], dtype=np.float64)


def _quat_slerp(q0: np.ndarray, q1: np.ndarray, u: float) -> np.ndarray:
    dot = float(np.dot(q0, q1))
    if dot < 0.0:
        q1 = -q1
        dot = -dot
    if dot > 0.9995:
        q = q0 + u * (q1 - q0)
        return q / (np.linalg.norm(q) + 1e-12)
    th0 = math.acos(max(-1.0, min(1.0, dot)))
    th = th0 * u
    q2 = (q1 - q0 * dot)
    q2 /= (np.linalg.norm(q2) + 1e-12)
    return q0 * math.cos(th) + q2 * math.sin(th)


orb_quat = np.zeros((N_FRAMES, 4), dtype=np.float64)
q_cur = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float64)
orb_quat[0] = q_cur
for fr in range(1, N_FRAMES):
    dx = orb_x[fr] - orb_x[fr - 1]
    dy = orb_y[fr] - orb_y[fr - 1]
    ds = math.hypot(dx, dy)
    if ds > 1e-7:
        # Roll axis = up x vel = (-dy, dx, 0) / ds
        ang = ds / R_ORB
        dq = _axis_angle_quat(-dy / ds, dx / ds, 0.0, ang)
        q_cur = _quat_mul(dq, q_cur)
        q_cur /= (np.linalg.norm(q_cur) + 1e-12)
    orb_quat[fr] = q_cur

# Smoothly align end quaternion back to identity [1, 0, 0, 0] across the return glide (t > T_HOLD_END)
# so Frame 1920 matches Frame 0 with zero rotation pop!
q_end_inv = np.array([orb_quat[-1, 0], -orb_quat[-1, 1], -orb_quat[-1, 2], -orb_quat[-1, 3]], dtype=np.float64)
q_id = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float64)
for fr, t in enumerate(t_frames):
    if t > T_HOLD_END:
        u = float(s5((t - T_HOLD_END) / (DUR - T_HOLD_END)))
        q_corr = _quat_slerp(q_id, q_end_inv, u)
        orb_quat[fr] = _quat_mul(q_corr, orb_quat[fr])
        orb_quat[fr] /= (np.linalg.norm(orb_quat[fr]) + 1e-12)
orb_quat_f32 = orb_quat.astype(np.float32)

# ---------------------------------------------------------------------------
# 7. Seamless Loop Verification & Export
# ---------------------------------------------------------------------------
# Compare Frame 0 against the extrapolated Frame N (wrap continuity check!)
err_h = float(np.max(np.abs(heights[0] - heights[-1])))
err_g = float(np.max(np.abs(glows[0] - glows[-1])))
err_orb = float(np.linalg.norm(orb_pos[0] - orb_pos[-1]))
err_halo = float(abs(halo_fill[0] - halo_fill[-1]))

# Verify zero sphere-pillar interpenetration across all 1,920 frames!
min_clearance = 999.0
for fr in range(N_FRAMES):
    d = np.hypot(orb_pos[fr, 0] - px, orb_pos[fr, 1] - py)
    dr = np.maximum(0.0, d - pil_radii)
    inside = dr < R_ORB
    z_top = COLLAR_TOP_Z + heights[fr]
    z_req = np.where(inside, z_top + np.sqrt(np.maximum(0.0, R_ORB**2 - dr**2)), -10.0)
    clr = float(orb_pos[fr, 2] - np.max(z_req))
    if clr < min_clearance:
        min_clearance = clr

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
np.savez_compressed(
    OUT_PATH,
    fps=np.int32(FPS),
    bpm=np.float64(BPM),
    dur=np.float64(DUR),
    n_frames=np.int32(N_FRAMES),
    grid=np.int32(GRID),
    n_pil=np.int32(N_PIL),
    center_idx=np.int32(CENTER_IDX),
    pitch=np.float64(PITCH),
    deck_z=np.float64(DECK_Z),
    collar_top_z=np.float64(COLLAR_TOP_Z),
    r_orb=np.float64(R_ORB),
    r_pil=np.float64(R_PIL),
    r_crown=np.float64(R_CROWN),
    px=px.astype(np.float32),
    py=py.astype(np.float32),
    ix=ix_arr,
    iy=iy_arr,
    rr=rr_pil.astype(np.float32),
    u_sc=u_sc_pil.astype(np.float32),
    v_sc=v_sc_pil.astype(np.float32),
    is_alabaster=is_alabaster,
    is_crown=is_crown,
    heights=heights,
    glows=glows,
    halo_fill=halo_fill,
    halo_pulse=halo_pulse,
    shock_ring_r=shock_ring_r,
    orb_pos=orb_pos,
    orb_quat=orb_quat_f32,
    orb_speed=orb_speed,
    act_id=act_id,
    hit_t=hit_t,
    hit_midi=hit_midi,
    hit_vel=hit_vel,
    hit_role=hit_role,
    hit_pil=hit_pil,
    hit_pan=hit_pan,
    bass_t=bass_t,
    bass_dur=bass_dur,
    bass_notes=bass_notes,
    bass_vel=bass_vel,
    t_act2=np.float64(T_ACT2),
    t_act3=np.float64(T_ACT3),
    t_climax=np.float64(T_CLIMAX),
)

print(
    f"[solstice_wave_v2/sim] Saved -> {OUT_PATH}\n"
    f"  duration={DUR:.2f}s ({N_FRAMES} frames @ {FPS}fps, {N_BARS} bars @ {BPM:.0f} BPM)\n"
    f"  grid={GRID}x{GRID} ({N_PIL} pillars: {int(is_alabaster.sum())} Alabaster, {int((1-is_alabaster).sum())} Celadon Jade)\n"
    f"  musical strikes={len(hit_t)} | bass chords={len(bass_t)}\n"
    f"  beats: Act I=0.00s | Act II (Dual Waves)={T_ACT2:.2f}s | Act III (Spiral Vortex)={T_ACT3:.2f}s | Climax (Crown Impact)={T_CLIMAX:.2f}s\n"
    f"  seam delta (f0 vs f{N_FRAMES-1}): dH={err_h:.4f}m | dG={err_g:.4f} | dOrb={err_orb:.4f}m | dHalo={err_halo:.4f}\n"
    f"  min sphere-pillar clearance={min_clearance*1000:.2f}mm (>=0 guarantees zero clipping!)",
    flush=True,
)
