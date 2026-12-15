"""Exact 36.0s seamless polyrhythm planetary orrery simulation for `orrery_v2`
("The Polyrhythm Planetary Orrery" — Swiss Haute Horlogerie, 36.0s True Seamless Loop @ 60fps = 2,160 frames).

    ~/rifeenv/bin/python sim.py <out.npz>

Harmonic Architecture:
  - 9 concentric machined 18k rose-gold orbital tracks (outermost r=1.04m -> innermost r=0.24m).
  - Exact integer revolutions per 36.0s loop: [8, 9, 10, 11, 12, 13, 14, 15, 16].
    -> 108 total 12-o'clock (+Y) meridian crossings (3.0 notes/sec average).
    -> Frame 2160 == Frame 0 mathematically (100% true seamless infinite loop!).
  - Open-voiced C-minor 9 / Eb-major 9 Interstellar-inspired chime scale (zero minor-2nd clashes!):
        k=0 (r=1.04m,  8 revs): C3  (48)
        k=1 (r=0.94m,  9 revs): G3  (55)
        k=2 (r=0.84m, 10 revs): Bb3 (58)
        k=3 (r=0.74m, 11 revs): C4  (60)
        k=4 (r=0.64m, 12 revs): Eb4 (63)
        k=5 (r=0.54m, 13 revs): G4  (67)
        k=6 (r=0.44m, 14 revs): Bb4 (70)
        k=7 (r=0.34m, 15 revs): D5  (74)
        k=8 (r=0.24m, 16 revs): G5  (79)
    Every geometric symmetry automatically produces a pure consonant chord:
      * t =  0.00s (Eclipse Burst):      All 9 planets -> Cm9 / Eb-maj9 grand unison chord!
      * t =  9.00s & 27.00s (Quarter):   k=0,4,8       -> C minor triad (C3, Eb4, G5)
      * t = 12.00s & 24.00s (3-Arm):     k=1,4,7       -> Eb major 7 (G3, Eb4, D5)
      * t = 18.00s (Opposing Split):     k=0,2,4,6,8   -> C minor 7 (C3, Bb3, Eb4, Bb4, G5) on +Y,
                                         k=1,3,5,7     -> 4 gold planets opposing on -Y!
      * t = 31.50..33.75s (Cascade):     Accelerating ascending 9-note arpeggio C3 -> G5!
      * t = 33.75..36.00s (Convergence): Breathless 2.25s silent approach into Eclipse!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

OUT_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/orrery_v2/sim.npz")

FPS = 60
DUR = 36.0
N_FRAMES = int(round(DUR * FPS))  # 2,160 exact frames (Frame 2160 wraps seamlessly to Frame 0!)
t_frames = np.arange(N_FRAMES, dtype=np.float64) / float(FPS)

# ---------------------------------------------------------------------------
# 1. Nine Concentric Orbital Tracks (Outermost k=0 -> Innermost k=8)
# ---------------------------------------------------------------------------
N_TRACKS = 9
TRACK_REVS = np.array([8, 9, 10, 11, 12, 13, 14, 15, 16], dtype=np.int32)
TRACK_R = np.linspace(1.04, 0.24, N_TRACKS, dtype=np.float32)  # exact 0.10m pitch, r=0.24..1.04m
PLANET_R = np.linspace(0.036, 0.028, N_TRACKS, dtype=np.float32)  # generous >=28mm clearance!

# Open-voiced C-minor 9 / Eb-major 9 (C3 up to G5) — zero semitone clashes on any symmetry!
TRACK_MIDI = np.array([48, 55, 58, 60, 63, 67, 70, 74, 79], dtype=np.int32)
TRACK_NOTE_NAMES = np.array(["C3", "G3", "Bb3", "C4", "Eb4", "G4", "Bb4", "D5", "G5"])

# Alternating metals: even tracks (0,2,4,6,8) = mirror-chrome platinum (1), odd (1,3,5,7) = 18k gold (0)
# At Half-Cycle (t=18.0s), ALL 5 Platinum planets align on +Y (12 o'clock) & ALL 4 Gold planets on -Y (6 o'clock)!
TRACK_IS_PLATINUM = np.array([(k % 2 == 0) for k in range(N_TRACKS)], dtype=np.int32)

# Stereo panning map: deep outer tracks left-center -> bright inner tracks center-right (balanced!)
TRACK_PAN = np.linspace(-0.54, 0.54, N_TRACKS, dtype=np.float32)

# ---------------------------------------------------------------------------
# 2. Exact Frame-Synced Orbital Angles, 3D Positions & Meridian Crossing Events
# ---------------------------------------------------------------------------
# Clockwise from 12 o'clock (+Y):
#   phi_k(t) = 2*pi * revs_k * (t / DUR)
#   x = r_k * sin(phi_k),  y = r_k * cos(phi_k)
# At t = 0.0 (and t = 36.0): phi_k = 0 -> ALL 9 planets sit at (0, +r_k) along 12 o'clock meridian!
planet_phi = np.zeros((N_FRAMES, N_TRACKS), dtype=np.float64)
planet_xy = np.zeros((N_FRAMES, N_TRACKS, 2), dtype=np.float32)
for k in range(N_TRACKS):
    phi = (2.0 * math.pi * float(TRACK_REVS[k])) * (t_frames / DUR)
    planet_phi[:, k] = phi
    planet_xy[:, k, 0] = (float(TRACK_R[k]) * np.sin(phi)).astype(np.float32)
    planet_xy[:, k, 1] = (float(TRACK_R[k]) * np.cos(phi)).astype(np.float32)

# Generate all 108 exact 12-o'clock (+Y) meridian crossings in [0.0, DUR)
hit_t_list: list[float] = []
hit_track_list: list[int] = []
hit_midi_list: list[int] = []
hit_rev_idx_list: list[int] = []

for k in range(N_TRACKS):
    revs = int(TRACK_REVS[k])
    for n in range(revs):
        t_hit = (n * DUR) / float(revs)
        hit_t_list.append(t_hit)
        hit_track_list.append(k)
        hit_midi_list.append(int(TRACK_MIDI[k]))
        hit_rev_idx_list.append(n)

# Sort chronologically, breaking simultaneous ties from outermost bass (k=0) -> innermost treble (k=8)
order = sorted(range(len(hit_t_list)), key=lambda i: (round(hit_t_list[i], 6), hit_track_list[i]))
hit_t = np.array([hit_t_list[i] for i in order], dtype=np.float64)
hit_track = np.array([hit_track_list[i] for i in order], dtype=np.int32)
hit_midi = np.array([hit_midi_list[i] for i in order], dtype=np.int32)
hit_rev_idx = np.array([hit_rev_idx_list[i] for i in order], dtype=np.int32)

# Compute coincidence multiplicity (how many planets cross simultaneously at each hit!)
# e.g. 9 at Eclipse (t=0), 5 at Half-Cycle (t=18), 3 at Quarter/Third symmetries (t=9,12,24,27)
hit_multiplicity = np.ones(len(hit_t), dtype=np.int32)
for i in range(len(hit_t)):
    dt = np.abs(hit_t - hit_t[i])
    dt = np.minimum(dt, DUR - dt)
    hit_multiplicity[i] = int(np.sum(dt < 1e-4))

# Expressive musical velocity per crossing (humanized + lifted on geometric symmetries & final crescendo!)
rng = np.random.default_rng(8802)
hit_vel = np.zeros(len(hit_t), dtype=np.float32)
for i in range(len(hit_t)):
    t_h = float(hit_t[i])
    k = int(hit_track[i])
    mult = int(hit_multiplicity[i])
    # Base musical weight: slightly fuller on deep outer tracks & shimmering crown
    base = 0.64 + 0.04 * (1.0 - k / 8.0)
    if mult >= 9:        # Full Eclipse Unison (t=0.0)
        base = 0.96
    elif mult >= 5:      # Half-Cycle Opposing Split (t=18.0)
        base = 0.87
    elif mult >= 3:      # Quarter / 3-Arm Triskelion Symmetries (t=9, 12, 24, 27)
        base = 0.80
    elif mult == 2:      # Pairwise consonances (t=4.5, 7.2, 13.5, 14.4, ...)
        base = 0.72
    # Dramatic accelerating crescendo on the final ascending arpeggio (31.50s -> 33.75s)!
    if 31.4 <= t_h <= 33.9:
        u_asc = (t_h - 31.4) / 2.5
        base = max(base, 0.72 + 0.20 * u_asc)
    # Gentle organic humanization (preserve symmetry chords cleanly!)
    jit = 0.015 if mult >= 3 else 0.032
    hit_vel[i] = float(np.clip(base * (1.0 + rng.normal(0.0, jit)), 0.45, 1.0))

# ---------------------------------------------------------------------------
# 3. Periodic Wrapped Visual Curves (100% Seamless Across t=36.0 -> t=0.0!)
# ---------------------------------------------------------------------------

def smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def wrap_age(t: float, t_event: float, period: float = DUR) -> float:
    """Elapsed time since `t_event` wrapped cleanly modulo `period` in [0, period)."""
    return (t - t_event) % period


def wrap_dist(t: float, t_event: float, period: float = DUR) -> float:
    """Shortest unsigned distance between `t` and `t_event` on the circular loop."""
    d = abs(t - t_event) % period
    return min(d, period - d)


# (a) Per-track periodic meridian flash curve (0..1) — wraps smoothly across t=36 -> t=0!
track_flash = np.zeros((N_FRAMES, N_TRACKS), dtype=np.float32)
for k in range(N_TRACKS):
    hits_k = hit_t[hit_track == k]
    for f, t in enumerate(t_frames):
        # Find most recent crossing on the circular 36s timeline
        ages = (t - hits_k) % DUR
        age = float(np.min(ages))
        # Also tiny 0.035s pre-glow right as sphere enters the sapphire meridian beam!
        until = float(np.min((hits_k - t) % DUR))
        pre = math.exp(-((until / 0.040) ** 2)) * 0.45 if until < 0.14 else 0.0
        post = math.exp(-age / 0.48) if age < 3.5 else 0.0
        track_flash[f, k] = float(min(1.0, max(post, pre)))

# (b) Global Eclipse Unison Burst curve (peaks sharply at t=0.0==36.0, pre-tension ramp 34.0..36.0!)
eclipse_burst = np.zeros(N_FRAMES, dtype=np.float32)
convergence_tension = np.zeros(N_FRAMES, dtype=np.float32)
for f, t in enumerate(t_frames):
    # Post-eclipse golden burst + tiny 0.08s pre-ignition halo right before t=36.0
    age0 = t % DUR
    until0 = (DUR - t) % DUR
    post_b = math.exp(-age0 / 0.85)
    pre_b = 0.65 * math.exp(-((until0 / 0.16) ** 2)) if until0 < 0.6 else 0.0
    eclipse_burst[f] = float(min(1.0, max(post_b, pre_b)))

    # Tension rises smoothly during the final 4.5s convergence (31.5s -> 36.0s) and releases after eclipse!
    if t >= 31.0:
        u_ten = smoothstep((t - 31.0) / 4.85)
        convergence_tension[f] = float(u_ten)
    elif t <= 1.2:
        # Smooth seamless decay out of the eclipse peak across Frame 0!
        convergence_tension[f] = float(1.0 - smoothstep(t / 1.2))
    else:
        convergence_tension[f] = 0.0

# (c) Diegetic Outer Bezel 12-Hour Countdown Progress Ticks (shape: N_FRAMES x 12)
#     Tick h (index 0..11 = 1 o'clock..12 o'clock) ignites progressively every 3.0s (3s, 6s, ..., 36s)!
#     All 12 blaze at Eclipse (t=0.0 == 36.0), then exhale cleanly back to ember during t=0.6..1.6s!
bezel_ticks = np.zeros((N_FRAMES, 12), dtype=np.float32)
for f, t in enumerate(t_frames):
    eb = float(eclipse_burst[f])
    for idx in range(12):
        hour_num = idx + 1  # 1..12 (1 o'clock .. 12 o'clock)
        t_on = hour_num * 3.0  # 3.0, 6.0, ..., 36.0s
        if idx < 11:
            # Ignite smoothly at t_on, hold through 36.0s, exhale cleanly after eclipse!
            if t >= t_on - 0.35:
                lit = smoothstep((t - (t_on - 0.35)) / 0.35)
            elif t <= 1.55:
                # Staggered graceful post-eclipse exhale wave around the bezel (t=0.55..1.55s)
                t_off_start = 0.50 + idx * 0.055
                lit = 1.0 - smoothstep((t - t_off_start) / 0.42)
            else:
                lit = 0.0
        else:
            # 12 o'clock crown tick: builds dynamically during the final 2.0s convergence (34.0..36.0s)!
            if t >= 33.8:
                lit = smoothstep((t - 33.8) / 2.0)
            elif t <= 1.45:
                lit = 1.0 - smoothstep((t - 0.65) / 0.75)
            else:
                lit = 0.0
        # Combine base lit state (0..1) with Eclipse Burst surge (up to 2.2!)
        bezel_ticks[f, idx] = float(lit + 1.15 * eb)

# (d) Symmetry Alignment Coherence Metric (0..1, useful for subtle lighting shimmer on 3-arm / half-cycle / eclipse!)
#     Measures phase-order parameter |mean(exp(i*phi_k))| and |mean(exp(i*2*phi_k))|
order_1 = np.abs(np.mean(np.exp(1j * planet_phi), axis=1)).astype(np.float32)  # peaks=1.0 at t=0 (Eclipse!)
order_2 = np.abs(np.mean(np.exp(2j * planet_phi), axis=1)).astype(np.float32)  # peaks=1.0 at t=0 & t=18 (Half-cycle!)
order_3 = np.abs(np.mean(np.exp(3j * planet_phi), axis=1)).astype(np.float32)  # peaks=1.0 at t=0, 12, 24 (3-arm!)

# Verify exact seamless loop math (Frame 2160 == Frame 0!)
phi_end = (2.0 * math.pi * TRACK_REVS.astype(np.float64)) * (DUR / DUR)
err_xy = float(np.max(np.abs(np.sin(phi_end) - np.sin(planet_phi[0]))) + np.max(np.abs(np.cos(phi_end) - np.cos(planet_phi[0]))))
assert err_xy < 1e-12, f"Loop wrap error too high: {err_xy}"

# ---------------------------------------------------------------------------
# 4. Save Everything Cleanly to sim.npz
# ---------------------------------------------------------------------------
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
np.savez(
    OUT_PATH,
    fps=np.int32(FPS),
    dur=np.float64(DUR),
    n_frames=np.int32(N_FRAMES),
    n_tracks=np.int32(N_TRACKS),
    track_revs=TRACK_REVS,
    track_r=TRACK_R,
    planet_r=PLANET_R,
    track_midi=TRACK_MIDI,
    track_notes=TRACK_NOTE_NAMES,
    track_is_platinum=TRACK_IS_PLATINUM,
    track_pan=TRACK_PAN,
    planet_phi=planet_phi.astype(np.float32),
    planet_xy=planet_xy,
    hit_t=hit_t,
    hit_track=hit_track,
    hit_midi=hit_midi,
    hit_rev_idx=hit_rev_idx,
    hit_multiplicity=hit_multiplicity,
    hit_vel=hit_vel,
    track_flash=track_flash,
    eclipse_burst=eclipse_burst,
    convergence_tension=convergence_tension,
    bezel_ticks=bezel_ticks,
    order_1=order_1,
    order_2=order_2,
    order_3=order_3,
)

# Summarize key story beats for verification
beats = [
    ("Frame 0  — Eclipse Burst (All 9 Unison)", 0.00),
    ("t= 5.0s  — Rippling Wave Arc",            5.00),
    ("t=12.0s  — 3-Arm Triskelion Symmetry",   12.00),
    ("t=18.0s  — Half-Cycle Opposing Split",   18.00),
    ("t=31.0s  — Tense Near-Convergence",      31.00),
    ("t=35.8s  — Milliseconds Before Eclipse", 35.80),
]
print(
    f"orrery_v2 sim saved -> {OUT_PATH}\n"
    f"  duration={DUR:.2f}s ({N_FRAMES} frames @ {FPS}fps) | loop_err={err_xy:.2e}\n"
    f"  tracks={N_TRACKS} | revs={TRACK_REVS.tolist()} | total meridian hits={len(hit_t)}\n"
    f"  scale={TRACK_NOTE_NAMES.tolist()} (MIDI {TRACK_MIDI.tolist()})",
    flush=True,
)
for label, ts in beats:
    fr = int(round(ts * FPS)) % N_FRAMES
    print(
        f"  beat {label:40s} | f={fr:04d} | o1={order_1[fr]:.2f} o2={order_2[fr]:.2f} "
        f"o3={order_3[fr]:.2f} | burst={eclipse_burst[fr]:.2f} tension={convergence_tension[fr]:.2f}",
        flush=True,
    )
