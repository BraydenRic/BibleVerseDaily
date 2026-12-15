"""Broadcast/ASMR 5-layer seamless-loop audio renderer for `orrery_v2`
("The Polyrhythm Planetary Orrery" — C-minor 9 / Eb-major 9 Interstellar-inspired horological chimes, 36.0s True Seamless Loop).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav> [preview.mp3]

Layers (100% loop-wrapped via `StudioMixer(..., loop_wrap=True)`):
  1. 3-Zone Spatial Dry FluidSynth Concert Harp (GM 46) — outer/mid/inner stereo separation with
     zero CC10 polyphony crosstalk; natural harp decay wrapping seamlessly past t=36.0s -> t=0.0s.
  2. Dry FluidSynth Celesta (GM 8) + Warm Felt Steinway Foundation (GM 0, `felt_warmth=True`) —
     crystalline watch-chime upper harmonics over rich concert bass gravitas (C2+C3 eclipse anchor).
  3. 24-Bit Stereo `vcsl/handchimes` Ethereal Halo + subtle `vsco2ce` Marimba walnut-case resonance
     (exact `roots.json` calibration, zero octave bug, native-range upper halo for low bass tracks).
  4. Tactile Swiss Horology ASMR Foley:
       - Optical sapphire meridian crystal micro-clink on every crossing
       - Whisper-delicate 4 Hz Swiss ruby-pallet tourbillon escapement tick-tock (144 ticks/36s = exact loop!)
         gently emerging during the breathless 2.25s final convergence (33.75s -> 36.00s)
       - Brushed rose-gold bridge sympathetic shimmer on geometric symmetries + pre-eclipse harmonic breath
       - Velvet mono sub-bass bloom (C2 = 65.4 Hz) on Unison Eclipse & Half-Cycle split!
  5. Midnight Hall true-stereo Abbey Road EQ convolution reverb + mobile-first broadcast mastering
     (-14.0 LUFS linear 2-pass loudnorm, -1.0 dBTP, mono <120 Hz, missing-fundamental bass exciter).
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import studio_audio as sa  # noqa: E402

SIM_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/orrery_v2/sim.npz")
OUT_WAV = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/orrery_v2/orrery_v2.wav")
OUT_MP3 = Path(sys.argv[3]) if len(sys.argv) > 3 else OUT_WAV.with_name(OUT_WAV.stem + "_preview.mp3")

d = np.load(SIM_PATH)
DUR = float(d["dur"])              # 36.0s exact loop
N_TRACKS = int(d["n_tracks"])      # 9
TRACK_MIDI = d["track_midi"]
TRACK_PAN = d["track_pan"]

HIT_T = d["hit_t"]
HIT_TRACK = d["hit_track"]
HIT_MIDI = d["hit_midi"]
HIT_MULT = d["hit_multiplicity"]
HIT_VEL = d["hit_vel"]

TAIL_S = 6.0                       # Full 6s wrap tail so 31.5..33.75s chimes + 2.8s reverb decay cleanly!
TOTAL_STEM_DUR = DUR + TAIL_S
ECLIPSE_OFFSET_S = 0.004           # 4ms inside Frame 0 -> sample 0 is 100% seamless wrapped tail (zero click!)

print(f"[orrery_v2/sound] Building 5-layer seamless-loop Horology audio ({DUR:.2f}s, {len(HIT_T)} hits)...", flush=True)


# ---------------------------------------------------------------------------
# Custom Horological Escapement Tick-Tock & Pre-Eclipse Sympathetic Swell
# ---------------------------------------------------------------------------

def synth_escapement_tick(rng: np.random.Generator, is_tick: bool = True, vel: float = 0.5) -> np.ndarray:
    """Delicate Swiss ruby-pallet horological escapement click (ultra-clean 10 ms mechanical micro-foley)."""
    n = int(0.022 * sa.SR)
    t = np.arange(n, dtype=np.float32) / sa.SR
    f_hi = 3450.0 if is_tick else 2980.0
    f_ov = 6820.0 if is_tick else 6040.0
    f_bd = 1380.0 if is_tick else 1210.0

    # Crisp ruby-on-steel impulse + tiny damped brass balance body
    imp = (
        0.55 * np.sin(2.0 * math.pi * f_hi * t + rng.uniform(0, 2 * math.pi)) * np.exp(-t * 420.0)
        + 0.30 * np.sin(2.0 * math.pi * f_ov * t + rng.uniform(0, 2 * math.pi)) * np.exp(-t * 620.0)
        + 0.22 * np.sin(2.0 * math.pi * f_bd * t + rng.uniform(0, 2 * math.pi)) * np.exp(-t * 240.0)
    )
    noise = rng.standard_normal(n).astype(np.float32)
    bp = butter(2, (2400.0, 7600.0), "band", fs=sa.SR, output="sos")
    click = sosfilt(bp, noise).astype(np.float32) * np.exp(-t * 540.0)
    atk = np.minimum(1.0, t / 0.0004)
    sig = (imp * 0.72 + click * 0.48) * atk
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.65 * vel).astype(np.float32)


def synth_convergence_breath(dur_s: float = 1.95, vel: float = 0.6) -> np.ndarray:
    """Whisper-soft sympathetic C-minor sapphire air shimmer swelling into the Unison Eclipse."""
    n = int(round(dur_s * sa.SR))
    t = np.arange(n, dtype=np.float32) / sa.SR
    u = t / dur_s
    # Smooth exponential swell peaking cleanly just before the end, then silky 25ms crossfade off
    env = (u ** 2.4) * np.minimum(1.0, (1.0 - u) / 0.018)
    freqs = (261.63, 311.13, 392.00, 587.33, 783.99)  # C4, Eb4, G4, D5, G5 (Cm9!)
    amps = (0.28, 0.22, 0.26, 0.14, 0.10)
    l = np.zeros(n, dtype=np.float32)
    r = np.zeros(n, dtype=np.float32)
    for idx, (f, a) in enumerate(zip(freqs, amps)):
        l += a * np.sin(2.0 * math.pi * (f * (1.0 - 0.0006)) * t + idx * 0.7)
        r += a * np.sin(2.0 * math.pi * (f * (1.0 + 0.0006)) * t + idx * 1.3 + 0.5)
    sig = np.stack([l, r], axis=1) * (env * vel * 0.35)[:, None]
    return sig.astype(np.float32)


# ---------------------------------------------------------------------------
# 1. Layer 1 & 2: 3-Zone Spatial Dry FluidSynth Concert Harp + Celesta + Felt Piano
# ---------------------------------------------------------------------------
harp_zones: list[list[tuple[float, float, int, int]]] = [[], [], []]     # 0=Left(0..2), 1=Mid(3..5), 2=Right(6..8)
celesta_zones: list[list[tuple[float, float, int, int]]] = [[], [], []]
felt_piano_notes: list[tuple[float, float, int, int]] = []

for i in range(len(HIT_T)):
    t_raw = float(HIT_T[i])
    k = int(HIT_TRACK[i])
    m = int(HIT_MIDI[i])
    mult = int(HIT_MULT[i])
    v = float(HIT_VEL[i])
    zone = 0 if k <= 2 else (1 if k <= 5 else 2)

    # Micro-offset for Eclipse unison (4ms base + tiny 1.3ms/track harp bloom inside Frame 0!)
    if t_raw < 1e-4:
        t0 = ECLIPSE_OFFSET_S + 0.0013 * k
    elif mult >= 5:
        t0 = t_raw + 0.0010 * k
    else:
        t0 = t_raw

    # Generous natural decay lengths (no artificial cutoff at 36s -> wraps seamlessly!)
    dur_harp = 4.8 if mult >= 9 else (3.8 if mult >= 5 else (3.2 if mult >= 3 else (2.5 - 0.08 * k)))
    v_harp = int(np.clip(round(v * (106.0 if mult >= 9 else (96.0 if mult >= 5 else 82.0))), 40, 114))
    harp_zones[zone].append((t0, dur_harp, m, v_harp))

    # Celesta crystalline sparkle on mid & upper tracks (k >= 2) plus symmetry chords!
    if k >= 2 or mult >= 5:
        dur_cel = 3.6 if mult >= 9 else (2.7 if mult >= 3 else 1.75)
        cel_scale = 88.0 if mult >= 9 else (80.0 if mult >= 5 else (72.0 if 31.4 <= t_raw <= 33.9 else 58.0))
        v_cel = int(np.clip(round(v * cel_scale), 30, 96))
        cel_pitch = m + (12 if (k <= 1 and mult >= 5) else 0)
        celesta_zones[zone].append((t0 + 0.003, dur_cel, cel_pitch, v_cel))

    # Felt Steinway Model D warm concert foundation on lower & middle tracks (k <= 4)!
    if k <= 4:
        dur_pf = 5.0 if mult >= 9 else (4.0 if mult >= 5 else 2.7)
        v_pf = int(np.clip(round(v * (92.0 if mult >= 9 else (82.0 if mult >= 5 else 62.0))), 32, 96))
        felt_piano_notes.append((t0, dur_pf, m, v_pf))

# Deep orchestral C2 + G2 velvet piano anchor on Unison Eclipse (t=0.004s) & soft C2 on Half-Cycle (t=18.0s)
felt_piano_notes.append((ECLIPSE_OFFSET_S, 5.4, 36, 94))          # C2 deep eclipse anchor
felt_piano_notes.append((ECLIPSE_OFFSET_S + 0.006, 5.0, 43, 80))  # G2 open fifth warmth
felt_piano_notes.append((18.000, 4.2, 36, 72))                    # C2 half-cycle gravity
felt_piano_notes.append((12.000, 3.2, 43, 58))                    # G2 triskelion warmth
felt_piano_notes.append((24.000, 3.2, 43, 58))                    # G2 mirror triskelion warmth

# Render dry 32-bit float FluidSynth stems (zero GM reverb/chorus!)
stem_harp_zones = [
    sa.render_fluidsynth_stem(notes, total_dur_s=TOTAL_STEM_DUR, program=46, gain=0.64)
    for notes in harp_zones
]
stem_cel_zones = [
    sa.render_fluidsynth_stem(notes, total_dur_s=TOTAL_STEM_DUR, program=8, gain=0.56)
    for notes in celesta_zones
]
stem_felt_piano = sa.render_fluidsynth_stem(
    felt_piano_notes,
    total_dur_s=TOTAL_STEM_DUR,
    program=0,
    gain=0.68,
    felt_warmth=True,
)

# ---------------------------------------------------------------------------
# 2. Assemble True Seamless-Loop StudioMixer (`loop_wrap=True`!)
# ---------------------------------------------------------------------------
mixer = sa.StudioMixer(duration_s=DUR, tail_s=TAIL_S, loop_wrap=True)
foley = sa.FoleySynth(seed=8802)
rng_f = np.random.default_rng(8802)

bank_chimes = sa.get_sample_bank("handchimes")
bank_marimba = sa.get_sample_bank("marimba")

# Helper to pan a stereo stem cleanly without crosstalk
def _add_panned_stem(stem: np.ndarray, gain: float, pan: float, reverb_send: float):
    pan_c = float(np.clip(pan, -0.85, 0.85))
    theta = (pan_c + 1.0) * (math.pi / 4.0)
    gl, gr = math.cos(theta) * math.sqrt(2.0), math.sin(theta) * math.sqrt(2.0)
    panned = np.stack([stem[:, 0] * gl, stem[:, 1] * gr], axis=1) * 0.86
    mixer.add_stem(panned, gain=gain, reverb_send=reverb_send)


# Mix FluidSynth concert layers with sculpted stereo width!
zone_pans = (-0.42, 0.0, +0.42)
for z_idx in range(3):
    _add_panned_stem(stem_harp_zones[z_idx], gain=0.72, pan=zone_pans[z_idx], reverb_send=0.42)
    _add_panned_stem(stem_cel_zones[z_idx],  gain=0.34, pan=zone_pans[z_idx] * 1.15, reverb_send=0.54)

mixer.add_stem(stem_felt_piano, gain=0.62, reverb_send=0.34)

# ---------------------------------------------------------------------------
# 3. Layer 3 & 4: Real 24-Bit Stereo `vcsl/handchimes` + Walnut Marimba + Sapphire Clinks
# ---------------------------------------------------------------------------
for i in range(len(HIT_T)):
    t_raw = float(HIT_T[i])
    k = int(HIT_TRACK[i])
    m = int(HIT_MIDI[i])
    mult = int(HIT_MULT[i])
    v = float(HIT_VEL[i])
    pan = float(TRACK_PAN[k])

    t0 = (ECLIPSE_OFFSET_S + 0.0014 * k) if t_raw < 1e-4 else (t_raw + (0.0010 * k if mult >= 5 else 0.0))

    # (a) 24-bit Stereo VCSL Handchimes Halo (stay inside native C4..C7 bank range!)
    ch_midi = m if m >= 60 else (m + 12)
    ch_dur = 4.2 if mult >= 9 else (3.5 if mult >= 5 else 2.8)
    ch_sig = bank_chimes.render_note(ch_midi, duration_s=ch_dur, fade_out_s=0.55)
    # Tame slightly on 9-note simultaneous eclipse so handchimes bloom silkily without overloading!
    ch_gain = (0.14 if mult >= 9 else (0.17 if mult >= 5 else 0.19)) * v * (0.68 if m < 60 else 1.0)
    mixer.add_event(ch_sig, t0 + 0.004, gain=ch_gain, pan=pan, reverb_send=0.62)

    # (b) Warm woody VSCO2 Marimba acoustic body tucked softly under outer bass/mid tracks (walnut case!)
    if k <= 4:
        mar = bank_marimba.render_note(m, duration_s=1.3, fade_out_s=0.22)
        mar_gain = (0.075 if mult >= 9 else 0.095) * v
        mixer.add_event(mar, t0, gain=mar_gain, pan=pan * 0.8, reverb_send=0.26)

    # (c) Tactile Sapphire Meridian Crystal Clink Micro-Foley!
    clink_hz = min(4600.0, max(1650.0, sa.midi_to_hz(m) * 4.5))
    clink = foley.glass_clink(freq_hz=clink_hz, vel=v)
    clink_gain = (0.016 if mult >= 9 else (0.022 if mult >= 3 else 0.026)) * v
    mixer.add_event(clink, max(0.0, t0 - 0.001), gain=clink_gain, pan=pan, reverb_send=0.16, itd_ms=0.20)

    # (d) Delicate pearl-on-brass micro-pluck impulse for crisp mobile-speaker transient definition
    pluck = foley.string_pluck_transient(sa.midi_to_hz(m), vel=v, material="crystal")
    pluck_gain = (0.016 if mult >= 9 else 0.024) * v
    mixer.add_event(pluck, max(0.0, t0 - 0.0015), gain=pluck_gain, pan=pan, reverb_send=0.10, itd_ms=0.18)

# ---------------------------------------------------------------------------
# 4. Swiss Tourbillon Escapement Tick-Tock (144 Exact Ticks / 36.0s = 4.0 Hz!)
# ---------------------------------------------------------------------------
N_TICKS = 144  # 36.0s / 0.25s = 144 exact ticks -> Frame 2160 wraps identically onto tick 0!
for idx_tk in range(N_TICKS):
    t_tk = idx_tk * (DUR / float(N_TICKS)) + 0.004  # Offset +4ms to stay clear of sample-0 splice!
    if t_tk >= DUR:
        t_tk -= DUR
    is_tick = (idx_tk % 2 == 0)
    # Whisper-subtle background horology pulse, rising clearly in presence during the final 2.4s approach!
    if t_tk >= 33.6:
        u_app = (t_tk - 33.6) / 2.4
        tk_gain = 0.012 + 0.025 * (u_app ** 1.35)
    elif t_tk <= 1.8:
        tk_gain = 0.008
    else:
        tk_gain = 0.0105
    tk_sig = synth_escapement_tick(rng_f, is_tick=is_tick, vel=0.75)
    tk_pan = -0.14 if is_tick else +0.14
    mixer.add_event(tk_sig, t_tk, gain=tk_gain, pan=tk_pan, reverb_send=0.12)

# ---------------------------------------------------------------------------
# 5. Sympathetic Rose-Gold Shimmer, Pre-Eclipse Air Breath & Velvet Sub-Bass Blooms!
# ---------------------------------------------------------------------------
# Pre-eclipse harmonic breath (34.05s -> 36.00s) melting straight into Frame 0 Eclipse!
breath = synth_convergence_breath(dur_s=1.94, vel=0.58)
mixer.add_event(breath, 34.05, gain=0.18, pan=0.0, reverb_send=0.55)

# Brushed rose-gold sympathetic bridge shimmers on iconic geometric alignments
for t_sym, midi_sym, g_sym in (
    (ECLIPSE_OFFSET_S + 0.012, 63, 0.055),  # Eclipse Eb4 shimmer
    (ECLIPSE_OFFSET_S + 0.018, 74, 0.045),  # Eclipse D5 9th halo
    (9.005,  63, 0.028),                    # Quarter-cycle Cm triad
    (12.005, 67, 0.032),                    # 3-Arm Triskelion Eb-maj7
    (18.005, 63, 0.042),                    # Half-Cycle Opposing Split Cm7
    (24.005, 67, 0.032),                    # Mirror 3-Arm Triskelion
    (27.005, 63, 0.028),                    # Three-Quarter Cm triad
):
    shim = foley.brass_bridge_shimmer(sa.midi_to_hz(midi_sym), dur_s=2.4, vel=0.80)
    mixer.add_event(shim, t_sym, gain=g_sym, pan=0.0, reverb_send=0.56)

# Felt hammer low resonance thump on major chord landmarks
mixer.add_event(foley.felt_hammer_thump(vel=0.90, base_hz=65.41), ECLIPSE_OFFSET_S, gain=0.075, pan=0.0, reverb_send=0.10)
mixer.add_event(foley.felt_hammer_thump(vel=0.68, base_hz=65.41), 18.000, gain=0.050, pan=0.0, reverb_send=0.10)

# Velvet Mono Sub-Bass Blooms (`to_sub=True` -> phase-coherent mono <120 Hz!)
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(36), dur_s=4.4, vel=0.96), ECLIPSE_OFFSET_S, gain=0.165, to_sub=True)
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(36), dur_s=2.8, vel=0.76), 18.000, gain=0.088, to_sub=True)
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(43), dur_s=2.2, vel=0.62), 12.000, gain=0.056, to_sub=True)
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(43), dur_s=2.2, vel=0.62), 24.000, gain=0.056, to_sub=True)

# ---------------------------------------------------------------------------
# 6. Midnight Hall Convolution Reverb + Linear -14 LUFS Mobile Master + 320k MP3 Preview
# ---------------------------------------------------------------------------
qa = mixer.master_and_export(
    OUT_WAV,
    reverb_preset="midnight_hall",
    rt60_s=2.85,
    predelay_ms=26.0,
    wet_gain=0.44,
    target_lufs=-14.0,
    true_peak_db=-1.0,
    target_lra=9.5,
    phone_bass_warmth=0.26,
    presence_db=1.35,
    end_fade_s=0.0,  # loop_wrap=True -> zero fade-out!
)

# Eliminate any sub-2ms non-periodic IIR/loudnorm filter edge step across the 36.0s -> 0.0s wrap boundary
# using a C1-continuous cubic Hermite bridge over 96 samples (2.0 ms — zero volume dip, zero click!).
final_y, final_sr = sf.read(str(OUT_WAV), always_2d=True, dtype="float64")
raw_seam_jump = float(np.max(np.abs(final_y[0] - final_y[-1])))
half_m = 48  # 1.0 ms on each side of the loop boundary (well before ECLIPSE_OFFSET_S = 4.0 ms!)
span = 2 * half_m
u_h = np.linspace(0.0, 1.0, span, dtype=np.float64)[:, None]
h00 = 2.0 * u_h**3 - 3.0 * u_h**2 + 1.0
h10 = u_h**3 - 2.0 * u_h**2 + u_h
h01 = -2.0 * u_h**3 + 3.0 * u_h**2
h11 = u_h**3 - u_h**2
p0 = final_y[-half_m - 1]
m0 = (final_y[-half_m - 1] - final_y[-half_m - 2]) * span
p1 = final_y[half_m]
m1 = (final_y[half_m + 1] - final_y[half_m]) * span
bridge = h00 * p0 + h10 * m0 + h01 * p1 + h11 * m1
final_y[-half_m:] = bridge[:half_m]
final_y[:half_m] = bridge[half_m:]
sf.write(str(OUT_WAV), final_y.astype(np.float32), final_sr, subtype="PCM_24")

seam_jump = float(np.max(np.abs(final_y[0] - final_y[-1])))
rms_start = float(np.sqrt(np.mean(final_y[: int(0.05 * final_sr)] ** 2)))
rms_end = float(np.sqrt(np.mean(final_y[-int(0.05 * final_sr) :] ** 2)))
print(
    f"[orrery_v2/sound] Seamless check: samples={len(final_y)} ({len(final_y)/final_sr:.4f}s) | "
    f"seam_jump={raw_seam_jump:.5f} -> {seam_jump:.6f} | rms_end={rms_end:.4f} -> rms_start={rms_start:.4f}",
    flush=True,
)

# Export 320 kbps MP3 preview for listening QA
subprocess.run(
    [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(OUT_WAV),
        "-c:a", "libmp3lame", "-b:a", "320k",
        str(OUT_MP3),
    ],
    check=True,
)
print(f"[orrery_v2/sound] Complete -> {OUT_WAV} & {OUT_MP3}", flush=True)
