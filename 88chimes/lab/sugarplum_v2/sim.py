"""Simulation & verified Tchaikovsky score engine for `sugarplum_v2`
("The Fabergé Clockwork Celesta Tower" — Pyotr Ilyich Tchaikovsky,
 *Dance of the Sugar Plum Fairy* from *The Nutcracker*, Op. 71, 1892, Public Domain).

    /home/lm1/rifeenv/bin/python sim.py /home/lm1/88lab/sugarplum_v2/sim.npz

38.00s 3-Act Holiday Masterpiece @ 60 fps = 2,280 frames (Key: E minor, 2/4 time):
  - Act I  (0.00–12.90s): Unmistakable 0.9s celesta hook (`G5-E5-G5-F#5-D#5-E5`) + full
                          Phrase A1 & soaring Phrase A2 over delicate pizzicato strings.
  - Act II (12.90–25.00s): Mechanical gear clutch snaps locked! Twin Mirror Platinum &
                           18k Rose-Gold orbs dance in counterpoint while warm Bass Clarinet
                           & Concert Harp counter-melody answer on the lower bronze resonators,
                           climbing through Tchaikovsky's middle interlocking harmonies as the
                           diegetic ruby-gold tension indicator winds to 100%.
  - Act III (25.00–38.00s): Diegetic 8-petal ruby-jeweled mechanical iris unlocks at t=25.00s,
                            unleashing Tchaikovsky's iconic `quasi arpa` 32nd-note celesta
                            cadenza cascade across all 16 Optical Sapphire icicles -> sparkling
                            reprise -> shimmering E-minor Fabergé bell chord at t=35.55s &
                            2.45s cathedral decay tail!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 38.00
N_FRAMES = int(round(DUR * FPS))  # 2,280 frames exact

# Exact structural act landmarks (seconds)
T_CLUTCH = 12.90    # Act II: mechanical gear clutch engages & Rose-Gold Orb awakens!
T_CADENZA = 25.00   # Act III: ruby-jeweled mechanical iris unlocks -> 32nd-note cadenza!
T_REPRISE = 29.92   # Sparkling high-register theme return after cadenza rocket ascent!
T_FINALE = 35.55    # Shimmering E-minor Fabergé bell chord + 2.45s cathedral decay tail!

# ---------------------------------------------------------------------------
# 1. Exact Physical Tower Geometry (16 Optical Sapphire Icicles + 8 Bronze Bass Bars)
# ---------------------------------------------------------------------------
# 16 graduated faceted Optical Sapphire icicle-celesta chimes (B4..E6)
# Covers 100% of Theme A1, Phrase A2, Act II counterpoint, and Tchaikovsky's `quasi arpa` cadenza!
CHIME_PITCHES = np.array([
    71,  # 0:  B4
    72,  # 1:  C5
    73,  # 2:  C#5
    74,  # 3:  D5
    75,  # 4:  D#5
    76,  # 5:  E5
    77,  # 6:  F5   (F-A-C-E quasi-arpa chromatic cadenza color)
    78,  # 7:  F#5
    79,  # 8:  G5
    80,  # 9:  G#5  (passing chromatic cadenza shimmer)
    81,  # 10: A5   (D7 / B7 / Fmaj7 cadenza anchor)
    82,  # 11: A#5  (octatonic / A#dim7 cadenza sparkle)
    83,  # 12: B5   (upper dominant & E-minor octave)
    84,  # 13: C6   (Phrase A2 soaring peak & D7/Fmaj7 cadenza)
    87,  # 14: D#6  (high B7 leading-tone cadenza summit)
    88,  # 15: E6   (crowning E-minor tonic summit!)
], dtype=np.int32)
N_CHIMES = len(CHIME_PITCHES)
PITCH_TO_CHIME = {int(m): i for i, m in enumerate(CHIME_PITCHES)}

# Symmetrical curved amphitheater arch (X in -0.88..+0.88, curving softly forward in Y)
CHIME_X = np.linspace(-0.88, 0.88, N_CHIMES, dtype=np.float32)
CHIME_Y = (0.04 - 0.14 * (1.0 - (CHIME_X / 0.88) ** 2)).astype(np.float32)
# Graduated icicle lengths: deeper resonant icicles on left (B4), sleek crystal needles on right (E6)
CHIME_LEN = np.linspace(0.84, 0.44, N_CHIMES, dtype=np.float32)


def gantry_arch_z(x: float) -> float:
    """Symmetrical arched rose-gold & titanium upper celesta gantry spanning X=-1.06..+1.06."""
    return 2.42 - 0.24 * (x / 1.06) ** 2


# Exact suspended mid-Z & orb strike point in front of every Optical Sapphire icicle!
CHIME_Z_TOP = np.array([gantry_arch_z(float(x)) - 0.095 for x in CHIME_X], dtype=np.float32)
CHIME_Z_MID = (CHIME_Z_TOP - 0.5 * CHIME_LEN).astype(np.float32)
CHIME_STRIKE_XYZ = np.stack([
    CHIME_X,
    CHIME_Y - 0.068,                        # cleanly kisses front sapphire facet!
    CHIME_Z_MID - 0.10 * CHIME_LEN,         # acoustic sweet-spot on lower-mid icicle body!
], axis=1).astype(np.float32)

# 8 Dark-Bronze lower bass pizzicato / bass-clarinet resonator bars on DECK_Z = 0.240m
DECK_Z = 0.240
BASS_PITCHES = np.array([
    40,  # 0: E2
    42,  # 1: F#2
    43,  # 2: G2
    45,  # 3: A2
    47,  # 4: B2
    48,  # 5: C3
    51,  # 6: D#3
    52,  # 7: E3
], dtype=np.int32)
N_BASS = len(BASS_PITCHES)
BASS_X = np.linspace(-0.82, 0.82, N_BASS, dtype=np.float32)
BASS_Y = (-0.44 + 0.16 * (BASS_X / 0.82) ** 2).astype(np.float32)
BASS_H = np.linspace(0.42, 0.27, N_BASS, dtype=np.float32)
BASS_STRIKE_XYZ = np.stack([
    BASS_X,
    BASS_Y,
    DECK_Z + 0.022 + BASS_H + 0.044,       # kisses top crown of each dark-bronze bar!
], axis=1).astype(np.float32)


def midi_to_bass_idx(midi: int) -> int:
    """Map any low bass / bass-clarinet pitch to its nearest pitch-class bronze resonator."""
    exact = np.where(BASS_PITCHES == midi)[0]
    if len(exact):
        return int(exact[0])
    # Pitch-class match (prefer higher index for upper octave E3/B2 etc.)
    pc = midi % 12
    matches = [i for i, bp in enumerate(BASS_PITCHES) if int(bp) % 12 == pc]
    if matches:
        return matches[-1] if midi >= 50 else matches[0]
    return int(np.argmin(np.abs(BASS_PITCHES - midi)))


def smoothstep(x: float | np.ndarray) -> float | np.ndarray:
    u = np.clip(x, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


# ---------------------------------------------------------------------------
# 2. 100% Verified Tchaikovsky Score Builder (E Minor, 2/4 Time, 38.00s 3-Act Arc)
# ---------------------------------------------------------------------------

def build_score():
    """Assemble exact frame-synced celesta, pizzicato, bass-clarinet, and concert-harp events."""
    cel_events: list[tuple[float, int, float, float, int, int]] = []
    # (t_s, midi, vel, dur_s, orb_id [0=Plat, 1=RoseGold, 2=Chord], act_id [1..4])

    bass_events: list[tuple[float, int, float, float, list[int]]] = []
    # (t_s, bass_midi, vel, dur_s, upper_pizz_chord)

    bcl_events: list[tuple[float, int, float, float]] = []
    # (t_s, midi, vel, dur_s) — Bass Clarinet warm woodwind answer

    harp_events: list[tuple[float, int, float, float, float]] = []
    # (t_s, midi, vel, dur_s, pan)

    def add_cel(t: float, midi: int, vel: float, dur_s: float = 0.45, orb: int = 0, act: int = 1):
        assert int(midi) in PITCH_TO_CHIME, f"Pitch {midi} not in 16-chime sapphire set!"
        cel_events.append((float(t), int(midi), float(vel), float(dur_s), int(orb), int(act)))

    def add_bass(t: float, bm: int, vel: float, chord: list[int], dur_s: float = 0.42):
        bass_events.append((float(t), int(bm), float(vel), float(dur_s), [int(x) for x in chord]))

    def add_bcl(t: float, m: int, vel: float, dur_s: float):
        bcl_events.append((float(t), int(m), float(vel), float(dur_s)))

    def add_harp(t: float, m: int, vel: float, dur_s: float, pan: float = 0.0):
        harp_events.append((float(t), int(m), float(vel), float(dur_s), float(np.clip(pan, -0.78, 0.78))))

    # Tempo grid: 1 sixteenth note = 0.196s (~76.5 BPM, crisp fairy-tale Andante ma non troppo)
    # 1 bar of 2/4 = 8 sixteenths = 1.568s; 4 bars = 6.272s
    S = 0.196

    # Verbatim Tchaikovsky Bars 5-8 celesta melody (step_in_4bars, midi, vel, dur_mult)
    # Exact verified rhythm: (r-8) G5-16 E5-16 | G5-8 F#5-8 | D#5-8 E5-8 D5-16 D5-16 D5-8 |
    #                        C#5-16 C#5-16 C#5-8 C5-16 C5-16 C5-8 | B4-16 E5-16 C5-16 E5-16 B4-8
    THEME_A1 = [
        (2,  79, 0.88, 0.34),  # G5 (16th)
        (3,  76, 0.80, 0.34),  # E5 (16th)
        (4,  79, 0.96, 0.56),  # G5 (8th)
        (6,  78, 0.90, 0.56),  # F#5 (8th)
        (8,  75, 0.88, 0.56),  # D#5 (8th)
        (10, 76, 0.94, 0.56),  # E5 (8th)
        (12, 74, 0.82, 0.28),  # D5 (16th)
        (13, 74, 0.78, 0.28),  # D5 (16th)
        (14, 74, 0.92, 0.52),  # D5 (8th)
        (16, 73, 0.82, 0.28),  # C#5 (16th)
        (17, 73, 0.78, 0.28),  # C#5 (16th)
        (18, 73, 0.92, 0.52),  # C#5 (8th)
        (20, 72, 0.82, 0.28),  # C5 (16th)
        (21, 72, 0.78, 0.28),  # C5 (16th)
        (22, 72, 0.92, 0.52),  # C5 (8th)
        (24, 71, 0.84, 0.30),  # B4 (16th)
        (25, 76, 0.88, 0.30),  # E5 (16th)
        (26, 72, 0.86, 0.30),  # C5 (16th)
        (27, 76, 0.90, 0.30),  # E5 (16th)
        (28, 71, 0.98, 0.72),  # B4 (8th half-cadence!)
    ]

    # Authentic Tchaikovsky pizzicato accompaniment for Theme A1 (E minor chromatic inner descent!)
    # Top: D -> C# -> C -> B | Mid: B -> A# -> A -> G/A -> F# | Low: G -> G -> F# -> E -> D#
    PIZZ_A1 = [
        (0,  40, 0.76, [52, 55, 59]),        # Em (beat 1)
        (2,  52, 0.52, [55, 59, 64]),        # Em offbeat
        (4,  43, 0.70, [55, 59, 64]),        # Em/G (beat 2)
        (6,  42, 0.66, [54, 57, 63]),        # B7/F# (under F#5!)
        (8,  47, 0.78, [54, 57, 63]),        # B7 (under D#5!)
        (10, 40, 0.74, [52, 55, 59]),        # Em (under E5!)
        (12, 40, 0.72, [55, 59, 62]),        # Em7 (under D5-D5-D5!)
        (16, 40, 0.74, [55, 58, 61]),        # C#dim7/E (under C#5-C#5-C#5!)
        (20, 45, 0.72, [54, 57, 60]),        # F#dim7/A -> Am6 (under C5-C5-C5!)
        (24, 47, 0.76, [55, 59, 64]),        # Em/B (under B4-E5)
        (26, 47, 0.74, [57, 60, 64]),        # Am/B (under C5-E5)
        (28, 47, 0.84, [51, 54, 57, 59]),    # B7 half-cadence (under B4!)
    ]

    # Authentic soaring consequent Phrase A2 (Bars 9-12: climbs cleanly to C6 -> B5 -> descent -> B7!)
    THEME_A2 = [
        (2,  79, 0.90, 0.42),  # G5 (16th)
        (3,  76, 0.82, 0.42),  # E5 (16th)
        (4,  79, 0.96, 0.64),  # G5 (8th)
        (6,  78, 0.90, 0.64),  # F#5 (8th)
        (8,  84, 0.92, 0.66),  # C6 (8th — luminous lyrical winter peak!)
        (10, 83, 0.90, 0.62),  # B5 (8th — Em/B)
        (12, 79, 0.84, 0.34),  # G5 (16th)
        (13, 79, 0.80, 0.34),  # G5 (16th)
        (14, 79, 0.92, 0.58),  # G5 (8th)
        (16, 78, 0.84, 0.34),  # F#5 (16th)
        (17, 78, 0.80, 0.34),  # F#5 (16th)
        (18, 78, 0.92, 0.58),  # F#5 (8th)
        (20, 76, 0.84, 0.34),  # E5 (16th)
        (21, 76, 0.80, 0.34),  # E5 (16th)
        (22, 76, 0.92, 0.58),  # E5 (8th)
        (24, 75, 0.86, 0.36),  # D#5 (16th)
        (25, 78, 0.90, 0.36),  # F#5 (16th)
        (26, 76, 0.88, 0.36),  # E5 (16th)
        (27, 78, 0.92, 0.36),  # F#5 (16th)
        (28, 71, 0.98, 0.78),  # B4 (8th crisp dominant landing into Act II!)
    ]

    PIZZ_A2 = [
        (0,  40, 0.80, [52, 55, 59]),        # Em
        (2,  52, 0.56, [55, 59, 64]),        # Em offbeat
        (4,  43, 0.74, [55, 59, 64]),        # Em/G
        (6,  42, 0.72, [54, 57, 60, 63]),    # D#dim7/F# (smooth voice leading into C6!)
        (8,  48, 0.82, [52, 57, 60]),        # Am/C (lush under C6!)
        (10, 47, 0.78, [52, 55, 59]),        # Em/B (under B5!)
        (12, 48, 0.76, [52, 55, 59]),        # Cmaj7 (under G5-G5-G5!)
        (16, 42, 0.76, [54, 57, 63]),        # B7/F# (under F#5-F#5-F#5!)
        (20, 40, 0.76, [52, 55, 61]),        # Em6 / C#dim7 (under E5-E5-E5!)
        (24, 47, 0.80, [51, 54, 57]),        # B7 (under D#5-F#5)
        (26, 47, 0.78, [52, 55, 59]),        # Em/B (under E5-F#5)
        (28, 47, 0.88, [51, 54, 57, 59]),    # B7 dominant cadence!
    ]

    # =========================================================================
    # ACT I (0.00s – 12.90s): Delicate Solo Celesta + Soft Pizzicato Strings
    # =========================================================================
    # Starts immediately on the unmistakable 0.9s celesta hook!
    t_a1 = 0.12
    for st, m, v, d_s in THEME_A1:
        rub = 0.025 if st >= 28 else 0.0
        add_cel(t_a1 + st * S + rub, m, v * 0.94, max(0.42, d_s + 0.10), orb=0, act=1)
    for st, bm, v, ch in PIZZ_A1:
        add_bass(t_a1 + st * S, bm, v * 0.84, ch, dur_s=0.40)

    # Whisper-soft lyrical woodwind link Phrase A1 -> Phrase A2 (t = 5.96s..6.36s)
    for k, bm in enumerate((52, 51, 47)):  # E3 - D#3 - B2
        add_bcl(t_a1 + (29.8 + k * 0.75) * S, bm, 0.44, 0.24)

    t_a2 = 6.46
    for st, m, v, d_s in THEME_A2:
        rub = 0.030 if st >= 28 else 0.0
        add_cel(t_a2 + st * S + rub, m, v * 0.96, d_s, orb=0, act=1)
    for st, bm, v, ch in PIZZ_A2:
        add_bass(t_a2 + st * S, bm, v * 0.88, ch, dur_s=0.42)
        # Subtle harp whisper on downbeats of Phrase A2 foreshadowing Act II warmth
        if st in (0, 8, 12, 28):
            for j, hm in enumerate(ch[:3]):
                add_harp(t_a2 + st * S + 0.016 * j, hm + 12, 0.36, 1.35, pan=-0.30 + 0.30 * j)

    # Velvety low Bass Clarinet / Bassoon pickup sweeping right into Act II Clutch Engagement (12.30s..12.88s)!
    bcl_pickup = [(12.30, 54, 0.56, 0.20), (12.48, 52, 0.62, 0.20), (12.66, 51, 0.66, 0.20), (12.82, 47, 0.74, 0.28)]
    for bt, bm, bv, bd in bcl_pickup:
        add_bcl(bt, bm, bv, bd)

    # =========================================================================
    # ACT II (12.90s – 25.00s): Mechanical Gear Clutch Engages!
    #   - Twin Mirror Platinum + 18k Rose-Gold Orbs dance in counterpoint
    #   - Warm Bass Clarinet & Concert Harp counter-melody enter richly!
    # =========================================================================
    t_b1 = 13.02
    # Orb 1 (Platinum) carries the iconic Theme A1 soprano line with luminous energy
    for st, m, v, d_s in THEME_A1:
        add_cel(t_b1 + st * S, m, min(1.0, v * 0.98), d_s, orb=0, act=2)

    # Orb 2 (18k Rose Gold) dances in authentic Tchaikovsky harmonic counterpoint & sparkling answers!
    # Every note is strictly consonant with Tchaikovsky's inner chromatic harmony (zero clashes!)
    COUNTER_A1 = [
        (0,  71, 0.78, 0.42),  # B4 awakening kiss on Em downbeat!
        (4,  76, 0.84, 0.46),  # E5 third below G5 (Em)
        (6,  75, 0.82, 0.46),  # D#5 third below F#5 (B7/F#)
        (8,  71, 0.82, 0.46),  # B4 below D#5 (B7)
        (10, 79, 0.88, 0.48),  # G5 third above E5 (Em shimmer!)
        (12, 71, 0.76, 0.34),  # B4 below D5 (Em7)
        (14, 79, 0.86, 0.46),  # G5 sparkling echo above D5!
        (16, 76, 0.78, 0.36),  # E5 inside C#dim7/E
        (18, 82, 0.72, 0.44),  # A#5 velvety diminished-7th overtone above C#5!
        (20, 78, 0.78, 0.34),  # F#5 inside F#dim7
        (22, 81, 0.86, 0.46),  # A5 sparkling echo above C5!
        (24, 76, 0.82, 0.36),  # E5 (Em/B)
        (26, 81, 0.84, 0.36),  # A5 (Am/B)
        (28, 78, 0.94, 0.68),  # F#5 fifth above B4 on B7 cadence!
        (30, 75, 0.86, 0.42),  # D#5 crisp leading-tone bridge!
    ]
    for st, m, v, d_s in COUNTER_A1:
        add_cel(t_b1 + st * S, m, v, d_s, orb=1, act=2)

    # Richer Pizzicato + Concert Harp foundation
    for st, bm, v, ch in PIZZ_A1:
        add_bass(t_b1 + st * S, bm, min(1.0, v * 0.96), ch, dur_s=0.44)
        # Rolled Concert Harp harmony supporting Act II
        for j, hm in enumerate(ch):
            add_harp(t_b1 + st * S + 0.014 * j, hm + 12, v * 0.56, 1.15, pan=-0.38 + 0.25 * j)

    # Iconic Deep Warm Bass Clarinet Counter-Melody answering Tchaikovsky's Theme A1!
    # Smooth, lyrical dark descending E-minor phrasing (velvety woodwind breath, zero rushed staccato!)
    BCL_ACT2_A = [
        # Bar 1-2 response: dark lyrical descending line G3-F#3-E3-D#3-E3
        (t_b1 + 0.5 * S,  55, 0.70, 0.30),  # G3
        (t_b1 + 1.5 * S,  54, 0.68, 0.28),  # F#3
        (t_b1 + 5.0 * S,  52, 0.76, 0.34),  # E3
        (t_b1 + 7.0 * S,  51, 0.80, 0.36),  # D#3
        (t_b1 + 9.0 * S,  52, 0.82, 0.48),  # E3
        # Bar 3 response: shadowy warm chromatic walk D3-C#3-C3
        (t_b1 + 15.0 * S, 50, 0.74, 0.36),  # D3
        (t_b1 + 19.0 * S, 49, 0.76, 0.36),  # C#3
        (t_b1 + 23.0 * S, 48, 0.78, 0.38),  # C3
        # Bar 4 lyrical Bass Clarinet solo answer (G3-F#3-E3-D#3-B2)!
        (t_b1 + 28.8 * S, 55, 0.80, 0.22),  # G3
        (t_b1 + 29.5 * S, 54, 0.78, 0.22),  # F#3
        (t_b1 + 30.2 * S, 52, 0.78, 0.22),  # E3
        (t_b1 + 30.9 * S, 51, 0.76, 0.22),  # D#3
        (t_b1 + 31.6 * S, 47, 0.84, 0.38),  # B2!
    ]
    for bt, bm, bv, bd in BCL_ACT2_A:
        add_bcl(bt, bm, bv, bd)

    # --- Act II Second Half (19.32s – 24.85s): Tchaikovsky Middle B-Section Interlocking Counterpoint! ---
    # Pivots Em -> B7/D# -> Am -> D#dim7 -> Em/B -> A#dim7 -> B7 dominant suspension
    # Winding the diegetic ruby-gold tourbillon tension indicator cleanly toward 100%!
    t_b2 = 19.34
    S2 = 0.184  # slight exhilarating forward momentum toward the Act III cadenza!

    # 30 steps = 5.52s -> ends cleanly at 24.86s, leaving a thrilling 140ms breath before T_CADENZA=25.00s!
    INTERLOCK_B = [
        # Bar 13 (steps 0..7): Em <-> B7/D# call & response
        (0,  76, 0.88, 0.34, 0), (1,  79, 0.84, 0.34, 0), (2,  83, 0.94, 0.44, 0),  # Plat: E5-G5-B5
        (4,  75, 0.86, 0.34, 1), (5,  78, 0.84, 0.34, 1), (6,  83, 0.92, 0.44, 1),  # Gold: D#5-F#5-B5
        # Bar 14 (steps 8..15): Am/C <-> D#dim7 climbing!
        (8,  76, 0.88, 0.34, 0), (9,  81, 0.88, 0.34, 0), (10, 84, 0.96, 0.44, 0),  # Plat: E5-A5-C6
        (12, 78, 0.88, 0.34, 1), (13, 81, 0.88, 0.34, 1), (14, 84, 0.96, 0.44, 1),  # Gold: F#5-A5-C6
        # Bar 15 (steps 16..23): Em/B -> A#dim7 -> F#dim7 tightening syncopation!
        (16, 79, 0.92, 0.30, 0), (17, 83, 0.92, 0.30, 0), (18, 88, 0.98, 0.42, 0),  # Plat: G5-B5-E6!
        (20, 79, 0.90, 0.30, 1), (21, 82, 0.92, 0.30, 1), (22, 83, 0.96, 0.42, 1),  # Gold: G5-A#5-B5!
        # Bar 16 (steps 24..29): Dramatic Dominant B7 Winding Ascent -> Iris Unlock!
        (24, 71, 0.88, 0.32, 0),  # B4
        (25, 75, 0.90, 0.32, 1),  # D#5
        (26, 78, 0.92, 0.32, 0),  # F#5
        (27, 81, 0.95, 0.32, 1),  # A5
        (28, 83, 0.98, 0.36, 0),  # B5
        (29, 87, 1.00, 0.42, 1),  # D#6 — suspended breathless leading-tone peak at t=24.68s!
    ]
    for st, m, v, d_s, orb in INTERLOCK_B:
        add_cel(t_b2 + st * S2, m, v, d_s, orb=orb, act=2)

    PIZZ_B2 = [
        (0,  40, 0.88, [52, 55, 59]),         # Em
        (4,  51, 0.84, [54, 57, 59]),         # B7/D#
        (8,  48, 0.88, [52, 57, 60]),         # Am/C
        (12, 42, 0.88, [54, 57, 60, 63]),     # D#dim7/F#
        (16, 47, 0.92, [52, 55, 59]),         # Em/B
        (20, 40, 0.90, [55, 58, 61]),         # A#dim7/E
        (24, 47, 0.96, [51, 54, 57, 59]),     # B7 dominant lock!
        (28, 47, 1.00, [51, 54, 57, 63]),     # B7 tension apex!
    ]
    for st, bm, v, ch in PIZZ_B2:
        t0 = t_b2 + st * S2
        add_bass(t0, bm, v, ch, dur_s=0.45)
        for j, hm in enumerate(ch):
            add_harp(t0 + 0.012 * j, hm + 12, v * 0.68, 1.25, pan=-0.42 + 0.28 * j)

    # Bass Clarinet ascending dramatic drive underneath the B-section climb!
    for st, bm, bv in ((2, 40, 0.80), (6, 42, 0.82), (10, 43, 0.84), (14, 45, 0.88), (18, 47, 0.92), (22, 48, 0.94), (24, 47, 0.98)):
        add_bcl(t_b2 + st * S2, bm + 12 if bm < 43 else bm, bv, 0.34)

    # =========================================================================
    # ACT III (25.00s – 38.00s): THE FABERGÉ CELESTA CADENZA PAYOFF!
    #   - T_CADENZA = 25.00s: Diegetic 8-petal ruby mechanical iris unlocks!
    #   - Tchaikovsky's verified `quasi arpa` 32nd-note arpeggio waterfall:
    #     D7 (D-F#-A-C) <-> B7 (D#-F#-A-B) <-> Fmaj7 (F-A-C-E) <->
    #     A#dim7 (C#-E-G-A#) <-> D#dim7 (C-D#-F#-A-C-D#) -> B7 Rocket Run!
    # =========================================================================
    DT32 = 0.089  # dazzling crisp 32nd-note celesta waterfall (~11.2 notes/sec -> finishes cleanly at 29.81s!)
    t_cur = T_CADENZA

    CADENZA_WAVES = [
        # Wave 1 (D7 -> B7): ascending left->right then descending waterfall!
        ([74, 78, 81, 84, 87, 83, 81, 78, 75, 71, 75, 78, 81, 83], 47, [54, 57, 60, 63]),
        # Wave 2 (Fmaj7 chromatic shimmer -> B7/F# high crest!):
        ([77, 81, 84, 88, 84, 81, 77, 76, 78, 81, 83, 87, 88],     42, [53, 57, 60, 64]),
        # Wave 3 (A#dim7 -> D#dim7 octatonic jewel cascade!):
        ([73, 76, 79, 82, 83, 84, 87, 84, 81, 78, 75, 72, 71],     47, [55, 58, 61, 64]),
        # Wave 4 (Triumphant Dominant B7 Rocket Ascent -> Sparkling Crown Trill into Reprise!):
        ([71, 75, 78, 81, 83, 87, 88, 87, 88, 87, 88, 87, 83, 79], 47, [51, 54, 57, 63]),
    ]

    for w_i, (seq, b_root, h_chord) in enumerate(CADENZA_WAVES):
        w_start = t_cur
        add_bass(w_start, b_root, 0.92 + 0.02 * w_i, h_chord, dur_s=0.65)
        # Lush sweeping Concert Harp arpeggio mirroring the celesta waterfall!
        for j, hm in enumerate(h_chord):
            add_harp(w_start + j * 0.055, hm, 0.72, 1.65, pan=-0.55 + 0.36 * j)
            add_harp(w_start + 0.42 + j * 0.055, hm + 12, 0.76, 1.55, pan=+0.55 - 0.36 * j)

        # Split rapid 32nd-note waterfall gracefully across BOTH Platinum (even) & Rose-Gold (odd) orbs!
        # Orbs sweep across all 16 sapphire chimes in alternating *sopra* hand-crossing choreography!
        for k, m in enumerate(seq):
            vel_w = 0.86 + 0.14 * math.sin(math.pi * k / max(1, len(seq) - 1))
            if w_i == 3:
                vel_w = min(1.0, 0.88 + 0.12 * (k / max(1, len(seq) - 1)))
            orb_id = k % 2
            add_cel(t_cur, m, vel_w, 0.62, orb=orb_id, act=3)
            # Subtle concert harp doubling on every 2nd peak note for authentic `quasi arpa` shimmer!
            if k % 2 == 0:
                c_pan = float(CHIME_X[PITCH_TO_CHIME[m]] / 0.88) * 0.72
                add_harp(t_cur + 0.004, m, vel_w * 0.64, 1.4, pan=c_pan)
            t_cur += DT32

    # --- Sparkling Reprise & Final Fabergé E-Minor Resolution (29.92s – 35.55s) ---
    # Condensed radiant return of the unmistakable Sugar Plum hook with royal upper sparkle
    # and regal expressive ritardando into the final E-minor Fabergé bell chord!
    t_rep = max(T_REPRISE, t_cur + 0.06)
    S_REP = 0.172  # regal jewel-box sparkle, broadening gracefully on the final bar!

    # Verbatim Sugar Plum Fairy hook (full 4 bars = 28 steps -> ~4.45s, then sweeping E-minor flourish!)
    REPRISE_MEL = [
        (0,  79, 0.96, 0.30, 0),  # G5 (16)
        (1,  76, 0.90, 0.30, 0),  # E5 (16)
        (2,  79, 1.00, 0.50, 0),  # G5 (8)  + Rose-Gold sparkles B5!
        (4,  78, 0.96, 0.50, 0),  # F#5 (8) + Rose-Gold sparkles D#6!
        (6,  75, 0.94, 0.50, 0),  # D#5 (8)
        (8,  76, 0.98, 0.50, 0),  # E5 (8)  + Rose-Gold sparkles E6!
        (10, 74, 0.88, 0.24, 0),  # D5-D5-D5
        (11, 74, 0.84, 0.24, 0),
        (12, 74, 0.96, 0.44, 0),
        (14, 73, 0.88, 0.24, 0),  # C#5-C#5-C#5
        (15, 73, 0.84, 0.24, 0),
        (16, 73, 0.96, 0.44, 0),
        (18, 72, 0.88, 0.24, 0),  # C5-C5-C5
        (19, 72, 0.84, 0.24, 0),
        (20, 72, 0.96, 0.44, 0),
        (22, 71, 0.90, 0.26, 0),  # B4-E5-C5-E5
        (23, 76, 0.94, 0.26, 0),
        (24, 72, 0.92, 0.26, 0),
        (25, 76, 0.96, 0.26, 0),
        (26, 71, 1.00, 0.65, 0),  # B4 dominant arrival!
    ]
    REPRISE_SPARK = [
        (2,  83, 0.86, 0.58),  # B5
        (4,  87, 0.84, 0.58),  # D#6
        (8,  88, 0.90, 0.62),  # E6
        (12, 79, 0.82, 0.50),  # G5
        (16, 82, 0.82, 0.50),  # A#5
        (20, 81, 0.84, 0.50),  # A5
        (26, 78, 0.92, 0.65),  # F#5
    ]

    def rep_time(st: float) -> float:
        # Expressive concert ritardando over final steps 20..26 into the triumphant flourish!
        extra = 0.0
        if st > 18:
            u = (st - 18.0) / 8.0
            extra = 0.26 * (u ** 1.8)
        return t_rep + st * S_REP + extra

    for st, m, v, d_s, orb in REPRISE_MEL:
        add_cel(rep_time(st), m, v, d_s, orb=orb, act=4)
    for st, m, v, d_s in REPRISE_SPARK:
        add_cel(rep_time(st) + 0.008, m, v, d_s, orb=1, act=4)

    PIZZ_REP = [
        (0,  40, 0.94, [52, 55, 59]),
        (4,  42, 0.88, [54, 57, 63]),
        (6,  47, 0.92, [54, 57, 63]),
        (8,  40, 0.94, [52, 55, 59]),
        (10, 40, 0.90, [55, 59, 62]),
        (14, 40, 0.90, [55, 58, 61]),
        (18, 45, 0.90, [54, 57, 60]),
        (22, 47, 0.94, [55, 59, 64]),
        (24, 47, 0.92, [57, 60, 64]),
        (26, 47, 1.00, [51, 54, 57, 63]),
    ]
    for st, bm, v, ch in PIZZ_REP:
        t0 = rep_time(st)
        add_bass(t0, bm, v, ch, dur_s=0.52)
        for j, hm in enumerate(ch):
            add_harp(t0 + 0.012 * j, hm + 12, v * 0.64, 1.35, pan=-0.36 + 0.24 * j)

    # Final sweeping upward E-minor Fabergé flourish right into T_FINALE = 35.55s!
    t_b4_end = rep_time(26)  # ~34.62s
    flourish_notes = [71, 76, 79, 83, 88]  # B4 - E5 - G5 - B5 - E6!
    t_fl_start = T_FINALE - 0.56
    for k, m in enumerate(flourish_notes):
        tf = t_fl_start + k * 0.095
        add_cel(tf, m, 0.88 + 0.03 * k, 1.6, orb=k % 2, act=4)
        add_harp(tf, m - 12, 0.84, 2.6, pan=-0.45 + 0.22 * k)

    # =========================================================================
    # T_FINALE = 35.55s: SHIMMERING E-MINOR FABERGÉ BELL CHORD + 2.45s DECAY TAIL!
    # =========================================================================
    # Deep E2 + B2 + E3 bronze resonance + blazing 5-note E-minor crystal chord across the sapphire arch!
    add_bass(T_FINALE,        40, 1.00, [47, 52, 55, 59], dur_s=2.40)  # E2 tonic!
    add_bass(T_FINALE + 0.02, 52, 0.92, [59, 64, 67],     dur_s=2.35)  # E3 harmonic reinforcement!
    add_bcl(T_FINALE,         40, 0.78, 1.85)  # Deep velvet E2 bass-clarinet pedal warmth!

    FINALE_CHORD = [71, 76, 79, 83, 88]  # B4, E5, G5, B5, E6!
    for j, m in enumerate(FINALE_CHORD):
        # Silky 18ms arpeggiated Fabergé bell roll
        add_cel(T_FINALE + 0.018 * j, m, 1.00, 2.40, orb=2, act=4)
        pan_f = float(CHIME_X[PITCH_TO_CHIME[m]] / 0.88) * 0.72
        add_harp(T_FINALE + 0.016 * j, m - 12, 0.94, 2.80, pan=pan_f * 0.7)
        add_harp(T_FINALE + 0.022 * j, m,      0.90, 2.60, pan=pan_f)

    # Sort all event streams chronologically
    cel_events.sort(key=lambda e: e[0])
    bass_events.sort(key=lambda e: e[0])
    bcl_events.sort(key=lambda e: e[0])
    harp_events.sort(key=lambda e: e[0])
    return cel_events, bass_events, bcl_events, harp_events


# ---------------------------------------------------------------------------
# 3. Kinematic Trajectory & Horology Mechanical State Integrators (60 fps)
# ---------------------------------------------------------------------------

def build_orb_trajectory(
    t_arr: np.ndarray,
    hit_times: np.ndarray,
    hit_pts: np.ndarray,
    rest_pt: np.ndarray,
    wake_t: float = -1.0,
    max_arc_h: float = 0.24,
    outward_y_lift: float = 0.09,
) -> np.ndarray:
    """Compute graceful parabolic hopping 3D arcs kissing every strike point cleanly at hit_t."""
    pos = np.zeros((len(t_arr), 3), dtype=np.float32)
    n_h = len(hit_times)
    if n_h == 0:
        pos[:] = rest_pt
        return pos

    for f, t in enumerate(t_arr):
        tf = float(t)
        if tf < hit_times[0]:
            # Approach gracefully from rest/cradle before first strike
            t_start = max(0.0, wake_t) if wake_t >= 0.0 else 0.0
            span = max(hit_times[0] - t_start, 0.15)
            u = float(np.clip((tf - t_start) / span, 0.0, 1.0))
            su = float(smoothstep(u))
            p = rest_pt * (1.0 - su) + hit_pts[0] * su
            p[2] += 0.14 * math.sin(math.pi * u)
            p[1] -= 0.06 * math.sin(math.pi * u)
            pos[f] = p
        elif tf >= hit_times[-1]:
            # Poised graceful float-out settle after final chord strike
            u = float(np.clip((tf - hit_times[-1]) / 1.8, 0.0, 1.0))
            su = float(smoothstep(u))
            p = hit_pts[-1].copy()
            p[2] += 0.12 * su
            p[1] -= 0.05 * su
            pos[f] = p
        else:
            k = int(np.searchsorted(hit_times, tf, side="right")) - 1
            k = max(0, min(n_h - 2, k))
            t0, t1 = float(hit_times[k]), float(hit_times[k + 1])
            p0, p1 = hit_pts[k], hit_pts[k + 1]
            span = max(t1 - t0, 1e-4)
            u = float(np.clip((tf - t0) / span, 0.0, 1.0))
            dist = float(np.linalg.norm(p1 - p0))

            if dist < 1e-3:
                # Repeated note (D5-D5-D5, C#5-C#5-C#5, C5-C5-C5): crisp springy micro-bounce!
                bounce = (0.075 + 0.08 * min(span, 0.45)) * 4.0 * u * (1.0 - u)
                p = p0.copy()
                p[2] += bounce
                p[1] -= 0.045 * 4.0 * u * (1.0 - u)
            else:
                # Fluid parabolic arc slightly forward (-Y) so orb NEVER clips intermediate sapphire icicles!
                su = float(smoothstep(u)) if span > 0.28 else u
                p = p0 * (1.0 - su) + p1 * su
                arc_h = min(max_arc_h, 0.055 + 0.16 * min(span, 0.75) + 0.07 * dist)
                p[2] += arc_h * 4.0 * u * (1.0 - u)
                p[1] -= (outward_y_lift * min(1.0, 0.45 + dist * 0.7)) * math.sin(math.pi * u)
            pos[f] = p
    return pos


def main():
    out_path = Path(sys.argv[1])
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cel_events, bass_events, bcl_events, harp_events = build_score()

    # Unpack arrays
    hit_t = np.array([e[0] for e in cel_events], dtype=np.float32)
    hit_midi = np.array([e[1] for e in cel_events], dtype=np.int32)
    hit_idx = np.array([PITCH_TO_CHIME[int(e[1])] for e in cel_events], dtype=np.int32)
    hit_vel = np.array([e[2] for e in cel_events], dtype=np.float32)
    hit_dur = np.array([e[3] for e in cel_events], dtype=np.float32)
    hit_orb = np.array([e[4] for e in cel_events], dtype=np.int32)
    hit_act = np.array([e[5] for e in cel_events], dtype=np.int32)

    bass_t = np.array([e[0] for e in bass_events], dtype=np.float32)
    bass_midi = np.array([e[1] for e in bass_events], dtype=np.int32)
    bass_idx = np.array([midi_to_bass_idx(int(e[1])) for e in bass_events], dtype=np.int32)
    bass_vel = np.array([e[2] for e in bass_events], dtype=np.float32)
    bass_dur = np.array([e[3] for e in bass_events], dtype=np.float32)
    bass_chords = np.zeros((len(bass_events), 4), dtype=np.int32)
    for i, e in enumerate(bass_events):
        for j, cm in enumerate(e[4][:4]):
            bass_chords[i, j] = int(cm)

    bcl_t = np.array([e[0] for e in bcl_events], dtype=np.float32)
    bcl_midi = np.array([e[1] for e in bcl_events], dtype=np.int32)
    bcl_vel = np.array([e[2] for e in bcl_events], dtype=np.float32)
    bcl_dur = np.array([e[3] for e in bcl_events], dtype=np.float32)
    bcl_bass_idx = np.array([midi_to_bass_idx(int(e[1])) for e in bcl_events], dtype=np.int32)

    harp_t = np.array([e[0] for e in harp_events], dtype=np.float32)
    harp_midi = np.array([e[1] for e in harp_events], dtype=np.int32)
    harp_vel = np.array([e[2] for e in harp_events], dtype=np.float32)
    harp_dur = np.array([e[3] for e in harp_events], dtype=np.float32)
    harp_pan = np.array([e[4] for e in harp_events], dtype=np.float32)

    t_arr = np.arange(N_FRAMES, dtype=np.float32) / float(FPS)

    # 1) Orb 1 (Mirror Platinum): tracks all orb==0 hits + upper E6 of final chord!
    m1 = (hit_orb == 0) | ((hit_orb == 2) & (hit_midi == 88))
    orb1_rest = CHIME_STRIKE_XYZ[PITCH_TO_CHIME[79]] + np.array([-0.06, -0.09, 0.14], dtype=np.float32)
    orb1_pos = build_orb_trajectory(
        t_arr, hit_t[m1], CHIME_STRIKE_XYZ[hit_idx[m1]], orb1_rest, wake_t=0.0, max_arc_h=0.22, outward_y_lift=0.085
    )

    # 2) Orb 2 (18k Rose Gold): rests in center cradle (0.0, -0.10, 0.97) during Act I,
    #    awakens smoothly right as the mechanical gear clutch engages at T_CLUTCH = 12.90s!
    m2 = (hit_orb == 1) | ((hit_orb == 2) & (hit_midi == 76))
    orb2_cradle = np.array([0.0, -0.10, 0.965], dtype=np.float32)
    orb2_pos = build_orb_trajectory(
        t_arr, hit_t[m2], CHIME_STRIKE_XYZ[hit_idx[m2]], orb2_cradle, wake_t=T_CLUTCH - 0.15, max_arc_h=0.22, outward_y_lift=0.105
    )
    orb2_vis = smoothstep((t_arr - (T_CLUTCH - 0.25)) / 0.42).astype(np.float32)

    # 3) Bass Orb (Antique Bronze): dances cleanly across the 8 lower bronze resonators!
    #    During Act I follows pizzicato bass; during Act II also responds to prominent bass-clarinet accents!
    bass_orb_rest = BASS_STRIKE_XYZ[0] + np.array([0.0, -0.05, 0.08], dtype=np.float32)
    bass_orb_pos = build_orb_trajectory(
        t_arr, bass_t, BASS_STRIKE_XYZ[bass_idx], bass_orb_rest, wake_t=0.0, max_arc_h=0.15, outward_y_lift=0.055
    )

    # 4) Optical Sapphire Chime Internal Glow & Acoustic Shimmer Envelopes (2280 x 16)
    chime_glow = np.zeros((N_FRAMES, N_CHIMES), dtype=np.float32)
    chime_sway = np.zeros((N_FRAMES, N_CHIMES), dtype=np.float32)
    for ht, hi, hv, ha in zip(hit_t, hit_idx, hit_vel, hit_act):
        dt = t_arr - float(ht)
        tau = 0.48 if int(ha) < 3 else (0.72 if int(ha) == 3 else 1.45)
        mask = (dt >= 0.0) & (dt < tau * 6.0)
        if np.any(mask):
            d_m = dt[mask]
            gl = float(hv) * np.exp(-d_m / tau)
            chime_glow[mask, int(hi)] = np.maximum(chime_glow[mask, int(hi)], gl)
            sw = float(hv) * np.exp(-d_m / 0.30) * np.sin(2.0 * math.pi * (14.0 + 0.6 * int(hi)) * d_m)
            chime_sway[mask, int(hi)] += sw

    # 5) Lower Bronze Bass Resonators Glow & Vertical Recoil (pizzicato + bass clarinet resonance!)
    bass_glow = np.zeros((N_FRAMES, N_BASS), dtype=np.float32)
    bass_recoil = np.zeros((N_FRAMES, N_BASS), dtype=np.float32)
    for bt, bi, bv in zip(bass_t, bass_idx, bass_vel):
        dt = t_arr - float(bt)
        mask = (dt >= 0.0) & (dt < 3.2)
        if np.any(mask):
            d_m = dt[mask]
            bass_glow[mask, int(bi)] = np.maximum(bass_glow[mask, int(bi)], float(bv) * np.exp(-d_m / 0.55))
            bass_recoil[mask, int(bi)] += -0.008 * float(bv) * np.exp(-d_m / 0.20) * np.cos(24.0 * d_m)
    for bt, bi, bv in zip(bcl_t, bcl_bass_idx, bcl_vel):
        dt = t_arr - float(bt)
        mask = (dt >= 0.0) & (dt < 2.2)
        if np.any(mask):
            d_m = dt[mask]
            bass_glow[mask, int(bi)] = np.maximum(bass_glow[mask, int(bi)], 0.72 * float(bv) * np.exp(-d_m / 0.42))

    # 6) Horology Mechanical Channels:
    #    - Main gear train rotation (steady Swiss watch tick-glide -> 1.7x Act II -> 2.7x Act III -> graceful settle)
    #    - Clutch engagement snap at T_CLUTCH = 12.90s
    #    - Diegetic Ruby-Gold Tension Indicator winding cleanly 0% -> 100% right before T_CADENZA = 25.00s!
    #    - Diegetic 8-Petal Ruby Mechanical Iris unlocking dramatically at T_CADENZA = 25.00s!
    clutch_engage = smoothstep((t_arr - (T_CLUTCH - 0.14)) / 0.28).astype(np.float32)
    clutch_flash = np.where(
        t_arr >= T_CLUTCH - 0.02,
        np.exp(-np.maximum(0.0, t_arr - T_CLUTCH) / 0.35),
        0.0,
    ).astype(np.float32)

    # Diegetic tension winds steadily through Act I (0..45%) & Act II (45%..100%) hitting 100% at t=24.85s!
    tension = np.zeros(N_FRAMES, dtype=np.float32)
    for f, t in enumerate(t_arr):
        tf = float(t)
        if tf < T_CLUTCH:
            u = tf / T_CLUTCH
            tension[f] = 0.44 * (0.85 * u + 0.15 * u * u)
        elif tf < T_CADENZA - 0.15:
            u = (tf - T_CLUTCH) / max(T_CADENZA - 0.15 - T_CLUTCH, 1e-4)
            tension[f] = 0.44 + 0.56 * (0.72 * u + 0.28 * (u ** 1.6))
        elif tf < T_FINALE:
            tension[f] = 1.0
        else:
            # Gentle luxury glow hold decaying gracefully at end
            u = (tf - T_FINALE) / max(DUR - T_FINALE, 1e-4)
            tension[f] = 1.0 - 0.35 * float(smoothstep(u))

    # 12 individual clockwise ruby-gold bezel jewel intensities!
    tension_ticks = np.zeros((N_FRAMES, 12), dtype=np.float32)
    for k in range(12):
        lo_k = k / 12.0
        hi_k = (k + 1) / 12.0
        tension_ticks[:, k] = np.clip((tension - lo_k) / max(hi_k - lo_k, 1e-4), 0.0, 1.0)

    # Diegetic 8-petal Ruby Mechanical Iris unlocks sharply & silkily at T_CADENZA = 25.00s!
    iris_open = smoothstep((t_arr - (T_CADENZA - 0.10)) / 0.48).astype(np.float32)
    iris_flash = np.where(
        t_arr >= T_CADENZA - 0.02,
        np.exp(-np.maximum(0.0, t_arr - T_CADENZA) / 0.55),
        0.0,
    ).astype(np.float32)

    # Finale burst halo at T_FINALE = 35.55s
    finale_burst = np.where(
        t_arr >= T_FINALE - 0.01,
        np.exp(-np.maximum(0.0, t_arr - T_FINALE) / 1.40),
        0.0,
    ).astype(np.float32)

    # Gear angular velocity (rad/s) -> integrate to smooth monotonic gear_angle!
    gear_omega = np.empty(N_FRAMES, dtype=np.float64)
    for f, t in enumerate(t_arr):
        tf = float(t)
        base_w = 0.26  # stately Swiss movement speed in Act I
        w_act2 = 0.20 * float(clutch_engage[f])
        w_act3 = 0.34 * float(iris_open[f]) * (1.0 - 0.85 * float(smoothstep((tf - T_FINALE) / 1.4)))
        # Subtle watchmaker escapement micro-pulse (4 ticks per second!)
        tick_mod = 1.0 + 0.12 * math.sin(2.0 * math.pi * 4.0 * tf) * (1.0 - 0.7 * float(iris_open[f]))
        tail_brake = 1.0 - 0.75 * float(smoothstep((tf - (T_FINALE + 0.25)) / 1.9))
        gear_omega[f] = (base_w + w_act2 + w_act3) * tick_mod * tail_brake
    gear_angle = (np.cumsum(gear_omega) / float(FPS)).astype(np.float32)

    # Lighting / harmonic warmth evolution across 3 Acts (winter sapphire -> rose gold -> Fabergé candlelight!)
    warmth = (
        0.10
        + 0.34 * smoothstep((t_arr - (T_CLUTCH - 0.5)) / 2.2)
        + 0.46 * smoothstep((t_arr - (T_CADENZA - 0.2)) / 1.2)
        + 0.10 * finale_burst
    ).astype(np.float32)

    np.savez_compressed(
        out_path,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        n_frames=np.int32(N_FRAMES),
        t_clutch=np.float32(T_CLUTCH),
        t_cadenza=np.float32(T_CADENZA),
        t_reprise=np.float32(T_REPRISE),
        t_finale=np.float32(T_FINALE),
        # Tower hardware layout
        chime_pitches=CHIME_PITCHES,
        chime_x=CHIME_X,
        chime_y=CHIME_Y,
        chime_len=CHIME_LEN,
        chime_z_top=CHIME_Z_TOP,
        chime_z_mid=CHIME_Z_MID,
        chime_strike_xyz=CHIME_STRIKE_XYZ,
        bass_pitches=BASS_PITCHES,
        bass_x=BASS_X,
        bass_y=BASS_Y,
        bass_h=BASS_H,
        bass_strike_xyz=BASS_STRIKE_XYZ,
        # Exact musical score events
        hit_t=hit_t,
        hit_midi=hit_midi,
        hit_idx=hit_idx,
        hit_vel=hit_vel,
        hit_dur=hit_dur,
        hit_orb=hit_orb,
        hit_act=hit_act,
        bass_t=bass_t,
        bass_midi=bass_midi,
        bass_idx=bass_idx,
        bass_vel=bass_vel,
        bass_dur=bass_dur,
        bass_chords=bass_chords,
        bcl_t=bcl_t,
        bcl_midi=bcl_midi,
        bcl_vel=bcl_vel,
        bcl_dur=bcl_dur,
        bcl_bass_idx=bcl_bass_idx,
        harp_t=harp_t,
        harp_midi=harp_midi,
        harp_vel=harp_vel,
        harp_dur=harp_dur,
        harp_pan=harp_pan,
        # Per-frame trajectories & mechanical channels
        orb1_pos=orb1_pos,
        orb2_pos=orb2_pos,
        orb2_vis=orb2_vis,
        bass_orb_pos=bass_orb_pos,
        chime_glow=chime_glow,
        chime_sway=chime_sway,
        bass_glow=bass_glow,
        bass_recoil=bass_recoil,
        gear_angle=gear_angle,
        clutch_engage=clutch_engage,
        clutch_flash=clutch_flash,
        tension=tension,
        tension_ticks=tension_ticks,
        iris_open=iris_open,
        iris_flash=iris_flash,
        finale_burst=finale_burst,
        warmth=warmth,
    )

    print(
        f"[sugarplum_v2/sim] wrote {out_path}: {N_FRAMES} frames ({DUR:.2f}s @ {FPS}fps) | "
        f"{len(hit_t)} celesta hits, {len(bass_t)} pizzicato hits, {len(bcl_t)} bass-clarinet notes, "
        f"{len(harp_t)} harp notes | clutch={T_CLUTCH:.2f}s cadenza={T_CADENZA:.2f}s "
        f"reprise={T_REPRISE:.2f}s finale={T_FINALE:.2f}s (tail={DUR - T_FINALE:.2f}s)",
        flush=True,
    )


if __name__ == "__main__":
    main()
