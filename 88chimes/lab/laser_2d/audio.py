"""Pure Crystalline Optical Sound Design & Linear -14 LUFS Master for `laser_2d`.

Run:
    /home/lm1/rifeenv/bin/python audio.py [sim.npz] [out.wav] [preview.mp3]

Defaults:
    sim.npz     -> /home/lm1/88lab/laser_2d/sim.npz
    out.wav     -> /home/lm1/88lab/laser_2d/laser_2d.wav
    preview.mp3 -> /home/lm1/88lab/laser_2d/laser_2d_preview.mp3

Musical & Sonic Architecture (D minor 9 -> Radiant D Major 9):
  1. Mirror Wall Reflections: Custom glass-harp / synth-bell harmonic plucks + stereo Celesta
     climbing across rising pentatonic / minor-9th registers as beam count multiplies (1 -> 24),
     with smooth polyphony voice-thinning so dense webs sparkle like crystalline arpeggios!
  2. Prism Splits (Prisms #1-#6): Shimmering high-frequency crystal triad chimes (real 24-bit
     stereo handchimes + glockenspiel + Concert Harp + harmonic shimmer).
  3. Core Siege (16.4s - 30.0s): Rising phase-coherent sub-harmonic optical energy hum that
     intensifies as core shield drops 100% -> 0%, layered with crackling crystal impact hits.
  4. Mandala Lock & Shatter (28.45s - 35.0s): 6-prism harmonic alignment swell -> crisp 115ms
     optical vacuum breath -> massive crystal-shatter chord burst + deep sub drop + cascading
     glass shards + radiant D-Major-9 resolution gracefully fading out.
  5. Mastered strictly via FFmpeg 2-pass linear `loudnorm=I=-14:TP=-1:LRA=9:linear=true`.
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

# Event enums matching sim.py
EV_EMIT = 0
EV_WALL = 1
EV_PRISM_SPLIT = 2
EV_CORE_HIT = 3
EV_MANDALA_LOCK = 4
EV_SHATTER = 5


# ---------------------------------------------------------------------------
# Custom Pure Crystalline Optical Synthesis Primitives
# ---------------------------------------------------------------------------

def synth_glass_harp_pluck(
    freq_hz: float,
    dur_s: float = 0.72,
    vel: float = 0.85,
    brightness: float = 0.55,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Luminous stereo glass-harp / crystal synth-bell pluck with silky harmonic bloom."""
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    r = rng if rng is not None else np.random.default_rng(88)

    # Pure glass-harp harmonic series + delicate crystalline bell overtone (2.756x)
    partials = [
        (1.000, 1.00, 4.6),
        (2.000, 0.36 + 0.16 * brightness, 7.8),
        (2.756, 0.12 + 0.14 * brightness, 14.5),
        (3.002, 0.16 + 0.12 * brightness, 11.2),
        (4.004, 0.08 + 0.10 * brightness, 18.0),
    ]
    l = np.zeros(n, dtype=np.float32)
    r_ch = np.zeros(n, dtype=np.float32)
    for ratio, amp, dec in partials:
        f = freq_hz * ratio
        if f >= 16500.0:
            continue
        ph = float(r.uniform(0.0, 2.0 * math.pi))
        detune = 1.0012 if ratio > 1.5 else 1.0006
        env = np.exp(-t * dec)
        l += amp * np.sin(2.0 * math.pi * f * t + ph) * env
        r_ch += amp * np.sin(2.0 * math.pi * (f * detune) * t + ph + 0.38) * env

    # Razor-clean 4ms glass-rim attack ping (zero dull click, pure optical sheen)
    atk = 1.0 - np.exp(-t / 0.0022)
    ping = sosfilt(
        butter(2, (min(9000.0, max(1800.0, freq_hz * 2.0)), 12500.0), "band", fs=SR, output="sos"),
        r.standard_normal((n, 2)).astype(np.float32),
        axis=0,
    ).astype(np.float32)
    ping *= (np.minimum(1.0, t / 0.0006) * np.exp(-t * 175.0))[:, None]

    sig = np.stack([l, r_ch], axis=1) * (atk[:, None] * 0.88) + ping * (0.16 + 0.12 * brightness)
    fade = min(n, int(0.08 * SR))
    if fade > 1:
        sig[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.85 * vel).astype(np.float32)


def synth_prism_shimmer_burst(
    root_hz: float,
    dur_s: float = 1.35,
    vel: float = 0.90,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """High-frequency sparkling crystalline refraction cascade when a prism splits a laser."""
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    r = rng if rng is not None else np.random.default_rng(108)

    # Shimmering optical refraction overtones (octave, 12th, double octave, major 9th!)
    ratios = (1.0, 1.500, 2.000, 2.250, 3.000, 4.000)
    l = np.zeros(n, dtype=np.float32)
    r_ch = np.zeros(n, dtype=np.float32)
    for idx, rat in enumerate(ratios):
        f = root_hz * rat
        if f >= 16500.0:
            continue
        delay_s = idx * 0.011
        tu = np.maximum(0.0, t - delay_s)
        gate = (t >= delay_s).astype(np.float32)
        env = gate * (1.0 - np.exp(-tu / 0.004)) * np.exp(-tu * (2.6 + 0.85 * idx))
        amp = 0.45 / (1.0 + 0.35 * idx)
        # Subtle sparkling stereo shimmer beating
        pan_w = 0.5 + 0.42 * (1.0 if idx % 2 == 0 else -1.0)
        wave_l = np.sin(2.0 * math.pi * f * tu + 0.2 * idx)
        wave_r = np.sin(2.0 * math.pi * (f * 1.0018) * tu + 0.9 + 0.2 * idx)
        l += amp * wave_l * env * pan_w
        r_ch += amp * wave_r * env * (1.0 - pan_w)

    # Delicate crystalline prism air-sparkle
    air = sosfilt(
        butter(2, (5200.0, 13800.0), "band", fs=SR, output="sos"),
        r.standard_normal((n, 2)).astype(np.float32),
        axis=0,
    ).astype(np.float32)
    air *= (np.minimum(1.0, t / 0.004) * np.exp(-t * 14.0))[:, None]

    sig = np.stack([l, r_ch], axis=1) + air * 0.14
    fade = min(n, int(0.18 * SR))
    sig[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.88 * vel).astype(np.float32)


def synth_core_shield_impact(
    tension: float,
    vel: float = 0.90,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Crackling optical laser impact + ruby crystal shield ping + tight low-mid energy pulse."""
    dur_s = 0.28
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    r = rng if rng is not None else np.random.default_rng(77)

    # Tight energy thump (128 -> 56 Hz) rising subtly with tension
    f0 = 122.0 + 36.0 * tension
    f_end = 56.0 + 10.0 * tension
    f = f_end + (f0 - f_end) * np.exp(-t * 44.0)
    thump = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 17.0)

    # Crystalline shield fracture crackle (2.4 - 9.5 kHz)
    noise = r.standard_normal((n, 2)).astype(np.float32)
    crackle = sosfilt(butter(2, (2400.0, 9500.0), "band", fs=SR, output="sos"), noise, axis=0).astype(np.float32)
    crackle *= (np.minimum(1.0, t / 0.0006) * np.exp(-t * 68.0))[:, None]

    # Resonant ruby crystal ring rising in pitch as shield integrity drops!
    fc = 1320.0 + 780.0 * tension
    ring_l = np.sin(2.0 * math.pi * fc * t) * np.exp(-t * 24.0)
    ring_r = np.sin(2.0 * math.pi * (fc * 1.008) * t + 0.5) * np.exp(-t * 24.0)
    ring = np.stack([ring_l, ring_r], axis=1)

    sig = thump[:, None] * 0.65 + crackle * 0.72 + ring * 0.44
    sig *= np.minimum(1.0, t / 0.0008)[:, None]
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.86 * vel).astype(np.float32)


def synth_rising_core_hum(
    core_hp_per_frame: np.ndarray,
    fps: int,
    t_shatter: float,
    dur_s: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Continuous rising sub-harmonic energy hum & upper crystalline shimmer synced to core HP drop.

    Returns (sub_mono_stereo, upper_harmonic_stereo) covering `dur_s`.
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    fr_idx = np.clip(t * fps, 0.0, len(core_hp_per_frame) - 1.0)
    hp = np.interp(fr_idx, np.arange(len(core_hp_per_frame)), core_hp_per_frame.astype(np.float64))

    # Energy intensity ramps smoothly as shield drops 100% -> 1% (0.0 before 16.2s, drops cleanly at shatter!)
    dmg = np.clip((100.0 - hp) / 99.0, 0.0, 1.0)
    # Gentle pre-siege warm optical bed (subtle presence so transition at 16.4s is seamless)
    siege_gate = np.clip((t - 15.6) / 1.4, 0.0, 1.0)
    shatter_cut = 1.0 - np.clip((t - (t_shatter - 0.015)) / 0.025, 0.0, 1.0)
    env = (0.08 * siege_gate + 0.92 * (dmg ** 1.15)) * siege_gate * shatter_cut

    # Subtle accelerating harmonic pulse (3.0 Hz -> 9.5 Hz) as core approaches critical!
    pulse_freq = 2.8 + 6.8 * (dmg ** 1.6)
    pulse_phase = 2.0 * math.pi * np.cumsum(pulse_freq) / SR
    trem = 1.0 - (0.14 + 0.16 * dmg) * (0.5 - 0.5 * np.cos(pulse_phase))

    # Fundamental rises gently from D2 (73.42 Hz) with D1 sub (36.71 Hz) + slight critical pitch bend (+1.2%)
    bend = 1.0 + 0.018 * (dmg ** 2.8)
    ph1 = 2.0 * math.pi * np.cumsum(36.708 * bend) / SR
    ph2 = 2.0 * math.pi * np.cumsum(73.416 * bend) / SR
    ph3 = 2.0 * math.pi * np.cumsum(110.00 * bend) / SR

    sub_wave = (0.48 * np.sin(ph1) + 0.42 * np.sin(ph2) + 0.10 * np.sin(ph3)) * env * trem
    sub_st = np.stack([sub_wave, sub_wave], axis=1).astype(np.float32)

    # Shimmering stereo crystalline fifth/ninth upper resonance (D4 293.66, A4 440, E5 659.25 Hz)
    ph_u1 = 2.0 * math.pi * np.cumsum(293.665 * bend) / SR
    ph_u2 = 2.0 * math.pi * np.cumsum(440.000 * bend) / SR
    ph_u3 = 2.0 * math.pi * np.cumsum(659.255 * bend) / SR
    u_env = (dmg ** 1.45) * siege_gate * shatter_cut * trem
    ul = (0.45 * np.sin(ph_u1) + 0.35 * np.sin(ph_u2 + 0.4) + 0.20 * np.sin(ph_u3 + 1.1)) * u_env
    ur = (0.45 * np.sin(ph_u1 * 1.001 + 0.7) + 0.35 * np.sin(ph_u2 * 0.999 + 1.4) + 0.20 * np.sin(ph_u3 * 1.0015 + 2.0)) * u_env
    upper_st = np.stack([ul, ur], axis=1).astype(np.float32)
    return sub_st, upper_st


def synth_shatter_sub_drop(dur_s: float = 2.4, vel: float = 0.92) -> np.ndarray:
    """Deep cinema D1/D2 sub-bass bloom & crisp chest punch for CORE SHATTERED."""
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Smooth pitch dive 118 Hz -> 36.7 Hz (D1!) with warm 2nd harmonic (D2) for mobile translation
    f = 36.71 + 84.0 * np.exp(-t * 18.0)
    ph = 2.0 * math.pi * np.cumsum(f) / SR
    body = 0.68 * np.sin(ph) + 0.26 * np.sin(2.0 * ph) + 0.06 * np.sin(3.0 * ph)
    env = np.minimum(1.0, t / 0.0025) * np.exp(-t * 1.65)
    fade = min(n, int(0.35 * SR))
    env[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return (body * env * vel).astype(np.float32)


def synth_crystal_shatter_explosion(rng: np.random.Generator, vel: float = 0.95) -> np.ndarray:
    """Cinematic crystal glass-shatter transient burst + wide stereo shard cascade."""
    dur_s = 1.65
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    out = np.zeros((n, 2), dtype=np.float32)

    # 1) Razor-sharp crystal fracture transient at t = 0..45ms
    raw = rng.standard_normal((n, 2)).astype(np.float32)
    snap_hi = sosfilt(butter(2, (3200.0, 14000.0), "band", fs=SR, output="sos"), raw, axis=0).astype(np.float32)
    snap_mid = sosfilt(butter(2, (900.0, 3400.0), "band", fs=SR, output="sos"), raw, axis=0).astype(np.float32)
    out += snap_hi * (np.minimum(1.0, t / 0.0005) * np.exp(-t * 42.0))[:, None] * 0.72
    out += snap_mid * (np.minimum(1.0, t / 0.0008) * np.exp(-t * 32.0))[:, None] * 0.55

    # 2) 14 sparkling stereo glass shard pings fanning outward over 0..420ms
    shard_freqs = [1860, 2210, 2637, 2960, 3520, 4186, 4698, 5274, 5920, 6645, 7458, 8372, 9397, 10548]
    for k, sf_hz in enumerate(shard_freqs):
        t_off = 0.006 + k * 0.024 + float(rng.uniform(0.0, 0.015))
        idx = int(round(t_off * SR))
        if idx >= n - 64:
            continue
        m = n - idx
        tu = np.arange(m, dtype=np.float32) / SR
        ping = (
            0.70 * np.sin(2.0 * math.pi * sf_hz * tu) * np.exp(-tu * (14.0 + k * 0.9))
            + 0.30 * np.sin(2.0 * math.pi * (sf_hz * 1.414) * tu + 0.8) * np.exp(-tu * (24.0 + k * 1.2))
        ) * np.minimum(1.0, tu / 0.0007)
        pan = -0.80 + 1.60 * ((k * 7 % 14) / 13.0)
        th = (pan + 1.0) * (math.pi / 4.0)
        amp = 0.24 * (0.94 ** k)
        out[idx:, 0] += ping * amp * math.cos(th)
        out[idx:, 1] += ping * amp * math.sin(th)

    peak = float(np.max(np.abs(out))) + 1e-9
    return (out / peak * 0.92 * vel).astype(np.float32)


def synth_optical_breath(rng: np.random.Generator, dur_s: float = 0.12, vel: float = 0.85) -> np.ndarray:
    """Delicate reverse-crystal shimmer inhale right inside the 115ms pre-shatter vacuum."""
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(1e-6, dur_s)
    raw = rng.standard_normal((n, 2)).astype(np.float32)
    bp = butter(2, (1400.0, 7200.0), "band", fs=SR, output="sos")
    air = sosfilt(bp, raw, axis=0).astype(np.float32)
    env = (u ** 2.1) * np.minimum(1.0, (1.0 - u) / 0.06)
    peak = float(np.max(np.abs(air))) + 1e-9
    return (air / peak * env[:, None] * 0.26 * vel).astype(np.float32)


# ---------------------------------------------------------------------------
# Main Audio Renderer & Broadcast Master
# ---------------------------------------------------------------------------

def build_audio(sim_path: Path, out_wav: Path, out_mp3: Path | None = None) -> dict[str, float]:
    d = np.load(str(sim_path))
    dur_s = float(d["dur"])
    fps = int(d["fps"])
    ray_lim = float(d["ray_lim"])
    t_emit = float(d["t_emit"])
    t_mandala = float(d["t_mandala_start"])
    t_shatter = float(d["t_shatter"])
    prism_split_times = d["prism_split_times"]
    core_hp = d["core_hp"]

    ev_t = d["ev_t"]
    ev_type = d["ev_type"]
    ev_x = d["ev_x"]
    ev_beams = d["ev_beams"]
    ev_core_pct = d["ev_core_pct"]
    ev_prism_id = d["ev_prism_id"]
    ev_intensity = d["ev_intensity"]

    print(
        f"[laser_2d/audio] Rendering crystalline optical audio ({dur_s:.2f}s) | "
        f"mandala @ {t_mandala:.2f}s | shatter @ {t_shatter:.2f}s | events={len(ev_t)}",
        flush=True,
    )

    rng = np.random.default_rng(88024)
    foley = sa.FoleySynth(seed=88024)
    chimes = sa.get_sample_bank("handchimes")
    glock = sa.get_sample_bank("glock")

    tail_s = 3.5
    total_stem_dur = dur_s + tail_s
    mixer = sa.StudioMixer(duration_s=dur_s, tail_s=tail_s, loop_wrap=False)

    # Dry FluidSynth note schedules
    celesta_notes: list[tuple[float, float, int, int]] = []
    celesta_pans: list[tuple[float, float]] = []
    harp_notes: list[tuple[float, float, int, int]] = []
    piano_notes: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = [(0.0, 0)]
    strings_notes: list[tuple[float, float, int, int]] = []

    # Rising Pentatonic / D-Minor-9 Voicings indexed by escalation tier (1 -> 2 -> 4 -> 8 -> 16 -> 24 beams)
    # Tier 0 (1 beam): Pure meditative pentatonic D5, A5, E6, F5
    tier_scales = [
        [62, 69, 74, 76, 81],                              # 1 beam: spacious D5-A5-D6-E6-A6
        [62, 65, 69, 72, 74, 76, 81],                      # 2 beams: lush D minor 9
        [64, 65, 69, 72, 74, 76, 77, 81, 84],              # 3-4 beams: expanded Dmin9
        [69, 72, 74, 76, 77, 81, 84, 86, 88],              # 5-8 beams: bright crystal register
        [72, 74, 76, 79, 81, 84, 86, 88, 91, 93],          # 9-16 beams: soaring D Dorian / Am9
        [74, 76, 79, 81, 83, 86, 88, 91, 93, 96],          # 17-24 beams: electric Lydian-9 peak!
    ]
    prism_chord_roots = [62, 65, 69, 72, 74, 76]  # D4, F4, A4, C5, D5, E5 climbing across Prisms #1..#6

    def beam_tier(b_cnt: int) -> int:
        if b_cnt <= 1:
            return 0
        if b_cnt <= 2:
            return 1
        if b_cnt <= 4:
            return 2
        if b_cnt <= 8:
            return 3
        if b_cnt <= 16:
            return 4
        return 5

    # -----------------------------------------------------------------------
    # 1) Opening Optical Charge-Up (0.02s .. t_emit = 0.24s) — Instant Hook!
    # -----------------------------------------------------------------------
    # Warm D3/A3 crystalline chamber veil right from frame 1 (confident mobile loudness, zero dead air!)
    strings_notes.append((0.02, 5.20, 50, 62))
    strings_notes.append((0.02, 5.20, 57, 58))
    strings_notes.append((0.02, 5.20, 62, 52))
    # Crisp ascending crystal charge sparkle into the exact emitter shot at 0.24s
    for k_c, (tc_i, mc_i) in enumerate([(0.03, 74), (0.10, 81), (0.17, 86)]):
        plk = synth_glass_harp_pluck(sa.midi_to_hz(mc_i), dur_s=0.65, vel=0.55 + 0.16 * k_c, brightness=0.58, rng=rng)
        mixer.add_event(plk, tc_i, gain=0.28, pan=-0.65, reverb_send=0.45)

    # -----------------------------------------------------------------------
    # 2) Frame-Exact Event Loop (Wall Plucks, Prism Splits, Core Hits, Shatter)
    # -----------------------------------------------------------------------
    last_wall_t = -1.0
    last_core_t = -1.0
    wall_step = 0
    split_step = 0
    core_step = 0

    for idx in range(len(ev_t)):
        t0 = float(ev_t[idx])
        tp = int(ev_type[idx])
        pan = float(np.clip(float(ev_x[idx]) / ray_lim * 0.80, -0.82, 0.82))
        b_cnt = int(ev_beams[idx])
        cpct = float(ev_core_pct[idx])
        pid = int(ev_prism_id[idx])
        inten = float(ev_intensity[idx])
        tension = float(np.clip((100.0 - cpct) / 99.0, 0.0, 1.0))

        if tp == EV_EMIT:
            # Crisp golden-white laser launch: bright glass harp + handchime + warm bass anchor!
            plk = synth_glass_harp_pluck(sa.midi_to_hz(74), dur_s=1.2, vel=0.98, brightness=0.75, rng=rng)
            mixer.add_event(plk, t0, gain=0.58, pan=pan, reverb_send=0.44)
            mixer.add_event(chimes.render_note(74, duration_s=2.0), t0, gain=0.38, pan=pan * 0.7, reverb_send=0.48)
            piano_notes.append((t0, 2.2, 38, 86))
            piano_notes.append((t0, 2.0, 50, 92))
            piano_notes.append((t0 + 0.008, 1.8, 62, 84))
            mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=1.5, vel=0.66), t0, gain=0.52, to_sub=True)

        elif tp == EV_WALL:
            # Intelligent polyphony voice-thinning so high-beam webs stay shimmering & crisp, never busy!
            min_gap = 0.058 if b_cnt <= 8 else (0.052 if b_cnt <= 16 else 0.050)
            if t0 - last_wall_t < min_gap:
                continue
            last_wall_t = t0

            tier = beam_tier(b_cnt)
            pool = tier_scales[tier]
            # Melodic arpeggio motion climbing with wall_step & subtle X-position pitch color
            x_bias = int(round((pan + 0.82) / 1.64 * 2.0))
            midi_n = pool[(wall_step + x_bias) % len(pool)]
            wall_step += 1

            # Density-aware gain scaling: rich & arresting at 1-2 beams, airy & glassy at 16-24 beams!
            dens_gain = 0.62 if b_cnt <= 2 else (0.42 if b_cnt <= 4 else (0.30 if b_cnt <= 8 else (0.20 if b_cnt <= 16 else 0.14)))
            dur_p = 1.15 if b_cnt <= 4 else (0.65 if b_cnt <= 12 else 0.44)
            bright = 0.48 + 0.08 * tier + 0.14 * tension

            plk = synth_glass_harp_pluck(sa.midi_to_hz(midi_n), dur_s=dur_p, vel=0.84 * inten + 0.16, brightness=bright, rng=rng)
            mixer.add_event(plk, t0, gain=dens_gain, pan=pan, reverb_send=0.44, itd_ms=0.20)

            # Delicate Celesta / Glock crystalline double on sparse or accent reflections!
            if b_cnt <= 4 or (wall_step % (2 if b_cnt <= 12 else 3) == 0):
                vel_c = int(np.clip(88 - tier * 5 + tension * 12, 54, 98))
                celesta_notes.append((t0, 0.65, midi_n, vel_c))
                celesta_pans.append((t0, pan))
            if b_cnt <= 2:
                # Lush Concert Harp + warm handchime echo + subtle Steinway anchor on solo bounces!
                harp_notes.append((t0, 1.45, midi_n - 12, 92))
                harp_notes.append((t0 + 0.02, 1.35, midi_n, 80))
                mixer.add_event(chimes.render_note(midi_n, duration_s=1.4), t0 + 0.005, gain=0.24, pan=pan * 0.7, reverb_send=0.48)
                piano_notes.append((t0, 1.4, max(38, midi_n - 24), 76))
                mixer.add_event(foley.glass_clink(freq_hz=sa.midi_to_hz(midi_n) * 2.0, vel=0.46), t0, gain=0.14, pan=pan, reverb_send=0.36)

        elif tp == EV_PRISM_SPLIT:
            is_first = (pid >= 0 and abs(t0 - float(prism_split_times[pid])) < 0.08)
            root_m = prism_chord_roots[pid % 6] + (12 if not is_first and split_step > 6 else 0)
            split_step += 1

            # Shimmering crystalline prism-split burst!
            shim = synth_prism_shimmer_burst(
                sa.midi_to_hz(root_m + 12), dur_s=1.65 if is_first else 1.05, vel=0.95 if is_first else 0.72, rng=rng
            )
            mixer.add_event(shim, t0, gain=0.44 if is_first else 0.24, pan=pan * 0.85, reverb_send=0.52)

            # Real stereo Handchimes + Glockenspiel crystalline chord on prism activation!
            ch_gain = 0.30 if is_first else 0.16
            mixer.add_event(chimes.render_note(root_m + 12, duration_s=2.0), t0, gain=ch_gain, pan=pan * 0.7, reverb_send=0.52)
            mixer.add_event(glock.render_note(root_m + 24, duration_s=1.2), t0 + 0.010, gain=ch_gain * 0.62, pan=-pan * 0.4, reverb_send=0.46)

            if is_first:
                # Monumental harmonic bloom when each of the 6 prisms first awakens!
                # Arpeggiated Dmin9 harp triad + warm Steinway resonance + soft sub bloom
                for kh, iv in enumerate((0, 7, 14)):
                    harp_notes.append((t0 + kh * 0.022, 1.85, min(91, root_m + iv), 92 - kh * 6))
                piano_pedals.append((max(0.0, t0 - 0.02), 0))
                piano_pedals.append((t0 + 0.005, 96))
                piano_pedals.append((t0 + 1.45, 0))
                piano_notes.append((t0, 1.7, max(38, root_m - 24), 86))
                piano_notes.append((t0 + 0.012, 1.6, max(50, root_m - 12), 82))
                mixer.add_event(
                    foley.velvet_sub_bloom(sa.midi_to_hz(38 if pid % 2 == 0 else 45), dur_s=1.35, vel=0.62),
                    t0, gain=0.48, to_sub=True,
                )
                mixer.add_event(
                    foley.brass_bridge_shimmer(sa.midi_to_hz(root_m), dur_s=1.6, vel=0.58),
                    t0 + 0.01, gain=0.22, pan=pan * 0.5, reverb_send=0.48,
                )

        elif tp == EV_CORE_HIT:
            if t0 - last_core_t < 0.090:
                continue
            last_core_t = t0
            core_step += 1

            # Crackling ruby-crystal shield impact + kinetic pulse!
            imp = synth_core_shield_impact(tension=tension, vel=0.82 + 0.18 * tension, rng=rng)
            mixer.add_event(imp, t0, gain=0.34 + 0.12 * tension, pan=pan * 0.5, reverb_send=0.26)

            # Deepening harmonic pulse in Steinway low register every few hits to build tension!
            if core_step % 3 == 1:
                low_m = 38 if tension < 0.55 else (41 if tension < 0.80 else 45)
                piano_notes.append((t0, 0.75, low_m, int(76 + 26 * tension)))
                piano_notes.append((t0 + 0.006, 0.70, low_m + 12, int(70 + 24 * tension)))
            # High sparkling ruby crystal ping
            if core_step % 2 == 0:
                gl_m = min(96, 81 + int(round(tension * 12)))
                mixer.add_event(glock.render_note(gl_m, duration_s=0.75), t0 + 0.004, gain=0.14 + 0.08 * tension, pan=pan * 0.6, reverb_send=0.42)

        elif tp == EV_MANDALA_LOCK:
            # 6-Prism Golden Star Mandala Alignment Sweep (28.45s -> 29.88s)!
            # Lush ascending suspended Dsus2/9 harp + handchime arpeggio building to shatter!
            lock_notes = [62, 69, 74, 76, 81, 86, 88, 93]
            for kl, ml in enumerate(lock_notes):
                tl = t0 + kl * 0.145
                if tl >= t_shatter - 0.14:
                    break
                p_l = -0.65 + 1.30 * (kl / max(1, len(lock_notes) - 1))
                harp_notes.append((tl, 1.35, ml, 88 + kl * 3))
                celesta_notes.append((tl, 1.15, ml, 82 + kl * 3))
                celesta_pans.append((tl, p_l))
                mixer.add_event(chimes.render_note(ml, duration_s=1.4), tl, gain=0.20 + 0.015 * kl, pan=p_l, reverb_send=0.52)
            # Converging radial beam ignition swell at t = 29.40s
            shim_conv = synth_prism_shimmer_burst(sa.midi_to_hz(86), dur_s=0.55, vel=0.92, rng=rng)
            mixer.add_event(shim_conv, 29.40, gain=0.38, pan=0.0, reverb_send=0.48)

        elif tp == EV_SHATTER:
            # ---------------------------------------------------------------
            # 3) CINEMATIC CRYSTAL-SHATTER CHORD BURST (t = 30.00s!)
            # ---------------------------------------------------------------
            # Deep mono cinema sub-bass drop + warm velvet sub bloom (balanced for 100% linear -14 LUFS!)
            mixer.add_event(synth_shatter_sub_drop(dur_s=2.45, vel=0.92), t0, gain=0.66, to_sub=True)
            mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=3.20, vel=0.76), t0 + 0.03, gain=0.48, to_sub=True)

            # Explosive sparkling stereo glass/crystal shatter cascade!
            shat = synth_crystal_shatter_explosion(rng, vel=0.95)
            mixer.add_event(shat, t0, gain=0.64, pan=0.0, reverb_send=0.46)

            # Radiant D-Major-9 (#11) Cathedral Chimes & Glockenspiel Crown!
            crown_chimes = [
                (74, 0.00, 0.34, -0.45),  # D5
                (78, 0.018, 0.32,  0.45), # F#5 (radiant major third resolution!)
                (81, 0.036, 0.32, -0.25), # A5
                (85, 0.056, 0.28,  0.25), # C#6 (luminous major 7th)
                (88, 0.078, 0.26,  0.00), # E6 (golden 9th!)
                (90, 0.105, 0.24,  0.50), # F#6
            ]
            for mc, dtc, gc, pc in crown_chimes:
                mixer.add_event(chimes.render_note(mc, duration_s=3.6), t0 + dtc, gain=gc, pan=pc, reverb_send=0.58)
                mixer.add_event(glock.render_note(mc, duration_s=2.2), t0 + dtc + 0.008, gain=gc * 0.50, pan=-pc * 0.6, reverb_send=0.50)

            mixer.add_event(foley.brass_bridge_shimmer(sa.midi_to_hz(62), dur_s=3.4, vel=0.82), t0 + 0.02, gain=0.32, pan=0.0, reverb_send=0.58)
            mixer.add_event(synth_prism_shimmer_burst(sa.midi_to_hz(74), dur_s=2.8, vel=0.90, rng=rng), t0 + 0.015, gain=0.40, pan=0.0, reverb_send=0.56)

            # Grand Steinway + Harp + Celesta D-Major-9 Resolution sustaining cleanly to 34.8s!
            piano_pedals.append((max(0.0, t0 - 0.02), 0))
            piano_pedals.append((t0 + 0.005, 127))
            victory_piano = [
                (38, 120), (45, 110), (50, 114), (54, 104), (57, 108),
                (61, 98), (64, 104), (66, 108), (74, 112),
            ]
            for kv, (mv, vv) in enumerate(victory_piano):
                piano_notes.append((t0 + kv * 0.009, 4.2, mv, vv))

            # Shimmering descending-then-ascending golden Harp cascade
            victory_harp = [62, 66, 69, 73, 76, 78, 81, 86, 88, 90]
            for kh, mh in enumerate(victory_harp):
                harp_notes.append((t0 + 0.05 + kh * 0.048, 3.6, mh, 100 - kh * 3))
            celesta_notes.append((t0 + 0.02, 3.4, 86, 112))
            celesta_notes.append((t0 + 0.08, 3.4, 90, 106))
            celesta_notes.append((t0 + 0.14, 3.4, 93, 102))
            celesta_pans.append((t0, 0.0))

    # -----------------------------------------------------------------------
    # 4) Subtle Architectural Harmonic Strings Halo (Zero Mud, Supports Arc!)
    # -----------------------------------------------------------------------
    strings_notes.extend([
        # Act 2 (5.2s .. 16.4s): airy D minor 9 crystal veil
        (5.20, 11.4, 50, 62), (5.20, 11.4, 57, 58), (5.20, 11.4, 60, 52),
        # Act 3 (16.4s .. 28.45s): rising dramatic tension suspension
        (16.40, 12.0, 38, 60), (16.40, 12.0, 50, 58), (16.40, 12.0, 57, 56), (16.40, 12.0, 64, 50),
        # Mandala lock swell (28.45s .. 29.88s)
        (28.45, 1.42, 38, 66), (28.45, 1.42, 50, 64), (28.45, 1.42, 57, 62), (28.45, 1.42, 64, 60),
        # Shatter Radiant D-Major-9 Resolution Halo (30.00s .. 34.8s)
        (30.02, 4.70, 50, 72), (30.02, 4.70, 57, 68), (30.02, 4.70, 66, 66), (30.02, 4.70, 73, 58),
    ])

    # Add Continuous Rising Sub-Harmonic Optical Energy Hum synced to Core HP!
    hum_sub, hum_upper = synth_rising_core_hum(core_hp, fps=fps, t_shatter=t_shatter, dur_s=dur_s)
    n_hum = min(hum_sub.shape[0], mixer.n_buf)
    mixer.sub[:n_hum] += hum_sub[:n_hum].astype(np.float64) * 0.42
    mixer.dry[:n_hum] += hum_upper[:n_hum].astype(np.float64) * 0.16
    mixer.wet_send[:n_hum] += hum_upper[:n_hum].astype(np.float64) * 0.12

    # Render Dry FluidSynth Stems
    piano_pedals.sort(key=lambda x: x[0])
    celesta_pans.sort(key=lambda x: x[0])

    print(
        f"[laser_2d/audio] Rendering FluidSynth stems: "
        f"piano={len(piano_notes)}, celesta={len(celesta_notes)}, "
        f"harp={len(harp_notes)}, strings={len(strings_notes)}",
        flush=True,
    )

    stem_piano = sa.render_fluidsynth_stem(
        piano_notes, total_stem_dur, program=0, pedal_events=piano_pedals, gain=0.68, felt_warmth=False
    )
    stem_celesta = sa.render_fluidsynth_stem(
        celesta_notes, total_stem_dur, program=8, pan_events=celesta_pans, gain=0.66
    )
    stem_harp = sa.render_fluidsynth_stem(
        harp_notes, total_stem_dur, program=46, gain=0.68
    )
    stem_strings = sa.render_fluidsynth_stem(
        strings_notes, total_stem_dur, program=48, gain=0.48, felt_warmth=True
    )

    mixer.add_stem(stem_piano, gain=0.58, reverb_send=0.38)
    mixer.add_stem(stem_celesta, gain=0.56, reverb_send=0.46)
    mixer.add_stem(stem_harp, gain=0.58, reverb_send=0.46)
    mixer.add_stem(stem_strings, gain=0.22, reverb_send=0.52)

    # -----------------------------------------------------------------------
    # 5) Crisp 115ms Optical Vacuum Breath Right Before CORE SHATTERED (30.0s)!
    # -----------------------------------------------------------------------
    b_start = t_shatter - 0.118
    b_end = t_shatter - 0.004
    i0 = int(round(b_start * SR))
    i1 = int(round(b_end * SR))
    if 0 < i0 < i1 < mixer.n_buf:
        n_b = i1 - i0
        u = np.linspace(0.0, 1.0, n_b, dtype=np.float64)
        down = np.minimum(1.0, u / 0.16)
        up = np.minimum(1.0, (1.0 - u) / 0.08)
        duck = np.sin(0.5 * math.pi * np.minimum(down, up)) ** 1.3
        mixer.dry[i0:i1] *= (1.0 - 0.88 * duck)[:, None]
        mixer.wet_send[i0:i1] *= (1.0 - 0.92 * duck)[:, None]
        mixer.sub[i0:i1] *= (1.0 - 0.90 * duck)[:, None]

        inhale = synth_optical_breath(rng, dur_s=(b_end - b_start), vel=0.90)
        mixer.add_event(inhale, b_start, gain=0.54, pan=0.0, reverb_send=0.12)

    # Gentle transparent crest taming so FFmpeg 2-pass loudnorm locks 100% LINEAR!
    for bus in (mixer.dry, mixer.sub):
        p985 = float(np.percentile(np.abs(bus), 98.5)) + 1e-12
        ceil_v = p985 * 1.42
        bus[:] = np.tanh(bus / ceil_v) * ceil_v

    # -----------------------------------------------------------------------
    # 6) Broadcast Mastering (-14.0 LUFS / -1.0 dBTP linear) + 320k MP3 Preview
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav=out_wav,
        reverb_preset="crystal_vault",
        rt60_s=2.40,
        predelay_ms=24.0,
        wet_gain=0.38,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.0,
        phone_bass_warmth=0.22,
        presence_db=1.5,
        end_fade_s=0.55,
    )

    assert abs(qa["output_i_lufs"] - (-14.0)) <= 0.4, f"LUFS out of spec: {qa['output_i_lufs']:.2f}"
    assert qa["output_tp_db"] <= -1.0 + 0.05, f"True Peak out of spec: {qa['output_tp_db']:.2f}"
    assert qa["norm_type"].lower() == "linear", f"Expected linear loudnorm, got: {qa['norm_type']}"

    if out_mp3 is not None:
        out_mp3.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(out_wav),
            "-c:a", "libmp3lame", "-b:a", "320k", "-ar", str(SR),
            str(out_mp3),
        ]
        subprocess.run(cmd, check=True)
        print(f"[laser_2d/audio] Exported 320k MP3 preview -> {out_mp3}", flush=True)

    return qa


def main() -> None:
    sim_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/laser_2d/sim.npz")
    out_wav = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/laser_2d/laser_2d.wav")
    out_mp3 = Path(sys.argv[3]) if len(sys.argv) > 3 else out_wav.with_name("laser_2d_preview.mp3")
    build_audio(sim_path, out_wav, out_mp3)


if __name__ == "__main__":
    main()
