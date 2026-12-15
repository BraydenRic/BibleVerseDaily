"""Broadcast/ASMR 5-layer organic wooden sanctuary audio renderer for `solstice_wave_v2`
("Solstice Harmonic Wave Sanctuary" — D Major9, 32.00s Seamless Loop @ 75 BPM, `loop_wrap=True`!).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Layers (100% frame-exact to `sim.npz` & mathematically loop-wrapped!):
  1. Warm 24-bit Stereo VSCO2 Marimba (exact roots.json pitch calibration — zero octave bug!):
     meditative single rosewood strokes in Act I -> warm resonant marimba octaves in Act II ->
     swirling spiral cascades in Act III -> radiant rolled Dmaj9 Crown chord & radial ripple echoes!
  2. Dry 32-bit Float FluidSynth Concert Harp (GM 46, `-R 0 -C 0`):
     spacious sunlit foundation chords in Act I -> flowing stereo diamond arpeggios in Act II ->
     swirling ascending spiral glissando into the Crown Apex -> lush Dmaj9 Climax bloom!
  3. Delicate FluidSynth Celesta (GM 8) + whisper-soft 24-bit Stereo VCSL Handchimes Halo:
     luminous sunlit upper sparkle on Act II peaks, Act III spiral ascent, and Climax shockwave.
  4. Tactile ASMR Micro-Foley (-16 to -26 dB):
     - Continuous warm rolling-marble-on-stone texture synced to exact 3D bronze sphere speed!
     - Warm low-passed ceramic/jade micro-clink on every struck jade/alabaster pillar!
     - Tactile hydraulic Crown Pillar thump + brushed-bronze 360-deg Halo shimmer at t=28.80s!
     - Mono velvet sub-bass D2 blooms on Act II, Act III vortex lock, and Crown Climax!
  5. Lush `wooden_chapel` true-stereo convolution reverb (`loop_wrap=True`) + iPhone-first
     mastering (-14.0 LUFS linear 2-pass loudnorm, -1.0 dBTP, missing-fundamental bass warmth).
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

SIM_PATH = Path(sys.argv[1])
OUT_WAV = Path(sys.argv[2])

d = np.load(SIM_PATH)
FPS = int(d["fps"])
BPM = float(d["bpm"])
BEAT_S = 60.0 / BPM
DUR = float(d["dur"])
N_FRAMES = int(d["n_frames"])

HIT_T = d["hit_t"]
HIT_MIDI = d["hit_midi"]
HIT_VEL = d["hit_vel"]
HIT_ROLE = d["hit_role"]
HIT_PAN = d["hit_pan"]

BASS_T = d["bass_t"]
BASS_DUR = d["bass_dur"]
BASS_NOTES = d["bass_notes"]
BASS_VEL = d["bass_vel"]

ORB_SPEED = d["orb_speed"]
T_ACT2 = float(d["t_act2"])
T_ACT3 = float(d["t_act3"])
T_CLIMAX = float(d["t_climax"])

TAIL_S = 4.0
TOTAL_STEM_DUR = DUR + TAIL_S

print(f"[solstice_wave_v2/sound] Building 5-layer sunlit wooden sanctuary audio ({DUR:.2f}s, loop_wrap=True)...", flush=True)

rng = np.random.default_rng(2026)

# ---------------------------------------------------------------------------
# 1. Layer 2: Dry FluidSynth Concert Harp (GM 46) — Architectural Arpeggios & Chords
# ---------------------------------------------------------------------------
harp_notes: list[tuple[float, float, int, int]] = []
harp_pans: list[tuple[float, float]] = []

# Soft rolled sanctuary foundation chords on every bar/harmonic change
for i in range(len(BASS_T)):
    t0 = float(BASS_T[i])
    dur_c = min(3.4, float(BASS_DUR[i]) + 0.5)
    vel = float(BASS_VEL[i])
    notes = [int(m) for m in BASS_NOTES[i] if m > 0]
    # Keep harp bass warm and clear (shift very low D2/E2 up an octave for crisp harp body; sub handles D2!)
    for j, m in enumerate(notes):
        hm = m + 12 if m < 45 else m
        v_midi = int(np.clip(round(vel * (74.0 if t0 < T_ACT2 else 88.0)), 42, 92))
        pan = -0.28 + 0.28 * j
        harp_pans.append((max(0.0, t0 + 0.022 * j - 0.004), pan))
        harp_notes.append((t0 + 0.022 * j, dur_c, hm, v_midi))

# Flowing Act II & Act III harmonic harp ribbons weaving beneath the surfing sphere!
ARP_BARS: list[tuple[float, list[int], float, float]] = [
    # (start_beat, arpeggio_pitches_8_or_16, step_beats, base_vel)
    # Act II: graceful 8th-note sunlit arpeggios
    (12.0, [50, 57, 62, 64, 66, 69, 74, 69], 0.50, 0.56),  # Bar 4: Dmaj9
    (16.0, [54, 61, 66, 69, 59, 66, 69, 74], 0.50, 0.58),  # Bar 5: F#m11 -> Bm9
    (20.0, [55, 62, 66, 71, 57, 64, 67, 74], 0.50, 0.62),  # Bar 6: Gmaj9 -> A9sus4
    # Act III: swirling spiral harp ribbons accelerating into the vortex!
    (24.0, [50, 55, 62, 66, 71, 66, 62, 57, 50, 57, 64, 66, 69, 73, 76, 69], 0.25, 0.62),  # Bar 7: Gmaj9/D -> A6/D
    (28.0, [59, 62, 66, 69, 74, 69, 66, 62, 55, 62, 66, 71, 74, 78, 74, 71], 0.25, 0.66),  # Bar 8: Bm9 -> Gmaj9
    # Bar 9: thrilling sweeping harp crescendo rising straight to the apex!
    (32.0, [52, 59, 64, 67, 71, 74, 76, 79, 57, 64, 69, 73, 76, 79, 81, 85], 0.25, 0.72),  # Bar 9: Em11 -> A13sus4
]

for start_b, pitches, step_b, bvel in ARP_BARS:
    n_p = len(pitches)
    for k, m in enumerate(pitches):
        t0 = (start_b + k * step_b) * BEAT_S
        # Smooth stereo sweep following the standing wave / tightening spiral
        u = k / max(1, n_p - 1)
        if start_b >= 24.0:
            # Swirling vortex pan narrowing smoothly toward center at climax!
            tight = max(0.08, 1.0 - max(0.0, (t0 - T_ACT3) / (T_CLIMAX - T_ACT3)) * 0.78)
            pan = float(0.54 * tight * math.sin(2.0 * math.pi * u * 1.5))
        else:
            pan = float(-0.46 + 0.92 * u)
        vel_h = sa.humanize_velocity(bvel, 1.0 + 0.14 * u, 1.06 if k % 4 == 0 else 0.96, 0.03, rng)
        v_midi = int(np.clip(round(vel_h * 98.0), 40, 96))
        harp_pans.append((max(0.0, t0 - 0.003), pan))
        harp_notes.append((t0, 1.65, m, v_midi))

# Glistening pre-climax apex harp sweep (28.44s -> 28.70s) leaving a crisp 100ms breath before Crown Impact!
for k, m in enumerate((73, 76, 78, 81, 83, 85)):
    t_sw = T_CLIMAX - 0.36 + k * 0.044
    harp_pans.append((max(0.0, t_sw - 0.002), -0.20 + 0.08 * k))
    harp_notes.append((t_sw, 1.8, m, 74 + k * 4))

# CLIMAX RADIANT Dmaj9 CONCERT HARP CHORD ROLL (t = 28.80s!)
CLIMAX_HARP = [50, 57, 62, 64, 66, 69, 73, 74, 76, 78, 81, 86]
for k, m in enumerate(CLIMAX_HARP):
    t_c = T_CLIMAX + k * 0.015
    pan_c = -0.42 + 0.84 * (k / max(1, len(CLIMAX_HARP) - 1))
    harp_pans.append((max(0.0, t_c - 0.002), pan_c))
    harp_notes.append((t_c, 3.8, m, int(np.clip(96 + k * 2, 90, 114))))

# Gentle settling harp cadence notes at 30.40s & 31.20s guiding smoothly back into Bar 1 Dmaj9!
for t_ex, m_ex, pan_ex, v_ex in (
    (30.40, 69, -0.22, 64),
    (30.44, 76, +0.22, 62),
    (31.20, 66, -0.14, 58),
    (31.24, 69, +0.14, 56),
):
    harp_pans.append((t_ex - 0.003, pan_ex))
    harp_notes.append((t_ex, 2.2, m_ex, v_ex))

# Add delicate harp shadow plucks on Act I melody beats so Act I feels cohesive with Act II
for i in range(len(HIT_T)):
    if int(HIT_ROLE[i]) == 0:
        t0 = float(HIT_T[i])
        m = int(HIT_MIDI[i])
        v = float(HIT_VEL[i])
        harp_pans.append((max(0.0, t0 - 0.003), float(HIT_PAN[i]) * 0.85))
        harp_notes.append((t0 + 0.004, 1.85, m, int(np.clip(round(v * 74.0), 38, 72))))

stem_harp = sa.render_fluidsynth_stem(
    harp_notes,
    total_dur_s=TOTAL_STEM_DUR,
    program=46,          # Orchestral Concert Harp (dry 32-bit float!)
    pan_events=harp_pans,
    gain=0.64,
    felt_warmth=False,
)

# ---------------------------------------------------------------------------
# 2. Layer 3: Delicate FluidSynth Celesta (GM 8) — Sunlit Upper Sparkle!
# ---------------------------------------------------------------------------
cel_notes: list[tuple[float, float, int, int]] = []
cel_pans: list[tuple[float, float]] = []

for i in range(len(HIT_T)):
    role = int(HIT_ROLE[i])
    t0 = float(HIT_T[i])
    m = int(HIT_MIDI[i])
    v = float(HIT_VEL[i])
    pan = float(HIT_PAN[i])

    # Act I: whisper-soft sparkle only on peak F#5/E5 sunlit crests
    if role == 0 and m >= 76:
        cel_pans.append((max(0.0, t0 - 0.003), pan * 0.7))
        cel_notes.append((t0 + 0.006, 1.6, m, int(np.clip(round(v * 58.0), 34, 56))))
    # Act II: delicate sparkle on upper standing-wave crests (m >= 74)
    elif role == 1 and m >= 74:
        cel_pans.append((max(0.0, t0 - 0.003), pan * 0.85))
        cel_notes.append((t0 + 0.005, 1.7, m, int(np.clip(round(v * 70.0), 42, 72))))
    # Act III: shimmering spiral sparkle building gracefully into the Crown Apex
    elif role == 2 and m >= 71:
        p3 = max(0.0, min(1.0, (t0 - T_ACT3) / (T_CLIMAX - T_ACT3)))
        cel_pans.append((max(0.0, t0 - 0.003), pan))
        cel_notes.append((t0 + 0.004, 1.5, m, int(np.clip(round(v * (62.0 + 26.0 * p3)), 44, 88))))
    # Climax & Radial Shockwave rings: radiant celesta crest!
    elif role == 3:
        if abs(t0 - T_CLIMAX) < 0.05:
            for j, cm in enumerate((74, 78, 81, 85, 86)):
                cel_pans.append((max(0.0, t0 + 0.012 * j - 0.002), -0.36 + 0.18 * j))
                cel_notes.append((t0 + 0.012 * j, 3.0, cm, 84))
        else:
            # Radial shockwave ring shimmer on both left & right symmetrically!
            ring_pan = min(0.76, 0.25 + (t0 - T_CLIMAX) * 0.52)
            cel_pans.append((max(0.0, t0 - 0.002), -ring_pan))
            cel_notes.append((t0, 2.0, m, int(np.clip(round(v * 82.0), 48, 80))))
            cel_pans.append((max(0.0, t0 + 0.014 - 0.002), +ring_pan))
            cel_notes.append((t0 + 0.014, 2.0, m, int(np.clip(round(v * 76.0), 44, 74))))

stem_celesta = sa.render_fluidsynth_stem(
    cel_notes,
    total_dur_s=TOTAL_STEM_DUR,
    program=8,           # Celesta (silky crystalline warmth!)
    pan_events=cel_pans,
    gain=0.58,
)

# ---------------------------------------------------------------------------
# 3. Assemble Multi-Bus StudioMixer (`loop_wrap=True`!) + Real 24-Bit Samples + Foley
# ---------------------------------------------------------------------------
mixer = sa.StudioMixer(duration_s=DUR, tail_s=TAIL_S, loop_wrap=True)
foley = sa.FoleySynth(seed=2026)
bank_marimba = sa.get_sample_bank("marimba")
bank_chimes = sa.get_sample_bank("handchimes")

# Add dry FluidSynth Concert Harp & Celesta stems
mixer.add_stem(stem_harp,    gain=0.62, reverb_send=0.46)
mixer.add_stem(stem_celesta, gain=0.25, reverb_send=0.58)

# Pre-build warm ceramic/jade low-pass filter so glass_clink sounds like sculpted jade & alabaster!
sos_jade_lp = butter(2, 4600.0, "low", fs=sa.SR, output="sos")
sos_stone_bp = butter(3, (520.0, 2050.0), "band", fs=sa.SR, output="sos")


def _jade_clink(freq_hz: float, vel: float) -> np.ndarray:
    """Warm sculpted Celadon Jade / Carved Alabaster ceramic micro-tap (zero harsh glass ping!)."""
    raw = foley.glass_clink(freq_hz=min(3200.0, max(1100.0, freq_hz * 2.4)), vel=vel)
    warm = sosfilt(sos_jade_lp, raw).astype(np.float32)
    # Soft resonant stone body tap
    body = foley.string_pluck_transient(freq_hz=freq_hz, vel=vel, material="harp")
    n = min(len(warm), len(body))
    out = warm.copy()
    out[:n] = out[:n] * 0.72 + body[:n] * 0.36
    return out


# Layer 1A: Warm Rosewood VSCO2 Marimba Bass Pillars on chord changes!
for i in range(len(BASS_T)):
    t0 = float(BASS_T[i])
    v = float(BASS_VEL[i])
    notes = [int(m) for m in BASS_NOTES[i] if m > 0]
    for j, m in enumerate(notes[:2]):
        # Keep inside VSCO2's warm resonant native marimba bass range (>= F2 = 41)
        mm = m + 12 if m < 43 else m
        mar_b = bank_marimba.render_note(mm, duration_s=2.6, fade_out_s=0.38)
        pan_b = -0.18 if j == 0 else +0.18
        mixer.add_event(mar_b, t0 + 0.010 * j, gain=0.20 * v, pan=pan_b, reverb_send=0.34)
    # Whisper-soft wooden mallet thump grounding the chord root
    thump = foley.felt_hammer_thump(vel=v * 0.75, base_hz=92.0)
    mixer.add_event(thump, max(0.0, t0 - 0.002), gain=0.042 * v, pan=0.0, reverb_send=0.10)

# Layer 1B: Hero 24-Bit Stereo VSCO2 Marimba Strikes + Jade/Alabaster Micro-Foley!
for i in range(len(HIT_T)):
    t0 = float(HIT_T[i])
    m = int(HIT_MIDI[i])
    v = float(HIT_VEL[i])
    role = int(HIT_ROLE[i])
    pan = float(HIT_PAN[i]) * 0.78

    # Expressive micro-humanization on velocity
    vh = sa.humanize_velocity(v, 1.0, 1.0, 0.025, rng)

    if role == 3 and abs(t0 - T_CLIMAX) < 0.05:
        # CLIMAX CROWN IMPACT: Radiant rolled Dmaj9 wooden sanctuary marimba chord!
        crown_chord = [50, 57, 62, 64, 66, 69, 73, 74, 78, 81]
        for k, cm in enumerate(crown_chord):
            mar_c = bank_marimba.render_note(cm, duration_s=3.5, fade_out_s=0.55)
            pan_c = -0.38 + 0.76 * (k / max(1, len(crown_chord) - 1))
            mixer.add_event(mar_c, t0 + 0.008 * k, gain=0.26, pan=pan_c, reverb_send=0.48, itd_ms=0.14)
        # Sacred ethereal 24-bit stereo VCSL Handchimes halo floating warmly over the Dmaj9 Crown!
        for k, hm in enumerate((62, 66, 69, 74, 76)):
            hc = bank_chimes.render_note(hm, duration_s=3.8, fade_out_s=0.65)
            mixer.add_event(hc, t0 + 0.018 * k, gain=0.125, pan=-0.30 + 0.15 * k, reverb_send=0.68)
        # Deep tactile Crown Pillar hydraulic press thump + warm stone tap + bronze halo ring!
        thump_c = foley.felt_hammer_thump(vel=1.0, base_hz=82.0)
        mixer.add_event(thump_c, max(0.0, t0 - 0.002), gain=0.130, pan=0.0, reverb_send=0.18)
        clink_c = _jade_clink(sa.midi_to_hz(74), vel=0.95)
        mixer.add_event(clink_c, t0, gain=0.074, pan=0.0, reverb_send=0.28)
        continue

    if role == 3:
        # Symmetric Radial Shockwave Ring Echoes (expanding cleanly left & right across courtyard!)
        ring_pan = min(0.64, 0.20 + (t0 - T_CLIMAX) * 0.44)
        mar_r = bank_marimba.render_note(m, duration_s=2.4, fade_out_s=0.40)
        mixer.add_event(mar_r, t0, gain=0.22 * vh, pan=-ring_pan, reverb_send=0.52, itd_ms=0.20)
        mixer.add_event(mar_r, t0 + 0.011, gain=0.20 * vh, pan=+ring_pan, reverb_send=0.52, itd_ms=0.20)
        # Gentle handchime ring echo
        hc_r = bank_chimes.render_note(m - 12 if m >= 84 else m, duration_s=2.6, fade_out_s=0.50)
        mixer.add_event(hc_r, t0 + 0.008, gain=0.055 * vh, pan=0.0, reverb_send=0.66)
        clink_r = _jade_clink(sa.midi_to_hz(m), vel=vh * 0.72)
        mixer.add_event(clink_r, t0, gain=0.036 * vh, pan=-ring_pan * 0.8, reverb_send=0.22)
        mixer.add_event(clink_r, t0 + 0.012, gain=0.034 * vh, pan=+ring_pan * 0.8, reverb_send=0.22)
        continue

    # Standard Surfing Bronze Sphere Strikes (Acts I, II, III, and Reset Exhale)
    dur_n = 2.2 if role in (0, 4) else (1.8 if role == 1 else 1.4)
    mar = bank_marimba.render_note(m, duration_s=dur_n, fade_out_s=0.28)
    mar_gain = (0.34 if role == 0 else (0.36 if role == 1 else (0.35 if role == 2 else 0.28))) * vh
    mixer.add_event(mar, t0, gain=mar_gain, pan=pan, reverb_send=0.38, itd_ms=0.18)

    # Act II & Act III: Warm rosewood marimba lower octave doubling (rich organic wooden luxury!)
    if role in (1, 2) and m >= 62:
        mar_oct = bank_marimba.render_note(m - 12, duration_s=dur_n + 0.3, fade_out_s=0.32)
        oct_gain = (0.19 if role == 1 else 0.21) * vh
        mixer.add_event(mar_oct, t0 + 0.007, gain=oct_gain, pan=pan * 0.72, reverb_send=0.34)

    # Tactile ASMR Jade/Alabaster Pillar Strike Micro-Clink (1.5ms pre-attack for physical snap!)
    clink = _jade_clink(sa.midi_to_hz(m), vel=vh)
    clink_g = (0.044 if role == 0 else (0.048 if role == 1 else 0.050)) * vh
    mixer.add_event(clink, max(0.0, t0 - 0.0015), gain=clink_g, pan=pan, reverb_send=0.16, itd_ms=0.20)

# Layer 4A: Continuous Tactile Rolling-Marble-on-Stone ASMR Bed synced to exact 3D orb speed!
# Silence smoothly during the brief 0.34s apex hop & stationary climax press so physics is 100% honest!
t_fr = np.arange(N_FRAMES, dtype=np.float32) / FPS
speed_shaped = np.clip(ORB_SPEED / 1.35, 0.0, 1.15).astype(np.float32)
# Mute rolling contact cleanly during apex airborne hop [28.46..28.80s] and stationary hold [28.80..29.45s]
hop_mute = np.where((t_fr >= T_CLIMAX - 0.34) & (t_fr <= T_CLIMAX + 0.65), 0.0, 1.0).astype(np.float32)
# Smooth mute transitions over 6 frames (100ms)
from scipy.ndimage import gaussian_filter1d  # noqa: E402
hop_mute = gaussian_filter1d(hop_mute, sigma=3.0, mode="wrap")
speed_contact = speed_shaped * hop_mute

roll_raw = foley.rolling_marble(speed_contact, FPS, surface="stone")
# Warm stone bandpass shaping so it sounds like smooth brushed bronze gliding over carved alabaster & jade!
roll_warm = sosfilt(sos_stone_bp, roll_raw, axis=0).astype(np.float32)
# Subtle periodic crossfade on rolling texture boundaries so loop seam has zero discontinuity
xf = int(0.05 * sa.SR)
fade_in = np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
roll_warm[:xf] *= fade_in
roll_warm[-xf:] *= fade_in[::-1]
mixer.add_stem(roll_warm, gain=0.215, reverb_send=0.18)

# Layer 4B: Diegetic Bronze Halo Completion Shimmer (t = 28.68s) + Velvet Sub-Bass Blooms!
halo_shimmer = foley.brass_bridge_shimmer(sa.midi_to_hz(74), dur_s=2.6, vel=0.82)
mixer.add_event(halo_shimmer, T_CLIMAX - 0.16, gain=0.064, pan=0.0, reverb_send=0.62)

# Warm Mono Velvet Sub-Bass Blooms (D2 = 73.42 Hz) at major architectural landmarks!
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=2.8, vel=0.68), T_ACT2, gain=0.082, to_sub=True)
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=3.0, vel=0.78), T_ACT3, gain=0.095, to_sub=True)
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=3.6, vel=0.98), T_CLIMAX, gain=0.160, to_sub=True)

# ---------------------------------------------------------------------------
# 4. Lush `wooden_chapel` Convolution Reverb (`loop_wrap=True`) + Mobile Broadcast Master!
# ---------------------------------------------------------------------------
qa = mixer.master_and_export(
    OUT_WAV,
    reverb_preset="wooden_chapel",
    rt60_s=2.0,
    predelay_ms=22.0,
    wet_gain=0.40,
    target_lufs=-14.0,
    true_peak_db=-1.0,
    target_lra=9.0,
    phone_bass_warmth=0.22,
    presence_db=1.25,
)

# Generate 320 kbps MP3 preview alongside WAV for rapid QA listening!
mp3_path = OUT_WAV.with_name(OUT_WAV.stem + "_preview.mp3")
subprocess.run(
    [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(OUT_WAV),
        "-c:a", "libmp3lame", "-b:a", "320k",
        str(mp3_path),
    ],
    check=True,
)
print(f"[solstice_wave_v2/sound] Complete -> {OUT_WAV} & {mp3_path}", flush=True)
