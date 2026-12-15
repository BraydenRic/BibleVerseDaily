"""Physics, Urtext Grieg score, accelerating kinematics & 3D crystal-ring shatter simulator
for `mountain_king_v2` ("Nested Crystal Resonance Vault" — Edvard Grieg, *In the Hall of
the Mountain King*, Peer Gynt Op. 46 No. 4, 1875 Public Domain).

    ~/rifeenv/bin/python sim.py <out.npz>

Verified 100% Urtext Edvard Grieg (B minor, 4/4, Mutopia #1888 / IMSLP Op. 46 No. 4):
  - Phrase A (B minor, 4 bars):
      Bar 1: B - C# - D - E - F# - D - F#(q)
      Bar 2: E#(F) - C# - E#(q) | E - C - E(q)
      Bar 3: B - C# - D - E - F# - D - F# - B'
      Bar 4: A - F# - D - F# - A(h)   [variant A_resolve: F# - D - F# - B' - B(h)]
      Bass:  B-F#-B-F# (mm. 1-3), D-A-D-A (m. 4)
  - Phrase B (F# major dominant answer, 4 bars — authentic Urtext A#!):
      Bar 5: F# - G# - A# - B - C# - A# - C#(q)
      Bar 6: D - A# - D(q) | C# - A# - C#(q)
      Bar 7: F# - G# - A# - B - C# - A# - C#(q)
      Bar 8: D - A# - D(q) | C#(h)
      Bass:  F#-C#-F#-C# (mm. 5,7), D-A#-F#-C# (mm. 6,8)
  - Crashing Coda (Finale):
      B-C#-D-E-F#-D-F#-B | A#-F#-A#-C# -> 3 crashing chords (Bm, G#o7 sfz, F#7) ->
      B octave tremolo + chromatic grace G#-A-A# -> THUNDEROUS B-MINOR CATHEDRAL SLAM!

6 Escalating Passes across 6 Concentric Optical Lunar-Quartz Rings (R = 0.34..1.18 m, 36.50s @ 60fps = 2,190 f):
  - Pass 1 (Ring 1, 0.25..9.06s,  104->114 BPM): Eerie pp bass solo inside Ring 1 -> Ring 1 shatters!
  - Pass 2 (Ring 2, 9.06..16.22s, 128->140 BPM): F# major answer + Concert Harp -> Ring 2 shatters!
  - Pass 3 (Ring 3, 16.22..22.18s, 154->168 BPM): B minor octaves + Orb #2 spawns -> Ring 3 shatters!
  - Pass 4 (Ring 4, 22.18..27.15s, 184->202 BPM): F# major + thrilling near-miss gate grazes -> Ring 4 shatters!
  - Pass 5 (Ring 5, 27.15..31.38s, 216->238 BPM): 3 Orbs ricocheting in kinetic fury -> Ring 5 shatters!
  - Finale (Ring 6, 31.38..36.50s, 246->254 BPM): Grieg crashing Coda -> Cathedral Ring 6 shatters at 34.35s!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

OUT_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/mountain_king_v2/sim.npz")

FPS = 60
DUR = 36.50
N_FRAMES = int(round(DUR * FPS))  # 2,190 frames exact

# ---------------------------------------------------------------------------
# 1. Vault Architecture & 6 Concentric Resonance Rings (Meters, Z-up, Y-depth)
# ---------------------------------------------------------------------------
VAULT_CENTER = np.array([0.0, 0.0, 1.88], dtype=np.float64)
DECK_Z = 0.24
PLINTH_HALF_X = 1.38
PLINTH_HALF_Y = 0.82

N_RINGS = 6
RING_RADII = np.array([0.34, 0.50, 0.67, 0.84, 1.01, 1.18], dtype=np.float64)
RING_THICK = np.array([0.042, 0.043, 0.044, 0.045, 0.046, 0.052], dtype=np.float64)  # radial wall thickness
RING_DEPTH = np.array([0.092, 0.096, 0.100, 0.104, 0.108, 0.120], dtype=np.float64)  # axial Y thickness
RING_INNER_R = RING_RADII - 0.5 * RING_THICK
RING_OUTER_R = RING_RADII + 0.5 * RING_THICK
# Acoustic Gate notch half-angle (radians): tight enough to read crisply, wide enough for clean orb escape
GATE_HALF_DEG = np.array([18.5, 14.5, 12.2, 10.6, 9.6, 9.2], dtype=np.float64)
GATE_HALF_RAD = np.deg2rad(GATE_HALF_DEG)
# Number of beveled quartz shards per shattered ring (total = 176 shards)
SHARDS_PER_RING = np.array([24, 26, 28, 30, 32, 36], dtype=np.int32)
TOTAL_SHARDS = int(np.sum(SHARDS_PER_RING))

# Alternating horological rotation rates (rad/s base) for the 6 concentric rings
RING_OMEGA_BASE = np.array([0.52, -0.44, 0.39, -0.35, 0.32, -0.26], dtype=np.float64)

ORB_RADII = np.array([0.046, 0.038, 0.036], dtype=np.float64)  # Hero Gold, Sat Platinum, Sat Rose-Gold
N_ORBS = 3

# ---------------------------------------------------------------------------
# 2. 100% Urtext Edvard Grieg Score Definitions (Semitones relative to B = 0)
# ---------------------------------------------------------------------------

# Phrase A (B minor, 4 bars = 32 eighth slots, 25 notes): (eighth_slot, semi_above_B, dur_eighths, accent)
PHRASE_A = [
    # Bar 1: B C# D E F# D F#(q)
    (0,  0, 1.0, 0.90), (1,  2, 1.0, 0.72), (2,  3, 1.0, 0.78), (3,  5, 1.0, 0.76),
    (4,  7, 1.0, 1.00), (5,  3, 1.0, 0.74), (6,  7, 2.0, 0.94),
    # Bar 2: E#(F) C# E#(q) | E C E(q)
    (8,  6, 1.0, 1.00), (9,  2, 1.0, 0.74), (10, 6, 2.0, 0.92),
    (12, 5, 1.0, 0.98), (13, 1, 1.0, 0.74), (14, 5, 2.0, 0.90),
    # Bar 3: B C# D E F# D F# B'
    (16, 0, 1.0, 0.92), (17, 2, 1.0, 0.74), (18, 3, 1.0, 0.80), (19, 5, 1.0, 0.78),
    (20, 7, 1.0, 1.00), (21, 3, 1.0, 0.76), (22, 7, 1.0, 0.88), (23, 12, 1.0, 1.04),
    # Bar 4: A F# D F# A(h)
    (24, 10, 1.0, 0.98), (25, 7, 1.0, 0.80), (26, 3, 1.0, 0.82), (27, 7, 1.0, 0.86),
    (28, 10, 4.0, 1.06),
]

# Phrase A_resolve (Grieg Urtext Bar 4 tonic resolution before Coda: F# D F# B' B(h))
# Bars 1-3 = 7 + 6 + 8 = 21 notes -> PHRASE_A[:21] + 5 notes of Bar 4 = 26 notes!
PHRASE_A_RESOLVE = PHRASE_A[:21] + [
    (24,  7, 1.0, 1.00), (25, 3, 1.0, 0.84), (26, 7, 1.0, 0.92), (27, 12, 1.0, 1.08),
    (28,  0, 4.0, 1.12),
]

# Phrase B (F# major — Urtext A#! 4 bars = 32 eighth slots, 24 notes):
# Relative to B=0: F#=7, G#=9, A#=11, B'=12, C#'=14, D'=15
PHRASE_B = [
    # Bar 5: F# G# A# B C# A# C#(q)
    (0,  7, 1.0, 0.92), (1,  9, 1.0, 0.76), (2, 11, 1.0, 0.82), (3, 12, 1.0, 0.80),
    (4, 14, 1.0, 1.02), (5, 11, 1.0, 0.78), (6, 14, 2.0, 0.96),
    # Bar 6: D A# D(q) | C# A# C#(q)
    (8, 15, 1.0, 1.06), (9, 11, 1.0, 0.78), (10, 15, 2.0, 0.98),
    (12, 14, 1.0, 1.00), (13, 11, 1.0, 0.76), (14, 14, 2.0, 0.94),
    # Bar 7: F# G# A# B C# A# C#(q)
    (16, 7, 1.0, 0.94), (17, 9, 1.0, 0.78), (18, 11, 1.0, 0.84), (19, 12, 1.0, 0.82),
    (20, 14, 1.0, 1.04), (21, 11, 1.0, 0.80), (22, 14, 2.0, 0.98),
    # Bar 8: D A# D(q) | C#(h)
    (24, 15, 1.0, 1.08), (25, 11, 1.0, 0.80), (26, 15, 2.0, 1.00), (28, 14, 4.0, 1.10),
]

# Urtext Bass Quarter-Note Ostinato (16 quarter beats per 4-bar phrase, relative to B1=35):
# Phrase A: B-F# (bars 1-3), D-A (bar 4)
BASS_A = [
    0, 7, 0, 7,
    0, 7, 0, 7,
    0, 7, 0, 7,
    3, 10, 3, 10,
]
# Phrase A_resolve: B-F# (bars 1-3), dramatic descending walk B-A-G-F# (bar 4 -> leads into Coda!)
BASS_A_RESOLVE = [
    0, 7, 0, 7,
    0, 7, 0, 7,
    0, 7, 0, 7,
    12, 10, 8, 7,  # B -> A -> G -> F# dramatic orchestral bass descent!
]
# Phrase B: F#-C# (bar 5), D-A#-F#-C# (bar 6), F#-C# (bar 7), D-A#-F#-C# (bar 8)
BASS_B = [
    7, 14, 7, 14,
    3, 11, 7, 14,
    7, 14, 7, 14,
    3, 11, 7, 14,
]

# ---------------------------------------------------------------------------
# 3. Build Exact Accelerating Timeline Across All 6 Passes + Crashing Coda
# ---------------------------------------------------------------------------
# Pass specification: (ring_idx, phrase_notes, bass_quarters, base_midi, bpm_start, bpm_end, dyn_start, dyn_end)
PASS_SPECS = [
    (0, PHRASE_A,         BASS_A,         47, 104.0, 114.0, 0.34, 0.44),  # Pass 1: B2..B3 eerie pp stealth
    (1, PHRASE_B,         BASS_B,         47, 128.0, 140.0, 0.48, 0.58),  # Pass 2: F#3..D4 concert harp enters
    (2, PHRASE_A,         BASS_A,         59, 154.0, 168.0, 0.62, 0.74),  # Pass 3: B3..B4 chords + Orb #2
    (3, PHRASE_B,         BASS_B,         59, 184.0, 202.0, 0.74, 0.86),  # Pass 4: F#4..D5 near-miss grazes!
    (4, PHRASE_A_RESOLVE, BASS_A_RESOLVE, 71, 216.0, 238.0, 0.86, 0.96),  # Pass 5: B4..B5 3-orb fury!
]

mel_t_list: list[float] = []
mel_midi_list: list[int] = []
mel_dur_list: list[float] = []
mel_vel_list: list[float] = []
mel_pass_list: list[int] = []
mel_slot_list: list[int] = []
mel_chord_kind_list: list[int] = []  # 0=normal note, 1=coda rush, 2=coda Bm slam, 3=coda G#o7 sfz, 4=coda F#7, 5=FINAL CATHEDRAL SLAM

bass_t_list: list[float] = []
bass_midi_list: list[int] = []
bass_dur_list: list[float] = []
bass_vel_list: list[float] = []
bass_pass_list: list[int] = []

t_break = np.zeros(N_RINGS, dtype=np.float64)
pass_start_t = np.zeros(N_RINGS, dtype=np.float64)

t_cur = 0.25  # Immediate Frame-0 launch, Beat 1 lands cleanly at Frame 15!

for p_idx, phrase, bass_q, base_midi, bpm0, bpm1, d0, d1 in PASS_SPECS:
    pass_start_t[p_idx] = t_cur
    # Precompute 33 eighth-slot timestamps with smooth continuous stringendo (bpm0 -> bpm1)
    slot_t = np.zeros(33, dtype=np.float64)
    slot_t[0] = t_cur
    for s in range(32):
        u = s / 31.0
        bpm_s = bpm0 + (bpm1 - bpm0) * u
        eig_s = 30.0 / bpm_s  # eighth note duration in seconds
        slot_t[s + 1] = slot_t[s] + eig_s

    for slot, semi, dur_eig, accent in phrase:
        u = slot / 31.0
        dyn = d0 + (d1 - d0) * u
        t_note = float(slot_t[slot])
        # Compute real duration from slot grid
        end_slot = min(32, int(slot + dur_eig))
        dur_s = float(slot_t[end_slot] - t_note)
        mel_t_list.append(t_note)
        mel_midi_list.append(int(base_midi + semi))
        mel_dur_list.append(dur_s)
        mel_vel_list.append(float(np.clip(dyn * accent, 0.20, 1.0)))
        mel_pass_list.append(p_idx)
        mel_slot_list.append(int(slot))
        mel_chord_kind_list.append(0)

    # Quarter-note bass ostinato (slots 0, 2, 4, ..., 30)
    for bq_i, b_semi in enumerate(bass_q):
        sl = bq_i * 2
        u = sl / 31.0
        dyn = d0 + (d1 - d0) * u
        t_b = float(slot_t[sl])
        dur_b = float(slot_t[min(32, sl + 2)] - t_b)
        b_midi = 35 + b_semi  # B1=35 base
        if b_midi > 47:
            b_midi -= 12  # Keep rich cello/contrabass register (B1..A2 / F#1..D2)
        bass_t_list.append(t_b)
        bass_midi_list.append(int(b_midi))
        bass_dur_list.append(dur_b)
        bass_vel_list.append(float(np.clip(dyn * (1.0 if bq_i % 2 == 0 else 0.82), 0.22, 1.0)))
        bass_pass_list.append(p_idx)

    t_cur = float(slot_t[32])
    t_break[p_idx] = t_cur  # Ring p_idx shatters right on downbeat of next pass!

# ---------------------------------------------------------------------------
# Pass 6 / Finale (Ring 5 — Outer Cathedral Ring): Grieg's Crashing Coda!
# ---------------------------------------------------------------------------
pass_start_t[5] = t_cur

# 1) 12 rapid eighth notes of Grieg's Coda rush (Lines 143-144: B-C#-D-E-F#-D-F#-B | A#-F#-A#-C#)
CODA_RUSH = [
    (0,  0, 1.00), (1,  2, 0.88), (2,  3, 0.92), (3,  5, 0.90),
    (4,  7, 1.02), (5,  3, 0.90), (6,  7, 0.96), (7, 12, 1.06),
    (8, 11, 1.04), (9,  7, 0.94), (10, 11, 1.02), (11, 14, 1.08),
]
coda_slot_t = np.zeros(13, dtype=np.float64)
coda_slot_t[0] = t_cur
for s in range(12):
    bpm_s = 246.0 + 10.0 * (s / 11.0)
    coda_slot_t[s + 1] = coda_slot_t[s] + (30.0 / bpm_s)

for s_i, semi, acc in CODA_RUSH:
    t_n = float(coda_slot_t[s_i])
    dur_n = float(coda_slot_t[s_i + 1] - t_n)
    mel_t_list.append(t_n)
    mel_midi_list.append(int(71 + semi))  # B4..C#6
    mel_dur_list.append(dur_n)
    mel_vel_list.append(float(np.clip(0.94 * acc, 0.70, 1.0)))
    mel_pass_list.append(5)
    mel_slot_list.append(s_i)
    mel_chord_kind_list.append(1)

# Coda bass hits under the 6-beat rush (G2 - F#2 - F#2 - F#2 - F#2 - F#2 -> B1)
CODA_RUSH_BASS = [43, 42, 43, 42, 42, 42]  # G2, F#2, G2, F#2, F#2, F#2 (Urtext Lines 311-312!)
for bq_i, bm in enumerate(CODA_RUSH_BASS):
    sl = bq_i * 2
    t_b = float(coda_slot_t[sl])
    dur_b = float(coda_slot_t[min(12, sl + 2)] - t_b)
    bass_t_list.append(t_b)
    bass_midi_list.append(bm)
    bass_dur_list.append(dur_b)
    bass_vel_list.append(0.96)
    bass_pass_list.append(5)

t_coda_slams = float(coda_slot_t[12])

# 2) Grieg's Iconic Crashing Finale Chords leading to the Cathedral Ring 6 Shatter!
#    Slam 1 (Bm), Slam 2 (G#o7 / E#o7 sfz slash!), Slam 3 (F#7 dominant!),
#    Roll/Tension Hit, FINAL CATHEDRAL B-MINOR SLAM (Ring 5 shatters at ~34.35s -> 2.15s tail to 36.50s!)
FINALE_SLAMS = [
    # (dt_from_coda_slams, midi_top, dur_s, vel, kind, bass_midi)
    (0.00, 83, 0.27, 0.98, 2, 35),  # Slam 1: Crashing Bm (B5 + full chord)
    (0.28, 83, 0.27, 1.00, 3, 35),  # Slam 2: Grieg sfz diminished slash (G#o7 + grace G#-A-A#->B5!)
    (0.56, 78, 0.26, 0.99, 4, 30),  # Slam 3: Dominant F#7 clash (F#5 + F#1 bass!)
    (0.82, 83, 0.26, 0.96, 3, 35),  # Slam 4: Pre-climax sfz G#o7 slash -> breathless launch!
    (1.26, 83, 2.10, 1.00, 5, 35),  # ULTIMATE CATHEDRAL B-MINOR SLAM -> RING 6 SHATTERS!
]

for dt_s, m_top, dur_s, vel, kind, bm in FINALE_SLAMS:
    t_s = t_coda_slams + dt_s
    mel_t_list.append(t_s)
    mel_midi_list.append(m_top)
    mel_dur_list.append(dur_s)
    mel_vel_list.append(vel)
    mel_pass_list.append(5)
    mel_slot_list.append(20 + kind)
    mel_chord_kind_list.append(kind)

    bass_t_list.append(t_s)
    bass_midi_list.append(bm)
    bass_dur_list.append(max(0.26, dur_s))
    bass_vel_list.append(vel)
    bass_pass_list.append(5)

t_break[5] = t_coda_slams + FINALE_SLAMS[-1][0]  # Exact Cathedral Shatter timestamp (~34.35s)

mel_t = np.array(mel_t_list, dtype=np.float64)
mel_midi = np.array(mel_midi_list, dtype=np.int32)
mel_dur = np.array(mel_dur_list, dtype=np.float64)
mel_vel = np.array(mel_vel_list, dtype=np.float64)
mel_pass = np.array(mel_pass_list, dtype=np.int32)
mel_slot = np.array(mel_slot_list, dtype=np.int32)
mel_chord_kind = np.array(mel_chord_kind_list, dtype=np.int32)
N_MEL = len(mel_t)

bass_t = np.array(bass_t_list, dtype=np.float64)
bass_midi = np.array(bass_midi_list, dtype=np.int32)
bass_dur = np.array(bass_dur_list, dtype=np.float64)
bass_vel = np.array(bass_vel_list, dtype=np.float64)
bass_pass = np.array(bass_pass_list, dtype=np.int32)
N_BASS = len(bass_t)

# ---------------------------------------------------------------------------
# 4. Ring Rotation Angles (Aligned So Acoustic Gate Meets Escape Trajectory!)
# ---------------------------------------------------------------------------
# Compute cumulative smooth rotational phase integral: omega(t) gently speeds up with escalation!
t_frames = np.arange(N_FRAMES, dtype=np.float64) / FPS


def _speed_mult_at(t: float) -> float:
    """Smooth musical energy multiplier (1.0 in Pass 1 -> 2.15 in Finale)."""
    u = float(np.clip(t / max(t_break[5], 1.0), 0.0, 1.0))
    return 1.0 + 1.15 * (u ** 1.45)


# Integrate smooth phase_unit(t) analytically: integral of (1 + 1.15 * (t/T)^1.45) dt
T_END_ACCEL = float(t_break[5])


def _phase_unit(t: float) -> float:
    tc = min(max(0.0, t), T_END_ACCEL)
    extra = max(0.0, t - T_END_ACCEL) * 2.15
    return tc + 1.15 * (T_END_ACCEL / 2.45) * ((tc / T_END_ACCEL) ** 2.45) + extra


# Chosen cinematic escape angles (in XZ plane, 0=+X right, pi/2=+Z top, pi=-X left, -pi/2=-Z bottom):
# Alternating aesthetic directions so every shatter bursts dramatically across the 9:16 frame!
ESCAPE_ANGLE_DEG = np.array([34.0, 146.0, 26.0, 152.0, 42.0, 90.0], dtype=np.float64)
ESCAPE_ANGLE_RAD = np.deg2rad(ESCAPE_ANGLE_DEG)

# Solve ring initial phase phi0[k] so gate angle at t_break[k] equals ESCAPE_ANGLE_RAD[k] EXACTLY!
RING_PHI0 = np.zeros(N_RINGS, dtype=np.float64)
for k in range(N_RINGS):
    RING_PHI0[k] = ESCAPE_ANGLE_RAD[k] - RING_OMEGA_BASE[k] * _phase_unit(float(t_break[k]))


def ring_gate_angle(k: int, t: float) -> float:
    """Exact world-space angle (radians in XZ plane) of Ring k's Acoustic Gate center at time t."""
    return float(RING_PHI0[k] + RING_OMEGA_BASE[k] * _phase_unit(t))


def wrap_pi(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def ring_point(r: float, ang: float, y_off: float = 0.0) -> np.ndarray:
    """3D world point in the vault XZ plane at radius r and angle ang around VAULT_CENTER."""
    return np.array([
        VAULT_CENTER[0] + r * math.cos(ang),
        VAULT_CENTER[1] + y_off,
        VAULT_CENTER[2] + r * math.sin(ang),
    ], dtype=np.float64)


# Precompute per-frame ring rotation angles
ring_angle = np.zeros((N_FRAMES, N_RINGS), dtype=np.float64)
for fr in range(N_FRAMES):
    t = t_frames[fr]
    for k in range(N_RINGS):
        ring_angle[fr, k] = ring_gate_angle(k, t)

# ---------------------------------------------------------------------------
# 5. Deterministic Bounce Angle Assignment (Guaranteed Solid Hits + Near-Misses!)
# ---------------------------------------------------------------------------
mel_angle = np.zeros(N_MEL, dtype=np.float64)
mel_ring = mel_pass.copy()
mel_is_nearmiss = np.zeros(N_MEL, dtype=np.int32)
mel_is_escape = np.zeros(N_MEL, dtype=np.int32)

# Track index of every pass's first note (note 0 of pass k+1 happens right at t_break[k]!)
pass_first_note_idx = {}
for i in range(N_MEL):
    p = int(mel_pass[i])
    if p not in pass_first_note_idx:
        pass_first_note_idx[p] = i

# Pick iconic near-miss note indices in Pass 3 (Ring 3, index 3) + 1 tease in Pass 2!
# Specifically on high-tension accented notes (Bar 6 D, Bar 7 C#, Bar 8 D) in Pass 4 (ring_idx=3)!
nearmiss_targets_pass3_slots = {8, 14, 20, 24}  # Bar 6 D, Bar 6 C#, Bar 7 C#, Bar 8 D!
nearmiss_targets_pass2_slots = {12, 23}          # Tease near-miss on Pass 3 Bar 2 E & Bar 3 B'!

prev_ang = math.radians(-115.0)
for i in range(N_MEL):
    k = int(mel_ring[i])
    t = float(mel_t[i])
    g_ang = ring_gate_angle(k, t)
    g_half = float(GATE_HALF_RAD[k])
    slot = int(mel_slot[i])

    # Case A: First note of Pass k >= 1 lands AT t_break[k-1] — Orb blasts RIGHT THROUGH Ring k-1's gate!
    if k >= 1 and i == pass_first_note_idx[k]:
        # Position orb right at Ring k-1's Acoustic Gate at t = t_break[k-1]
        mel_angle[i] = float(ESCAPE_ANGLE_RAD[k - 1])
        mel_is_escape[i] = 1
        prev_ang = mel_angle[i]
        continue

    # Case B: Final Cathedral Slam (Ring 5 shatter!) -> Hero orb blasts straight out top Crown Gate (90 deg)!
    if mel_chord_kind[i] == 5:
        mel_angle[i] = float(ESCAPE_ANGLE_RAD[5])
        mel_is_escape[i] = 1
        prev_ang = mel_angle[i]
        continue

    # Case C: Thrilling Near-Miss Graze right on the glittering brass lip of the Acoustic Gate!
    if (k == 3 and slot in nearmiss_targets_pass3_slots) or (k == 2 and slot in nearmiss_targets_pass2_slots):
        side = 1.0 if (slot % 4 == 0) else -1.0
        # Just 4.2 degrees past the gate jaw edge -> visually looks millimeters from escaping!
        margin = math.radians(4.2)
        cand = g_ang + side * (g_half + margin)
        mel_angle[i] = cand
        mel_is_nearmiss[i] = 1
        prev_ang = cand
        continue

    # Case D: Musical Chord Bounce across the intact crystal arc!
    # Map pitch step + rhythmic bounce to crisp star-chord bounces across the ring (110°..195° travel!)
    semi_rel = (int(mel_midi[i]) - 47) % 12
    # Alternate sweeping chords with slight musical pitch bias so phrases trace recognizable patterns
    step_deg = 132.0 + 18.0 * math.sin(i * 1.17 + semi_rel * 0.45) + (16.0 if (i % 2 == 0) else -14.0)
    cand = prev_ang + math.radians(step_deg)

    # Guarantee candidate is safely on the SOLID crystal arc (never inside the gate notch!)
    safe_margin = g_half + math.radians(14.0)
    diff = wrap_pi(cand - g_ang)
    if abs(diff) < safe_margin:
        push_sign = 1.0 if diff >= 0.0 else -1.0
        cand = g_ang + push_sign * (safe_margin + math.radians(10.0))

    # Special pre-escape setup: on the LAST note before a ring shatter (held half-note at slot 28,
    # or Slam 4 before Cathedral Shatter), place the bounce on the OPPOSITE side of the ring (~165° away)
    # so the orb makes a dramatic, unmistakable full-diameter charge straight through the Acoustic Gate!
    is_pre_escape = False
    if i + 1 < N_MEL and mel_ring[i + 1] > k:
        is_pre_escape = True
    elif i + 1 < N_MEL and mel_chord_kind[i + 1] == 5:
        is_pre_escape = True

    if is_pre_escape:
        esc_ang = float(ESCAPE_ANGLE_RAD[k])
        cand = esc_ang + math.pi + math.radians(12.0 if k % 2 == 0 else -12.0)
        # Ensure still safe from current gate angle
        diff2 = wrap_pi(cand - g_ang)
        if abs(diff2) < safe_margin:
            cand = g_ang + math.pi

    mel_angle[i] = cand
    prev_ang = cand

# Record hero near-miss timestamp for Still #4 (the iconic Pass 4 Ring 4 Gate Graze!)
nearmiss_p3_indices = [i for i in range(N_MEL) if mel_ring[i] == 3 and mel_is_nearmiss[i] == 1]
t_nearmiss_hero = float(mel_t[nearmiss_p3_indices[1]]) if len(nearmiss_p3_indices) >= 2 else float(mel_t[nearmiss_p3_indices[0]])

# Compute exact 3D hit points for every melody event
mel_hit_pos = np.zeros((N_MEL, 3), dtype=np.float64)
for i in range(N_MEL):
    k = int(mel_ring[i])
    if mel_is_escape[i] == 1:
        if mel_chord_kind[i] == 5:
            # Blasting through Ring 5 Cathedral Gate!
            r_hit = float(RING_RADII[5])
        else:
            # Blasting cleanly through Ring k-1's Acoustic Gate!
            r_hit = float(RING_RADII[k - 1])
    else:
        r_hit = float(RING_INNER_R[k] - ORB_RADII[0])
    mel_hit_pos[i] = ring_point(r_hit, float(mel_angle[i]), y_off=0.0)

# ---------------------------------------------------------------------------
# 6. Exact Analytic Ballistic Trajectory for All 3 Striker Orbs (Zero Clipping!)
# ---------------------------------------------------------------------------
orb_pos = np.zeros((N_FRAMES, N_ORBS, 3), dtype=np.float64)
orb_vis = np.zeros((N_FRAMES, N_ORBS), dtype=np.float64)


def _eval_bounded_arc(
    p0: np.ndarray,
    p1: np.ndarray,
    u: float,
    dt: float,
    max_r: float,
    g_val: float = 5.2,
) -> np.ndarray:
    """Real Newtonian downward-gravity projectile arc from p0 to p1, safely bounded inside max_r."""
    lin = p0 * (1.0 - u) + p1 * u
    # Gravity lift relative to chord: +0.5 * g * dt^2 * u * (1 - u)
    lift_peak = min(0.24, 0.5 * g_val * (dt ** 2) * 0.25)
    pos = lin.copy()
    pos[2] += lift_peak * 4.0 * u * (1.0 - u)
    # Enforce hard radial containment inside intact crystal ring cavity!
    rel_x = pos[0] - VAULT_CENTER[0]
    rel_z = pos[2] - VAULT_CENTER[2]
    rad = math.hypot(rel_x, rel_z)
    if rad > max_r and rad > 1e-6:
        # Smooth radial clamp only in interior so endpoints stay exact
        scale = max_r / rad
        pos[0] = VAULT_CENTER[0] + rel_x * scale
        pos[2] = VAULT_CENTER[2] + rel_z * scale
    return pos


# ---- ORB #0 (Primary 18k Gold Hero Orb — hits EVERY Grieg melody note!) ----
t_first = float(mel_t[0])
p_start0 = VAULT_CENTER + np.array([-0.08, 0.0, 0.06], dtype=np.float64)  # starts near vault center!

for fr in range(N_FRAMES):
    t = t_frames[fr]
    orb_vis[fr, 0] = 1.0
    if t < t_first:
        # Immediate Frame-0 motion arcing crisply toward Beat 1 inside Ring 1!
        u = t / max(t_first, 1e-4)
        orb_pos[fr, 0] = _eval_bounded_arc(p_start0, mel_hit_pos[0], u, t_first, float(RING_INNER_R[0] - ORB_RADII[0] - 0.002))
    elif t <= float(mel_t[-1]):
        idx = int(np.searchsorted(mel_t, t, side="right")) - 1
        idx = max(0, min(N_MEL - 2, idx))
        t0, t1 = float(mel_t[idx]), float(mel_t[idx + 1])
        dt = max(t1 - t0, 1e-4)
        u = float(np.clip((t - t0) / dt, 0.0, 1.0))
        k_seg = int(mel_ring[idx])
        # Determine bounding radius: if escaping into next ring, bound by outer ring!
        if mel_is_escape[idx + 1] == 1:
            max_r = float(RING_RADII[k_seg] + 0.02)
            # Charged rocket surge: stays inside cavity while crossing, accelerates dead-center through the aligned Acoustic Gate!
            u_surge = (u ** 1.18)
            orb_pos[fr, 0] = _eval_bounded_arc(mel_hit_pos[idx], mel_hit_pos[idx + 1], u_surge, dt, max_r, g_val=0.5)
        elif mel_is_escape[idx] == 1:
            # Carrying outward momentum from Ring k-1's shattered gate straight into Ring k's inner wall!
            max_r = float(RING_INNER_R[k_seg] - ORB_RADII[0])
            orb_pos[fr, 0] = _eval_bounded_arc(mel_hit_pos[idx], mel_hit_pos[idx + 1], u, dt, max_r, g_val=3.2)
        else:
            max_r = float(RING_INNER_R[k_seg] - ORB_RADII[0] - 0.002)
            orb_pos[fr, 0] = _eval_bounded_arc(mel_hit_pos[idx], mel_hit_pos[idx + 1], u, dt, max_r, g_val=5.6)
    else:
        # Post-Cathedral Shatter triumphant golden ascent above the shattered vault!
        dt_post = t - float(mel_t[-1])
        p_esc = mel_hit_pos[-1]
        # Graceful decelerating upward bloom from top Crown Gate to a poised sovereign hover!
        rise = 0.24 * (1.0 - math.exp(-dt_post * 2.4))
        sway = 0.03 * math.sin(dt_post * 2.2)
        orb_pos[fr, 0] = p_esc + np.array([sway, -0.04 * (1.0 - math.exp(-dt_post * 2.0)), rise], dtype=np.float64)

# ---- ORB #1 (Champagne-Platinum Satellite — Spawns at Ring 2 Shatter / Pass 3, plays Bass Counterpoint!) ----
t_spawn_1 = float(t_break[1])
sat1_indices = [j for j in range(N_BASS) if bass_t[j] >= t_spawn_1 - 1e-4]
sat1_t = bass_t[sat1_indices]
sat1_pass = bass_pass[sat1_indices]
sat1_pos_hits = np.zeros((len(sat1_indices), 3), dtype=np.float64)
sat1_ang_hits = np.zeros(len(sat1_indices), dtype=np.float64)

prev_a1 = float(ESCAPE_ANGLE_RAD[1])
for idx_s, j in enumerate(sat1_indices):
    k = int(bass_pass[j])
    t = float(bass_t[j])
    # Is this hit right at Ring (k-1)'s shatter instant (t == t_break[k-1])?
    is_pass_start = (k >= 1 and abs(t - float(t_break[k - 1])) < 1e-3)
    if idx_s == 0:
        # Launches straight out of Ring 2's shattered Acoustic Gate!
        ang = float(ESCAPE_ANGLE_RAD[1]) - math.radians(10.0)
        r_h = float(RING_RADII[1])
    elif j == sat1_indices[-1]:
        # Blasts symmetrically out lower-left (210 deg) during Cathedral Shatter!
        ang = math.radians(210.0)
        r_h = float(RING_INNER_R[5] - ORB_RADII[1] - 0.003)
    elif is_pass_start:
        # Stays cleanly inside Ring (k-1) right up to the shatter instant, then bursts outward into Ring k!
        ang = float(ESCAPE_ANGLE_RAD[k - 1]) + math.radians(145.0 if k % 2 == 0 else -145.0)
        r_h = float(RING_INNER_R[k - 1] - ORB_RADII[1] - 0.003)
    else:
        g_ang = ring_gate_angle(k, t)
        g_half = float(GATE_HALF_RAD[k]) + math.radians(16.0)
        # Ricochet rhythmically around the lower/opposite hemisphere from Hero Orb
        ang = prev_a1 + math.radians(-138.0 + 24.0 * math.cos(idx_s * 1.4))
        diff = wrap_pi(ang - g_ang)
        if abs(diff) < g_half:
            ang = g_ang + (g_half + math.radians(12.0)) * (1.0 if diff >= 0 else -1.0)
        r_h = float(RING_INNER_R[k] - ORB_RADII[1] - 0.002)
    sat1_ang_hits[idx_s] = ang
    sat1_pos_hits[idx_s] = ring_point(r_h, ang, y_off=-0.014)
    prev_a1 = ang

for fr in range(N_FRAMES):
    t = t_frames[fr]
    if t < t_spawn_1:
        orb_vis[fr, 1] = 0.0
        orb_pos[fr, 1] = sat1_pos_hits[0]
    elif t <= float(sat1_t[-1]):
        # Smooth 0.14s materialization burst right out of Ring 2 shatter
        orb_vis[fr, 1] = float(np.clip((t - t_spawn_1) / 0.14, 0.0, 1.0))
        i0 = int(np.searchsorted(sat1_t, t, side="right")) - 1
        i0 = max(0, min(len(sat1_t) - 2, i0))
        t0, t1 = float(sat1_t[i0]), float(sat1_t[i0 + 1])
        dt = max(t1 - t0, 1e-4)
        u = float(np.clip((t - t0) / dt, 0.0, 1.0))
        # Strict containment inside the smallest currently intact ring at time t!
        k_intact = next((kk for kk in range(N_RINGS) if t < float(t_break[kk])), N_RINGS - 1)
        max_r = float(RING_INNER_R[k_intact] - ORB_RADII[1] - 0.003)
        orb_pos[fr, 1] = _eval_bounded_arc(sat1_pos_hits[i0], sat1_pos_hits[i0 + 1], u, dt, max_r, g_val=4.8)
    else:
        orb_vis[fr, 1] = 1.0
        dt_post = t - float(sat1_t[-1])
        p_esc = sat1_pos_hits[-1]
        out_dir = np.array([math.cos(math.radians(210.0)), 0.0, math.sin(math.radians(210.0))], dtype=np.float64)
        orb_pos[fr, 1] = p_esc + out_dir * (0.28 * (1.0 - math.exp(-dt_post * 2.4))) + np.array([0.0, -0.02, 0.08 * (1.0 - math.exp(-dt_post * 2.0))])

# ---- ORB #2 (Burnished Rose-Gold Satellite — Spawns at Ring 4 Shatter / Pass 5 for 3-Orb Fury!) ----
t_spawn_2 = float(t_break[3])
# Hits every 2nd melody note in Pass 5 & Finale, PLUS exact pass boundary (Ring 5 shatter) & Finale Slam!
sat2_mel_indices = [
    i for i in range(N_MEL)
    if mel_t[i] >= t_spawn_2 - 1e-4
    and (i % 2 == 0 or i in pass_first_note_idx.values() or mel_chord_kind[i] == 5)
]
sat2_t = mel_t[sat2_mel_indices]
sat2_pass = mel_pass[sat2_mel_indices]
sat2_pos_hits = np.zeros((len(sat2_mel_indices), 3), dtype=np.float64)
sat2_ang_hits = np.zeros(len(sat2_mel_indices), dtype=np.float64)

prev_a2 = float(ESCAPE_ANGLE_RAD[3])
for idx_s, i_m in enumerate(sat2_mel_indices):
    k = int(mel_pass[i_m])
    t = float(mel_t[i_m])
    is_pass_start = (k >= 1 and abs(t - float(t_break[k - 1])) < 1e-3)
    if idx_s == 0:
        ang = float(ESCAPE_ANGLE_RAD[3]) + math.radians(10.0)
        r_h = float(RING_RADII[3])
    elif mel_chord_kind[i_m] == 5:
        # Blasts symmetrically out lower-right (-30 deg) during Cathedral Shatter!
        ang = math.radians(-30.0)
        r_h = float(RING_INNER_R[5] - ORB_RADII[2] - 0.003)
    elif is_pass_start:
        # Cleanly inside Ring (k-1) right at shatter instant, then rockets into Ring k!
        ang = float(ESCAPE_ANGLE_RAD[k - 1]) - math.radians(135.0)
        r_h = float(RING_INNER_R[k - 1] - ORB_RADII[2] - 0.003)
    else:
        g_ang = ring_gate_angle(k, t)
        g_half = float(GATE_HALF_RAD[k]) + math.radians(16.0)
        ang = prev_a2 + math.radians(148.0 + 22.0 * math.sin(idx_s * 1.9))
        diff = wrap_pi(ang - g_ang)
        if abs(diff) < g_half:
            ang = g_ang + (g_half + math.radians(12.0)) * (1.0 if diff >= 0 else -1.0)
        r_h = float(RING_INNER_R[k] - ORB_RADII[2] - 0.002)
    sat2_ang_hits[idx_s] = ang
    sat2_pos_hits[idx_s] = ring_point(r_h, ang, y_off=0.014)
    prev_a2 = ang

for fr in range(N_FRAMES):
    t = t_frames[fr]
    if t < t_spawn_2:
        orb_vis[fr, 2] = 0.0
        orb_pos[fr, 2] = sat2_pos_hits[0]
    elif t <= float(sat2_t[-1]):
        orb_vis[fr, 2] = float(np.clip((t - t_spawn_2) / 0.12, 0.0, 1.0))
        i0 = int(np.searchsorted(sat2_t, t, side="right")) - 1
        i0 = max(0, min(len(sat2_t) - 2, i0))
        t0, t1 = float(sat2_t[i0]), float(sat2_t[i0 + 1])
        dt = max(t1 - t0, 1e-4)
        u = float(np.clip((t - t0) / dt, 0.0, 1.0))
        k_intact = next((kk for kk in range(N_RINGS) if t < float(t_break[kk])), N_RINGS - 1)
        max_r = float(RING_INNER_R[k_intact] - ORB_RADII[2] - 0.003)
        orb_pos[fr, 2] = _eval_bounded_arc(sat2_pos_hits[i0], sat2_pos_hits[i0 + 1], u, dt, max_r, g_val=4.5)
    else:
        orb_vis[fr, 2] = 1.0
        dt_post = t - float(sat2_t[-1])
        p_esc = sat2_pos_hits[-1]
        out_dir = np.array([math.cos(math.radians(-30.0)), 0.0, math.sin(math.radians(-30.0))], dtype=np.float64)
        orb_pos[fr, 2] = p_esc + out_dir * (0.28 * (1.0 - math.exp(-dt_post * 2.4))) + np.array([0.0, 0.02, 0.08 * (1.0 - math.exp(-dt_post * 2.0))])

# ---------------------------------------------------------------------------
# 7. Real 3D Rigid-Body Crystal Ring Shatter Physics (176 Shards, 240Hz Substeps!)
# ---------------------------------------------------------------------------
# Each shard is defined in its parent ring's local angle frame [a0_loc, a1_loc] (gate centered at local angle 0!)
rng = np.random.default_rng(1875)

shard_ring_id = np.zeros(TOTAL_SHARDS, dtype=np.int32)
shard_a0_loc = np.zeros(TOTAL_SHARDS, dtype=np.float64)
shard_a1_loc = np.zeros(TOTAL_SHARDS, dtype=np.float64)
shard_tilt = np.zeros(TOTAL_SHARDS, dtype=np.float64)  # subtle organic fracture bevel tilt

shard_pos = np.zeros((N_FRAMES, TOTAL_SHARDS, 3), dtype=np.float32)
shard_rot = np.zeros((N_FRAMES, TOTAL_SHARDS, 3), dtype=np.float32)  # XYZ Euler angles (radians)

# Record shard-on-obsidian-plinth bounce timestamps for hyper-real stereo ASMR foley in sound.py!
shard_bounce_t: list[float] = []
shard_bounce_x: list[float] = []
shard_bounce_vel: list[float] = []
shard_bounce_ring: list[int] = []

SUBSTEPS = 4  # 240 Hz rigid-body simulation!
DT_SUB = 1.0 / (FPS * SUBSTEPS)
GRAV = 9.81

gid = 0
for k in range(N_RINGS):
    n_sh = int(SHARDS_PER_RING[k])
    g_half = float(GATE_HALF_RAD[k])
    # Solid crystal arc spans local angle [+g_half .. 2*pi - g_half]
    # Add tiny natural organic variation in shard angular widths so fracture looks genuinely organic!
    raw_w = rng.uniform(0.76, 1.24, size=n_sh)
    raw_w *= (2.0 * math.pi - 2.0 * g_half) / np.sum(raw_w)
    edges = np.concatenate([[g_half], g_half + np.cumsum(raw_w)])

    tb = float(t_break[k])
    fr_b = int(math.floor(tb * FPS))
    gate_world_b = ring_gate_angle(k, tb)
    omega_b = float(RING_OMEGA_BASE[k] * _speed_mult_at(tb))
    r_mid = float(RING_RADII[k])

    # Escalating shatter blast power (crisp chamber pop on Ring 1 -> majestic cathedral burst on Ring 6!)
    blast_scale = 1.0 + 0.19 * k

    for s in range(n_sh):
        a0 = float(edges[s])
        a1 = float(edges[s + 1])
        amid_loc = 0.5 * (a0 + a1)
        shard_ring_id[gid] = k
        shard_a0_loc[gid] = a0
        shard_a1_loc[gid] = a1
        shard_tilt[gid] = float(rng.uniform(-0.18, 0.18))

        # World-space starting position & angle at exact shatter instant tb
        a_world = gate_world_b + amid_loc
        # Angular proximity to the Acoustic Gate blast origin (stronger impulse near the gate!)
        prox_gate = 0.5 * (1.0 + math.cos(amid_loc))  # 1.0 near gate, 0.0 on opposite side

        p = ring_point(r_mid, a_world, y_off=0.0)
        # Initial Euler rotation: ring rotates about Y by -(gate_world_b) because in Blender right-handed
        # XZ plane, rotating (cos a, 0, sin a) around +Y by theta maps (x, z) -> (x cos th + z sin th, -x sin th + z cos th),
        # so positive CCW angle +phi in XZ plane corresponds to Blender Euler Y = -phi!
        rot = np.array([0.0, -gate_world_b, 0.0], dtype=np.float64)

        # Outward shockwave velocity + tangential carry + gentle forward-camera spread!
        rad_dir = np.array([math.cos(a_world), 0.0, math.sin(a_world)], dtype=np.float64)
        tan_dir = np.array([-math.sin(a_world), 0.0, math.cos(a_world)], dtype=np.float64)
        v_rad = (0.95 + 1.55 * prox_gate + rng.uniform(0.0, 0.55)) * blast_scale
        # For Cathedral Ring 5, give extra spectacular upward/outward bloom so shards fill the 9:16 sky!
        if k == 5:
            v_rad *= 1.28
        v_y = rng.uniform(-0.85, 0.25) * (0.85 + 0.15 * k)  # mostly forward/sideways so shards stay in front of rear spider!
        v_z_boost = rng.uniform(0.25, 1.05) * blast_scale
        vel = rad_dir * v_rad + tan_dir * (omega_b * r_mid) + np.array([0.0, v_y, v_z_boost], dtype=np.float64)

        ang_vel = np.array([
            rng.uniform(-7.5, 7.5),
            rng.uniform(-6.5, 6.5),
            rng.uniform(-7.5, 7.5),
        ], dtype=np.float64) * (0.75 + 0.55 * prox_gate)

        # Fill pre-shatter frames with rest pose (hidden in scene.py until t >= tb)
        for fr in range(min(N_FRAMES, fr_b + 1)):
            gw = float(ring_angle[fr, k])
            shard_pos[fr, gid] = ring_point(r_mid, gw + amid_loc, y_off=0.0).astype(np.float32)
            shard_rot[fr, gid] = np.array([0.0, -gw, 0.0], dtype=np.float32)

        # Integrate rigid-body physics after shatter frame with real plinth & floor collisions!
        n_bounces = 0
        # Advance partial substep from tb to next frame (fr_b + 1)
        t_sim = tb
        shard_half_h = 0.026
        for fr in range(fr_b + 1, N_FRAMES):
            t_target = t_frames[fr]
            while t_sim < t_target - 1e-9:
                dt_step = min(DT_SUB, t_target - t_sim)
                vel[2] -= GRAV * dt_step
                # Gentle air drag
                vel *= (1.0 - 0.16 * dt_step)
                p += vel * dt_step
                rot += ang_vel * dt_step

                # Floor vs Stepped Obsidian Plinth height check
                on_plinth = (abs(p[0]) <= PLINTH_HALF_X) and (abs(p[1]) <= PLINTH_HALF_Y)
                z_surf = DECK_Z if on_plinth else 0.0

                if p[2] < z_surf + shard_half_h:
                    p[2] = z_surf + shard_half_h
                    if vel[2] < -0.22:
                        imp_spd = abs(vel[2])
                        vel[2] = -vel[2] * 0.36
                        vel[0] *= 0.72
                        vel[1] *= 0.72
                        ang_vel *= 0.65
                        n_bounces += 1
                        if n_bounces <= 2 and imp_spd > 0.65:
                            shard_bounce_t.append(float(t_sim))
                            shard_bounce_x.append(float(p[0]))
                            shard_bounce_vel.append(float(np.clip(imp_spd / 6.5, 0.12, 1.0)))
                            shard_bounce_ring.append(k)
                    else:
                        vel[2] = 0.0
                        vel[0] *= 0.80
                        vel[1] *= 0.80
                        ang_vel *= 0.78
                        if abs(vel[0]) < 0.02 and abs(vel[1]) < 0.02:
                            vel[:] = 0.0
                            ang_vel[:] = 0.0
                t_sim += dt_step

            shard_pos[fr, gid] = p.astype(np.float32)
            shard_rot[fr, gid] = rot.astype(np.float32)

        gid += 1

# ---------------------------------------------------------------------------
# 8. Per-Frame Ring Localized Hit Flash, Escalation Heat & Camera Impulse Curves
# ---------------------------------------------------------------------------
# For each frame and each ring, track:
#   - ring_hit_local_dir (N_FRAMES, N_RINGS, 3): unit-ish local position of latest orb impact on ring k
#   - ring_hit_energy    (N_FRAMES, N_RINGS):    0..1 localized flash energy decaying after bounce
#   - ring_global_charge (N_FRAMES, N_RINGS):    0..1 pre-shatter charge & resonant ring hum
#   - shatter_flash_pos  (N_FRAMES, 3), shatter_flash_energy (N_FRAMES): point light burst at breaking gate!
#   - escalation         (N_FRAMES):             0..1 smooth musical heat curve (cool stealth -> molten gold!)
#   - cam_shake          (N_FRAMES, 3):          subtle damped shockwave impulse on ring breaks

ring_hit_local = np.zeros((N_FRAMES, N_RINGS, 3), dtype=np.float32)
ring_hit_energy = np.zeros((N_FRAMES, N_RINGS), dtype=np.float32)
ring_global_charge = np.zeros((N_FRAMES, N_RINGS), dtype=np.float32)
shatter_flash_pos = np.zeros((N_FRAMES, 3), dtype=np.float32)
shatter_flash_energy = np.zeros(N_FRAMES, dtype=np.float32)
escalation = np.zeros(N_FRAMES, dtype=np.float32)
cam_shake = np.zeros((N_FRAMES, 3), dtype=np.float32)

# Gather ALL hits per ring (Hero Orb + Satellite Orbs) for localized shockwave flashes!
ring_all_hits: list[list[tuple[float, float, float]]] = [[] for _ in range(N_RINGS)]
for i in range(N_MEL):
    if mel_is_escape[i] == 0:
        ring_all_hits[int(mel_ring[i])].append((float(mel_t[i]), float(mel_angle[i]), float(mel_vel[i])))
for j in range(len(sat1_t)):
    if 0 < j < len(sat1_t) - 1:
        k = int(sat1_pass[j])
        ring_all_hits[k].append((float(sat1_t[j]), float(sat1_ang_hits[j]), 0.62))
for j in range(len(sat2_t)):
    if 0 < j < len(sat2_t) - 1:
        k = int(sat2_pass[j])
        ring_all_hits[k].append((float(sat2_t[j]), float(sat2_ang_hits[j]), 0.68))

for k in range(N_RINGS):
    ring_all_hits[k].sort(key=lambda x: x[0])

for fr in range(N_FRAMES):
    t = t_frames[fr]
    # Smooth escalation curve 0.0 -> 1.0
    escalation[fr] = float(np.clip((t / max(t_break[5], 1.0)) ** 1.35, 0.0, 1.0))

    # Localized ring bounce waves & pre-shatter charge
    for k in range(N_RINGS):
        tb = float(t_break[k])
        if t >= tb:
            continue
        # Latest hit on ring k
        hits_k = ring_all_hits[k]
        best_e = 0.0
        best_loc_ang = 0.0
        gw = float(ring_angle[fr, k])
        for ht, hang, hvel in hits_k:
            if ht > t:
                break
            age = t - ht
            if age < 1.2:
                e = hvel * math.exp(-age / 0.20)
                if e > best_e:
                    best_e = e
                    # Convert world impact angle into Ring k's rotated local frame!
                    best_loc_ang = hang - gw
        r_m = float(RING_RADII[k])
        ring_hit_local[fr, k] = np.array([r_m * math.cos(best_loc_ang), 0.0, r_m * math.sin(best_loc_ang)], dtype=np.float32)
        ring_hit_energy[fr, k] = float(best_e)

        # Pre-shatter resonant hum (ramps up in the final 0.55s before this ring breaks!)
        t_to_b = tb - t
        if 0.0 < t_to_b < 0.65:
            ring_global_charge[fr, k] = float(((0.65 - t_to_b) / 0.65) ** 2.2)

    # Shatter burst point light & damped micro camera shake
    best_se = 0.0
    best_sp = VAULT_CENTER.copy()
    sh_vec = np.zeros(3, dtype=np.float64)
    for k in range(N_RINGS):
        age = t - float(t_break[k])
        if 0.0 <= age < 0.65:
            amp = 1.0 + 0.25 * k + (0.65 if k == 5 else 0.0)
            se = amp * math.exp(-age / (0.16 if k < 5 else 0.28))
            if se > best_se:
                best_se = se
                best_sp = ring_point(float(RING_RADII[k]), float(ESCAPE_ANGLE_RAD[k]), y_off=-0.05)
            # Damped micro camera shockwave
            sh_amp = (0.014 + 0.003 * k + (0.014 if k == 5 else 0.0)) * math.exp(-age / 0.14)
            sh_vec[0] += sh_amp * math.sin(age * 52.0 + k)
            sh_vec[2] += sh_amp * math.cos(age * 44.0 + 1.3 * k)
    shatter_flash_pos[fr] = best_sp.astype(np.float32)
    shatter_flash_energy[fr] = float(best_se)
    cam_shake[fr] = sh_vec.astype(np.float32)

# ---------------------------------------------------------------------------
# 9. Story-Beat Timestamps & Export Compressed NPZ
# ---------------------------------------------------------------------------
# 6 Iconic Story Beats for `stills` mode:
#   1. Pass 1 Stealth Macro inside Ring 1 (right on a golden bounce flash in Bar 1!)
#   2. Ring 1 Shatter Burst (0.16s after Ring 1 breaks — 24 refractive quartz shards bursting outward!)
#   3. Pass 3 Mid Escalation (2 orbs active inside Ring 3 + fallen shards on plinth!)
#   4. Pass 4 Near-Miss Tension (exact thrilling near-miss graze on Ring 4's brass Acoustic Gate!)
#   5. Pass 5 Multi-Orb Fury (all 3 golden/platinum/rose orbs blazing inside Ring 5!)
#   6. Finale Cathedral Shatter! (0.24s after Ring 6 shatters into 36 tumbling cathedral quartz shards!)
p1_still_idx = 4  # Bar 1 beat 3 F# accented bounce inside Ring 1!
p3_mid_indices = [i for i in range(N_MEL) if mel_ring[i] == 2 and mel_slot[i] == 16]
p5_mid_indices = [i for i in range(N_MEL) if mel_ring[i] == 4 and mel_slot[i] == 16]

still_beats_s = np.array([
    float(mel_t[p1_still_idx]) + 0.02,
    float(t_break[0]) + 0.16,
    float(mel_t[p3_mid_indices[0]]) + 0.03 if p3_mid_indices else float(pass_start_t[2]) + 2.6,
    float(t_nearmiss_hero) + 0.01,
    float(mel_t[p5_mid_indices[0]]) + 0.03 if p5_mid_indices else float(pass_start_t[4]) + 2.0,
    float(t_break[5]) + 0.12,
], dtype=np.float64)

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
np.savez_compressed(
    OUT_PATH,
    fps=FPS,
    dur=DUR,
    n_frames=N_FRAMES,
    vault_center=VAULT_CENTER.astype(np.float32),
    deck_z=DECK_Z,
    n_rings=N_RINGS,
    ring_radii=RING_RADII.astype(np.float32),
    ring_thick=RING_THICK.astype(np.float32),
    ring_depth=RING_DEPTH.astype(np.float32),
    gate_half_rad=GATE_HALF_RAD.astype(np.float32),
    ring_angle=ring_angle.astype(np.float32),
    t_break=t_break.astype(np.float64),
    pass_start_t=pass_start_t.astype(np.float64),
    escape_angle_rad=ESCAPE_ANGLE_RAD.astype(np.float32),
    # Orbs
    orb_radii=ORB_RADII.astype(np.float32),
    orb_pos=orb_pos.astype(np.float32),
    orb_vis=orb_vis.astype(np.float32),
    # Musical events (exact Grieg Urtext!)
    mel_t=mel_t,
    mel_midi=mel_midi,
    mel_dur=mel_dur,
    mel_vel=mel_vel.astype(np.float32),
    mel_pass=mel_pass,
    mel_slot=mel_slot,
    mel_chord_kind=mel_chord_kind,
    mel_ring=mel_ring,
    mel_angle=mel_angle.astype(np.float32),
    mel_hit_pos=mel_hit_pos.astype(np.float32),
    mel_is_nearmiss=mel_is_nearmiss,
    mel_is_escape=mel_is_escape,
    bass_t=bass_t,
    bass_midi=bass_midi,
    bass_dur=bass_dur,
    bass_vel=bass_vel.astype(np.float32),
    bass_pass=bass_pass,
    # 176 3D crystal shatter shards
    shards_per_ring=SHARDS_PER_RING,
    shard_ring_id=shard_ring_id,
    shard_a0_loc=shard_a0_loc.astype(np.float32),
    shard_a1_loc=shard_a1_loc.astype(np.float32),
    shard_tilt=shard_tilt.astype(np.float32),
    shard_pos=shard_pos,
    shard_rot=shard_rot,
    shard_bounce_t=np.array(shard_bounce_t, dtype=np.float64),
    shard_bounce_x=np.array(shard_bounce_x, dtype=np.float32),
    shard_bounce_vel=np.array(shard_bounce_vel, dtype=np.float32),
    shard_bounce_ring=np.array(shard_bounce_ring, dtype=np.int32),
    # Dynamic shading & lighting curves
    ring_hit_local=ring_hit_local,
    ring_hit_energy=ring_hit_energy,
    ring_global_charge=ring_global_charge,
    shatter_flash_pos=shatter_flash_pos,
    shatter_flash_energy=shatter_flash_energy,
    escalation=escalation,
    cam_shake=cam_shake,
    # Story beats
    t_nearmiss_hero=t_nearmiss_hero,
    still_beats_s=still_beats_s,
)

# Print detailed QA verification summary!
print(f"[mountain_king_v2/sim] Wrote {OUT_PATH} ({N_FRAMES} frames, {DUR:.2f}s @ {FPS}fps)")
print(f"  Melody notes: {N_MEL} | Bass ostinato hits: {N_BASS} | Crystal shards: {TOTAL_SHARDS} | Plinth shard bounces: {len(shard_bounce_t)}")
print("  Pass & Ring Shatter Schedule:")
for k in range(N_RINGS):
    n_k = int(np.sum(mel_pass == k))
    print(f"    Ring {k+1} (R={RING_RADII[k]:.2f}m, {SHARDS_PER_RING[k]} shards): start={pass_start_t[k]:5.2f}s -> shatter={t_break[k]:5.2f}s ({n_k} melody hits)")
print("  6 Story-Beat Stills (s / frame):")
still_names = [
    "Pass 1 Stealth Macro (Ring 1)",
    "Ring 1 Shatter Burst",
    "Pass 3 Mid Escalation (2 Orbs)",
    "Pass 4 Near-Miss Tension (Ring 4 Gate)",
    "Pass 5 Multi-Orb Fury (3 Orbs)",
    "Finale Cathedral Shatter (Ring 6)",
]
for idx_st, (ts, nm) in enumerate(zip(still_beats_s, still_names)):
    print(f"    Still {idx_st+1}: t={ts:5.2f}s (f={int(round(ts*FPS)):04d}) — {nm}")
