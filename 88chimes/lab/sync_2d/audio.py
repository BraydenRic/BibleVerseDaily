"""24-Voice Celestial Harp / Celesta / Handbell Polyrhythm Audio Renderer for `sync_2d`.

Uses `studio_audio.py` (`SampleBank`, `render_fluidsynth_stem`, `FoleySynth`, `StudioMixer`):
  - 24-note pure consonant D-major 9th / 6/9 celestial palette spanning 4+ octaves
    (open fifth bass anchors D2/A2 on slowest inner rings -> radiant D3..E7 pentatonic
    sparkle on outer rings -> ZERO dissonance in any polyrhythmic cluster or 24-voice unison!).
  - Every meridian crossing triggers its exact ring's stereo-panned crystal chime, harp,
    celesta, and subtle tactile pluck transient, auto-scaled cleanly by cluster density.
  - Natural 1.00-second silent converging spiral inhale (`30.00s .. 31.00s`) filled with
    a soaring strings + crystalline shimmer crescendo -> crisp 55ms breath ->
    THUNDEROUS 24-VOICE ORCHESTRAL CHIME & SUB-BASS D-MAJ9 CHORD at exact `t = 31.000s`!
  - Serene descending harp/celesta ritardando unwind (`32.36s .. 35.00s`).
  - Strictly mastered via FFmpeg 2-pass linear `loudnorm` (`-14.0 LUFS | TP <= -1.0 dBTP`).

Run:
    ~/rifeenv/bin/python audio.py [sim.npz] [out.wav] [preview.mp3]
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import studio_audio as sa  # noqa: E402

SR = sa.SR

# 24 luminous pitches from inner (k=0, slowest) to outer (k=23, fastest):
# Open fifth low bass (D2, A2) + complete 4-octave D-major pentatonic (D3 .. E7).
# Zero minor 2nds, zero tritones — every symmetry cluster & full 24-voice unison is pure euphoria!
NOTES_24 = [
    38, 45,                    # k= 0.. 1: D2, A2  (deep warm harp/grand bass anchors)
    50, 52, 54, 57, 59,        # k= 2.. 6: D3, E3, F#3, A3, B3
    62, 64, 66, 69, 71,        # k= 7..11: D4, E4, F#4, A4, B4
    74, 76, 78, 81, 83,        # k=12..16: D5, E5, F#5, A5, B5
    86, 88, 90, 93, 95,        # k=17..21: D6, E6, F#6, A6, B6
    98, 100,                   # k=22..23: D7, E7  (crystalline celesta/glock top sparkle)
]


def synth_unison_sub_boom(dur_s: float = 2.8, vel: float = 1.0) -> np.ndarray:
    """Warm mono-centered cinema sub-bass impact & resonant D1/D2 bloom (iPhone + headphone ready)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    # Smooth pitch settle from 110 Hz transient punch down into warm D2 (73.42 Hz) & D1 (36.71 Hz)
    f_punch = 73.416 + 52.0 * np.exp(-t * 20.0)
    ph_d2 = 2.0 * math.pi * np.cumsum(f_punch) / SR
    ph_d1 = 0.5 * ph_d2
    ph_d3 = 2.0 * ph_d2  # 146.8 Hz missing-fundamental warmth for mobile speakers!

    body = (
        0.52 * np.sin(ph_d2) * np.exp(-t * 1.15)
        + 0.30 * np.sin(ph_d1) * np.exp(-t * 0.95)
        + 0.24 * np.sin(ph_d3) * np.exp(-t * 2.10)
    )
    atk = np.minimum(1.0, t / 0.008) ** 1.2
    fade = min(n, int(0.45 * SR))
    env = atk.copy()
    env[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    sig = body * env * vel
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.92 * vel).astype(np.float32)


def synth_crystalline_riser(rng: np.random.Generator, dur_s: float = 1.02, vel: float = 0.8) -> np.ndarray:
    """Delicate airy crystalline harmonic swell filling the natural 1.0s pre-unison spiral inhale."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(1e-6, dur_s)

    # Shimmering D-major-9 sine choir (D5, F#5, A5, E6, A6) swelling smoothly upward
    freqs = (587.33, 739.99, 880.00, 1318.51, 1760.00)
    l = np.zeros(n, dtype=np.float32)
    r = np.zeros(n, dtype=np.float32)
    for idx, f0 in enumerate(freqs):
        det = 1.0 + (0.0018 if idx % 2 == 0 else -0.0015)
        w = 0.28 / (1.0 + 0.18 * idx)
        l += w * np.sin(2.0 * math.pi * f0 * t + idx * 0.7)
        r += w * np.sin(2.0 * math.pi * (f0 * det) * t + idx * 1.3)

    # Soft filtered silk breath air
    raw_air = rng.standard_normal((n, 2)).astype(np.float32)
    bp = butter(2, (700.0, 4200.0), "band", fs=SR, output="sos")
    air = sosfilt(bp, raw_air, axis=0).astype(np.float32)
    air /= float(np.max(np.abs(air))) + 1e-9

    # Exponential swell peaking at 94%, then crisp clean 55ms breath cut right before unison!
    swell = (u ** 2.3) * np.minimum(1.0, (1.0 - u) / 0.065)
    sig = (np.stack([l, r], axis=1) * 0.82 + air * 0.22) * swell[:, None]
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.55 * vel).astype(np.float32)


def ring_pan(k: int, n_orbs: int = 24) -> float:
    """Natural concert-harp stereo spread (lowest bass anchors centered, upper rings sweeping L->R)."""
    if k == 0:
        return -0.14
    if k == 1:
        return 0.14
    u = (k - 2) / max(1, n_orbs - 3)
    return float(-0.62 + 1.24 * u)


def build_audio(sim_path: Path, out_wav: Path, out_mp3: Path | None = None) -> dict[str, float]:
    d = np.load(str(sim_path))
    dur_s = float(d["dur"])
    n_orbs = int(d["n_orbs"])
    t_unison = float(d["t_unison"])
    t_sym_4a = float(d["t_sym_4a"])
    t_sym_3a = float(d["t_sym_3a"])
    t_sym_2 = float(d["t_sym_2"])
    t_sym_3b = float(d["t_sym_3b"])
    t_sym_4b = float(d["t_sym_4b"])
    t_sym_5 = float(d["t_sym_5"])

    hit_t = d["hit_t"]
    hit_k = d["hit_k"]
    hit_is_unison = d["hit_is_unison"]
    hit_cluster = d["hit_cluster"]

    print(
        f"[sync_2d/audio] Rendering 24-voice celestial score ({dur_s:.2f}s) | "
        f"hits={len(hit_t)} | unison @ {t_unison:.2f}s",
        flush=True,
    )

    rng = np.random.default_rng(24088)
    foley = sa.FoleySynth(seed=88240)
    chimes = sa.get_sample_bank("handchimes")
    glock = sa.get_sample_bank("glock")

    tail_s = 3.8
    total_stem_dur = dur_s + tail_s
    mixer = sa.StudioMixer(duration_s=dur_s, tail_s=tail_s, loop_wrap=False)

    # Dry FluidSynth stem note schedules
    harp_notes: list[tuple[float, float, int, int]] = []
    harp_pans: list[tuple[float, float]] = []
    celesta_notes: list[tuple[float, float, int, int]] = []
    celesta_pans: list[tuple[float, float]] = []
    piano_notes: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = [(0.0, 88)]

    # -----------------------------------------------------------------------
    # 1) All 519 Exact Meridian Chime Crossings (100% Frame-Synced!)
    # -----------------------------------------------------------------------
    for idx in range(len(hit_t)):
        t0 = float(hit_t[idx])
        k = int(hit_k[idx])
        is_uni = int(hit_is_unison[idx]) == 1
        clus = int(hit_cluster[idx])
        midi = NOTES_24[k]
        pan = ring_pan(k, n_orbs)

        # Smooth dynamic arc across the 35s journey (genuine cinema dynamic contrast!):
        #   0..14.5s: intimate, crystalline harp/chime cascade (0.60 -> 0.76)
        #   14.5..28.0s: swelling harmonic radiance (0.76 -> 0.94)
        #   28.0..30.0s: soaring accelerating spiral crescendo (0.94 -> 1.08)
        #   31.0s: THUNDEROUS 24-VOICE UNISON CATHEDRAL BLOOM (1.65)
        #   32.3..35.0s: serene glowing descending ritardando (0.78 -> 0.48)
        if t0 < t_sym_2:
            arc = 0.60 + 0.16 * (t0 / max(1e-3, t_sym_2))
        elif t0 < 28.0:
            arc = 0.76 + 0.18 * ((t0 - t_sym_2) / max(1e-3, 28.0 - t_sym_2))
        elif t0 < t_unison - 0.05:
            arc = 0.94 + 0.16 * ((t0 - 28.0) / max(1e-3, (t_unison - 0.05) - 28.0))
        elif is_uni:
            arc = 1.65
        else:
            s_post = max(0.0, t0 - t_unison)
            arc = float(np.clip(0.84 - 0.09 * s_post, 0.46, 0.84))

        # Density-aware voicing compression so 6/8/12-note chords sound lush & open,
        # while the 24-voice UNISON explodes with grand orchestral headroom!
        dens_scale = 1.0 / (1.0 + 0.135 * max(0, clus - 1))
        if is_uni:
            # Tiny organic 0..9 ms harp/chime bloom across the 24 rings -> lush spatial explosion!
            t_play = t0 + (k / 23.0) * 0.009
            dens_scale *= 1.65
        else:
            t_play = t0

        # Gentle musical register balance (outer fast high chimes delicate & silky, mid rings lush!)
        u_ring = k / float(n_orbs - 1)
        reg_taper = 1.06 - 0.34 * (u_ring ** 1.25)
        g_base = arc * dens_scale * reg_taper

        # Velocity humanization (subtle ±3% organic feel; unison rings bright and unified!)
        vel_h = 1.0 if is_uni else float(np.clip(1.0 + rng.normal(0.0, 0.03), 0.90, 1.10))

        # --- Layer A: Concert Harp (warm golden plucked body across inner & middle rings k=0..18) ---
        if k <= 18 or is_uni:
            h_vel = int(np.clip(round((72 + 24 * (1.0 - 0.35 * u_ring)) * arc * vel_h * (1.12 if is_uni else 1.0)), 38, 122))
            h_dur = 2.9 if is_uni else (1.55 if k <= 6 else 1.05)
            harp_notes.append((t_play, h_dur, midi, h_vel))
            harp_pans.append((t_play, pan * 0.85))

        # --- Layer B: Real 24-bit Stereo VCSL Handchimes (celestial resonant bell halo!) ---
        # Handchimes shine from C4 (60) to B6 (95); for bass rings k < 6, sound octave-up harmonic!
        hc_midi = midi + 12 if midi < 58 else (midi - 12 if midi > 95 else midi)
        hc_dur = 3.2 if is_uni else (1.65 if clus >= 6 else 1.15)
        hc = chimes.render_note(hc_midi, duration_s=hc_dur)
        hc_gain = (0.16 if k < 6 else 0.24) * g_base * vel_h
        mixer.add_event(hc, t_play, gain=hc_gain, pan=pan, reverb_send=0.48, itd_ms=0.18)

        # --- Layer C: Celesta + Glockenspiel Crystal Sparkle (mid & outer rings k=8..23) ---
        if k >= 8:
            c_vel = int(np.clip(round((66 + 26 * (1.0 - 0.3 * u_ring)) * arc * vel_h * (1.16 if is_uni else 1.0)), 34, 120))
            c_dur = 2.6 if is_uni else (1.05 if clus >= 6 else 0.72)
            celesta_notes.append((t_play, c_dur, midi, c_vel))
            celesta_pans.append((t_play, pan))

        if k >= 14 or is_uni:
            gl_midi = min(102, midi if midi >= 74 else midi + 12)
            gl_dur = 2.2 if is_uni else 0.78
            gl = glock.render_note(gl_midi, duration_s=gl_dur)
            gl_gain = (0.14 if is_uni else 0.11) * g_base * vel_h
            mixer.add_event(gl, t_play + 0.001, gain=gl_gain, pan=pan * 0.9, reverb_send=0.44)

        # --- Layer D: Warm Felt/Grand Piano Bass Anchors (inner slow rings k=0..5) ---
        if k <= 5:
            p_vel = int(np.clip(round((68 + 18 * arc) * vel_h * (1.22 if is_uni else 1.0)), 44, 120))
            p_dur = 3.1 if is_uni else 1.9
            piano_notes.append((t_play, p_dur, midi, p_vel))

        # --- Layer E: Subtle Tactile Crystal/Harp Pluck Micro-Foley ---
        if is_uni or clus >= 5 or (k % 2 == 0 and k >= 6):
            mat = "crystal" if k >= 14 else "harp"
            pluck = foley.string_pluck_transient(sa.midi_to_hz(midi), vel=0.52 * arc, material=mat)
            mixer.add_event(pluck, t_play, gain=0.075 * g_base, pan=pan, reverb_send=0.16)

    # -----------------------------------------------------------------------
    # 2) Mathematical Symmetry Milestone Accents (Pure Goosebump Punctuation!)
    # -----------------------------------------------------------------------
    # 4-ARM (6.25s) & 3-ARM (9.00s): subtle luminous resonant anchor
    for t_m, root_m, g_sub, g_shim in (
        (t_sym_4a, 50, 0.24, 0.16),   # D3 subtle pulse
        (t_sym_3a, 45, 0.30, 0.20),   # A2 warm harmonic anchor
        (t_sym_2,  38, 0.62, 0.38),   # 2-WAVE Yin-Yang (14.50s): lush D2 sub-bloom + shimmer!
        (t_sym_3b, 45, 0.48, 0.32),   # 3-STAR (20.00s): radiant A2 swell!
        (t_sym_4b, 50, 0.32, 0.22),   # 4-CROSS (22.75s)
        (t_sym_5,  54, 0.30, 0.24),   # 5-PETAL (24.40s)
    ):
        mixer.add_event(
            foley.velvet_sub_bloom(sa.midi_to_hz(root_m), dur_s=1.70, vel=0.78),
            t_m, gain=g_sub, to_sub=True,
        )
        mixer.add_event(
            foley.brass_bridge_shimmer(sa.midi_to_hz(root_m + 12), dur_s=1.85, vel=0.74),
            t_m + 0.008, gain=g_shim, pan=0.0, reverb_send=0.54,
        )

    # Resonant grand chord accent on 2-WAVE (14.50s) and 3-STAR (20.00s)
    for m_w, v_w in ((38, 96), (45, 86), (50, 92), (57, 84), (66, 86)):
        piano_notes.append((t_sym_2, 2.1, m_w, v_w))
    for m_s, v_s in ((45, 92), (52, 82), (57, 88), (64, 84), (69, 86)):
        piano_notes.append((t_sym_3b, 1.8, m_s, v_s))

    # -----------------------------------------------------------------------
    # 3) Natural 1.00s Pre-Unison Spiral Inhale (30.00s .. 31.00s)
    # -----------------------------------------------------------------------
    riser = synth_crystalline_riser(rng, dur_s=1.02, vel=1.0)
    mixer.add_event(riser, t_unison - 1.02, gain=0.88, pan=0.0, reverb_send=0.52)

    # -----------------------------------------------------------------------
    # 4) THUNDEROUS 24-VOICE ORCHESTRAL UNISON CHORD & SUB-BASS BLOOM (t = 31.000s!)
    # -----------------------------------------------------------------------
    # Massive mono cinema sub-bass drop + warm velvet D2/D1 cathedral sustain!
    mixer.add_event(synth_unison_sub_boom(dur_s=3.40, vel=1.0), t_unison, gain=1.28, to_sub=True)
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=3.8, vel=0.95), t_unison + 0.015, gain=0.86, to_sub=True)
    mixer.add_event(foley.felt_hammer_thump(vel=0.88, base_hz=74.0), t_unison, gain=0.55, pan=0.0, reverb_send=0.14)

    # Full majestic Steinway D-Major-9 Cathedral Chord (clean pedal catch right at unison!)
    piano_pedals.append((t_unison - 0.05, 0))
    piano_pedals.append((t_unison + 0.003, 127))
    unison_piano = [
        (38, 127), (45, 122), (50, 125), (54, 118),
        (57, 122), (62, 120), (64, 116), (66, 122),
        (69, 118), (74, 120), (78, 114), (81, 110),
    ]
    for j_p, (m_p, v_p) in enumerate(unison_piano):
        piano_notes.append((t_unison + j_p * 0.003, 4.0, m_p, v_p))

    # Sweeping golden Concert Harp upward glissando right after impact (31.02s .. 31.50s)
    gliss_notes = [50, 54, 57, 62, 64, 66, 69, 71, 74, 76, 78, 81, 86, 90, 93]
    for j_g, m_g in enumerate(gliss_notes):
        t_g = t_unison + 0.028 + j_g * 0.030
        harp_notes.append((t_g, 3.2, m_g, int(116 - j_g * 2.0)))
        harp_pans.append((t_g, -0.60 + 1.20 * (j_g / max(1, len(gliss_notes) - 1))))

    # Majestic Tubular Bells Cathedral Crown (GM Program 14) right on UNISON + subtle 2-WAVE touch!
    bells_notes: list[tuple[float, float, int, int]] = [
        (t_sym_2, 2.2, 62, 64),             # soft D4 bell accent on 2-WAVE
        (t_unison, 3.9, 50, 116),           # D3 deep cathedral chime
        (t_unison + 0.005, 3.9, 62, 122),   # D4 hero bell
        (t_unison + 0.010, 3.8, 69, 114),   # A4 radiant fifth
        (t_unison + 0.016, 3.8, 74, 118),   # D5 gleaming octave
    ]

    # Shimmering sympathetic brass/crystal cathedral overtone halo
    for f_sh, dt_sh, p_sh, g_sh in (
        (sa.midi_to_hz(50), 0.005,  0.00, 0.42),
        (sa.midi_to_hz(62), 0.012, -0.40, 0.44),
        (sa.midi_to_hz(69), 0.025,  0.40, 0.40),
        (sa.midi_to_hz(74), 0.045,  0.00, 0.36),
    ):
        mixer.add_event(
            foley.brass_bridge_shimmer(f_sh, dur_s=3.6, vel=0.96),
            t_unison + dt_sh, gain=g_sh, pan=p_sh, reverb_send=0.62,
        )

    # Extra radiant D5 / A5 / D6 / F#6 stereo handchime crown on unison
    for m_cr, dt_cr, p_cr, g_cr in (
        (62, 0.000, -0.50, 0.46),
        (69, 0.006,  0.50, 0.44),
        (74, 0.012, -0.30, 0.46),
        (81, 0.018,  0.30, 0.42),
        (86, 0.026, -0.15, 0.40),
        (90, 0.034,  0.15, 0.38),
    ):
        mixer.add_event(
            chimes.render_note(m_cr, duration_s=3.8),
            t_unison + dt_cr, gain=g_cr, pan=p_cr, reverb_send=0.60,
        )

    # -----------------------------------------------------------------------
    # 5) Velvety Symphonic Strings Bed (Hushed Cosmos -> Soaring D-Maj9 Unison!)
    # -----------------------------------------------------------------------
    strings_notes: list[tuple[float, float, int, int]] = [
        # Act 1 (0.4s .. 14.5s): ultra-soft luminous D-major pad tucked deep behind chimes
        (0.40, 14.3, 50, 34),   # D3
        (0.40, 14.3, 57, 32),   # A3
        (0.40, 14.3, 66, 28),   # F#4
        # Act 2 (14.4s .. 27.4s): warm expanding D6/9 resonance
        (14.45, 13.1, 38, 46),  # D2
        (14.45, 13.1, 50, 48),  # D3
        (14.45, 13.1, 57, 44),  # A3
        (14.45, 13.1, 64, 42),  # E4 (warm 9th!)
        (14.45, 13.1, 69, 42),  # A4
        # Act 3 Final Convergence Swell (27.2s .. 30.94s): rising goosebump anticipation!
        (27.20, 3.74, 38, 72),  # D2
        (27.20, 3.74, 50, 76),  # D3
        (27.20, 3.74, 57, 72),  # A3
        (27.20, 3.74, 66, 70),  # F#4
        (27.20, 3.74, 71, 66),  # B4
        (28.50, 2.44, 76, 78),  # E5 soaring upper shimmer!
        (29.85, 1.09, 81, 84),  # A5 breathtaking pre-unison ascent during the silent inhale!
        # PERFECT UNISON CATHEDRAL BLOOM (31.00s .. end): soaring D-major-9 + major-7 halo!
        (t_unison + 0.008, 4.5, 38, 114),  # D2
        (t_unison + 0.008, 4.5, 45, 108),  # A2
        (t_unison + 0.008, 4.5, 50, 114),  # D3
        (t_unison + 0.008, 4.5, 57, 108),  # A3
        (t_unison + 0.008, 4.5, 66, 110),  # F#4
        (t_unison + 0.008, 4.5, 74, 108),  # D5
        (t_unison + 0.008, 4.5, 76, 104),  # E5 (9th)
        (t_unison + 0.030, 4.4, 85, 84),   # C#6 delicate celestial major-7th halo!
    ]

    # Render Dry 32-bit Float FluidSynth Stems & Mix Into StudioMixer
    harp_pans.sort(key=lambda x: x[0])
    celesta_pans.sort(key=lambda x: x[0])
    piano_pedals.sort(key=lambda x: x[0])

    print(
        f"[sync_2d/audio] Rendering FluidSynth stems: "
        f"harp={len(harp_notes)}, celesta={len(celesta_notes)}, "
        f"piano={len(piano_notes)}, bells={len(bells_notes)}, strings={len(strings_notes)}",
        flush=True,
    )

    stem_harp = sa.render_fluidsynth_stem(
        harp_notes, total_stem_dur, program=46, pan_events=harp_pans, gain=0.70,
    )
    stem_celesta = sa.render_fluidsynth_stem(
        celesta_notes, total_stem_dur, program=8, pan_events=celesta_pans, gain=0.68,
    )
    stem_piano = sa.render_fluidsynth_stem(
        piano_notes, total_stem_dur, program=0, pedal_events=piano_pedals, gain=0.72, felt_warmth=False,
    )
    stem_bells = sa.render_fluidsynth_stem(
        bells_notes, total_stem_dur, program=14, gain=0.74,
    )
    stem_strings = sa.render_fluidsynth_stem(
        strings_notes, total_stem_dur, program=48, gain=0.62, felt_warmth=True,
    )

    mixer.add_stem(stem_harp, gain=0.62, reverb_send=0.44)
    mixer.add_stem(stem_celesta, gain=0.52, reverb_send=0.48)
    mixer.add_stem(stem_piano, gain=0.64, reverb_send=0.40)
    mixer.add_stem(stem_bells, gain=0.54, reverb_send=0.58)
    mixer.add_stem(stem_strings, gain=0.34, reverb_send=0.58)

    # -----------------------------------------------------------------------
    # 6) Crisp 65ms Micro-Breath Hush Right Before Unison Strike (30.93..30.996s)
    # -----------------------------------------------------------------------
    i0 = int(round((t_unison - 0.068) * SR))
    i1 = int(round((t_unison - 0.003) * SR))
    if 0 < i0 < i1 < mixer.n_buf:
        u = np.linspace(0.0, 1.0, i1 - i0, dtype=np.float64)
        duck = np.sin(math.pi * u) ** 1.3
        mixer.dry[i0:i1] *= (1.0 - 0.82 * duck)[:, None]
        mixer.wet_send[i0:i1] *= (1.0 - 0.85 * duck)[:, None]

    # Preserve massive climax headroom (only soft-limit extreme 99.95% instantaneous transients
    # so the 31.0s unison bloom erupts far above the delicate opening while loudnorm stays LINEAR!)
    for bus in (mixer.dry, mixer.sub):
        p999 = float(np.percentile(np.abs(bus), 99.95)) + 1e-12
        ceil_v = p999 * 1.35
        bus[:] = np.tanh(bus / ceil_v) * ceil_v

    # -----------------------------------------------------------------------
    # 7) Broadcast Mastering (-14.0 LUFS / -1.0 dBTP linear) + 320k MP3 Preview
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav=out_wav,
        reverb_preset="crystal_vault",
        rt60_s=2.45,
        predelay_ms=24.0,
        wet_gain=0.38,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.0,
        phone_bass_warmth=0.26,
        presence_db=1.3,
        end_fade_s=0.75,
    )

    if out_mp3 is not None:
        out_mp3.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(out_wav),
            "-c:a", "libmp3lame", "-b:a", "320k", "-ar", str(SR),
            str(out_mp3),
        ]
        subprocess.run(cmd, check=True)
        print(f"[sync_2d/audio] Exported 320k MP3 preview: {out_mp3}", flush=True)

    return qa


def main() -> None:
    sim_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/sync_2d/sim.npz")
    out_wav = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/sync_2d/sync_2d.wav")
    if len(sys.argv) > 3:
        out_mp3 = Path(sys.argv[3])
    else:
        out_mp3 = out_wav.with_name("sync_2d_preview.mp3")
    qa = build_audio(sim_path, out_wav, out_mp3)

    # Strict QA assertion matching studio broadcast spec
    assert abs(qa["output_i_lufs"] - (-14.0)) <= 0.4, f"LUFS out of spec: {qa['output_i_lufs']:.2f}"
    assert qa["output_tp_db"] <= -0.95, f"True peak out of spec: {qa['output_tp_db']:.2f}"
    assert qa["norm_type"] == "linear", f"Expected linear loudnorm, got {qa['norm_type']}"


if __name__ == "__main__":
    main()
