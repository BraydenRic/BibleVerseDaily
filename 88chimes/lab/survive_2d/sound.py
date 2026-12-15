"""Broadcast-grade musical, crystalline ASMR, and sci-fi laser audio renderer for `survive_2d`.

"100 marbles enter — only 1 survives" (36.00s @ 60fps, `midnight_jewel` theme).

Run with `/home/lm1/rifeenv/bin/python`:
    ~/rifeenv/bin/python sound.py [/home/lm1/88lab/survive_2d/sim.npz] [/home/lm1/88lab/survive_2d/survive_2d.wav]

Audio Architecture (100% locked to `sim.npz` video timestamps & 0.30x slow-mo):
  1. Opening Hold (0.00–1.50s): 3 sleek midnight celesta/crystal countdown pulses -> brushed-platinum
     gate-unlock mechanical slide + sparkling Dmaj9 unlock chord @ 1.50s.
  2. Act 1 Rapid Cull (1.50–12.00s, 100 -> 31): Crisp descending crystal droplet tones + polyphony-
     controlled Celesta/Glockenspiel/Kalimba rain chimes panned to exit X (sparkling & musical,
     never harsh or noisy!).
  3. Act 2 Shrinking Arena (12.00–21.03s, 31 -> 5): Escalating rising harmonic pulse (Strings +
     Marimba + Horn climbing D -> E -> F# -> G -> A suspended tension) + deeper handchime drops.
  4. Act 3 Final 5 — Laser Active (21.03–33.74s): Heavy platinum gate-lock slam -> crystalline
     charge-up sweep -> sleek harmonic sci-fi crystalline laser hum (breathing cleanly with each
     capacitor discharge & bending during 0.30x slow-mo) + razor-graze near-miss shimmers + sharp
     glassy laser zap & crystal shatter on each of the 4 Final-5 kills!
  5. 120ms Micro-Breath (t_win - 0.120s .. t_win): Crisp hushed silence pocket right before final KO
     -> explosive final glassy zap blooming into a LUSH TRIUMPHANT Dmaj9 VICTORY CHORD
     (Steinway D Grand + Strings + French Horn + Celesta + Handchimes + Mono Sub Bloom)!
  6. True-stereo `midnight_hall` convolution reverb + 2-pass LINEAR `-14.0 LUFS / -1.0 dBTP`
     broadcast master -> 24-bit/48kHz WAV + 320 kbps `_preview.mp3`.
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


def make_crystal_droplet(
    rng: np.random.Generator,
    freq_hz: float,
    vel: float = 0.75,
    dur_s: float = 0.17,
) -> np.ndarray:
    """Crisp descending crystalline droplet tone (tactile glassy marble exit drop, zero harshness)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    # Smooth micro-pitch descent (water/crystal drop signature: f0 -> 0.87*f0 over 38ms)
    f_inst = freq_hz * (0.87 + 0.13 * np.exp(-t * 48.0))
    phase = 2.0 * math.pi * np.cumsum(f_inst) / SR
    body = (
        0.68 * np.sin(phase) * np.exp(-t * 17.5)
        + 0.24 * np.sin(phase * 2.004 + 0.4) * np.exp(-t * 28.0)
        + 0.10 * np.sin(phase * 2.995 + 1.1) * np.exp(-t * 42.0)
    )
    # Tiny crisp 4ms glassy rim tick
    tick = rng.standard_normal(n).astype(np.float32)
    bp = butter(2, (2600.0, 7400.0), "band", fs=SR, output="sos")
    tick = sosfilt(bp, tick).astype(np.float32) * np.exp(-t * 260.0)
    atk = np.minimum(1.0, t / 0.0012)
    sig = (body * 0.82 + tick * 0.26) * atk
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.65 * vel).astype(np.float32)


def make_platinum_lock_slam(rng: np.random.Generator, vel: float = 0.88) -> np.ndarray:
    """Precision brushed-platinum shutter snap-shut (deep metallic lock + crisp latch click)."""
    n = int(round(0.38 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    # Mechanical latch body drop (185 Hz -> 68 Hz)
    f_sub = 68.0 + 125.0 * np.exp(-t * 32.0)
    thud = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 14.0) * np.minimum(1.0, t / 0.002)
    # Brushed-platinum metallic ring modes
    ring = (
        0.48 * np.sin(2.0 * math.pi * 880.0 * t) * np.exp(-t * 18.0)
        + 0.32 * np.sin(2.0 * math.pi * 1485.0 * t + 0.5) * np.exp(-t * 24.0)
        + 0.20 * np.sin(2.0 * math.pi * 2340.0 * t + 1.2) * np.exp(-t * 34.0)
    ) * np.minimum(1.0, t / 0.001)
    snap = sosfilt(
        butter(2, (1600.0, 5800.0), "band", fs=SR, output="sos"),
        rng.standard_normal(n).astype(np.float32),
    ).astype(np.float32) * np.exp(-t * 190.0)
    sig = thud * 0.72 + ring * 0.36 + snap * 0.42
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.82 * vel).astype(np.float32)


def make_laser_charge_sweep(dur_s: float = 0.65, vel: float = 0.72) -> np.ndarray:
    """Sleek crystalline sci-fi emitter power-up glide into Final 5 laser ignition."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(dur_s, 1e-4)
    # Musical harmonic rise into A3 (220 Hz) -> A4 (440 Hz) + crystalline fifth & octave
    f0 = 165.0 + 275.0 * (u ** 1.65)
    ph = 2.0 * math.pi * np.cumsum(f0) / SR
    l = (
        0.55 * np.sin(ph)
        + 0.30 * np.sin(ph * 1.500 + 0.3)
        + 0.18 * np.sin(ph * 2.002 + 0.8)
        + 0.10 * np.sin(ph * 3.004 + 1.4)
    )
    r = (
        0.55 * np.sin(ph * 1.0015 + 0.2)
        + 0.30 * np.sin(ph * 1.4985 + 0.9)
        + 0.18 * np.sin(ph * 2.005 + 1.5)
        + 0.10 * np.sin(ph * 2.997 + 2.1)
    )
    env = (u ** 1.2) * np.minimum(1.0, (1.0 - u) / 0.04)
    st = np.stack([l, r], axis=1).astype(np.float32) * (env * vel * 0.42)[:, None]
    return st


def make_laser_crystalline_hum(
    laser_active_frames: np.ndarray,
    laser_ang_frames: np.ndarray,
    time_scale_frames: np.ndarray,
    fps: int,
    dur_s: float,
    t_breath_start: float,
    t_win: float,
) -> np.ndarray:
    """Continuous sleek sci-fi crystalline harmonic laser hum, synced to beam reach, angle pan & 0.30x slow-mo!

    Harmonic voicing locked to A2 (110 Hz) / E3 (164.8 Hz) / A3 (220 Hz) / C#4 (277.2 Hz) / E4 (329.6 Hz)
    so it blends effortlessly with the Dmaj9 / Bm9 musical universe — never dissonant or buzzy!
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    f_idx = np.clip(t * fps, 0.0, len(laser_active_frames) - 1.001)
    act = np.interp(f_idx, np.arange(len(laser_active_frames)), laser_active_frames).astype(np.float64)
    ang = np.interp(f_idx, np.arange(len(laser_ang_frames)), np.unwrap(laser_ang_frames)).astype(np.float64)
    ts = np.interp(f_idx, np.arange(len(time_scale_frames)), time_scale_frames).astype(np.float64)

    # Pitch dips subtly & lushly during 0.30x slow-mo laser dodge (cinema time-dilation!)
    pitch_mod = 0.84 + 0.16 * ts
    base_f = 220.0 * pitch_mod  # A3 crystalline core
    ph = 2.0 * math.pi * np.cumsum(base_f) / SR

    # Sleek glassy harmonic shimmer with gentle rotational shimmer pulse
    shimmer = 0.88 + 0.12 * np.sin(2.0 * ang)
    core_l = (
        0.42 * np.sin(ph * 0.5)
        + 0.38 * np.sin(ph)
        + 0.24 * np.sin(ph * 1.498 + 0.4)
        + 0.16 * np.sin(ph * 2.002 + 0.9)
        + 0.09 * np.sin(ph * 3.005 + 1.6)
        + 0.05 * np.sin(ph * 5.010 + 2.3)
    )
    core_r = (
        0.42 * np.sin(ph * 0.5008 + 0.25)
        + 0.38 * np.sin(ph * 1.0012 + 0.5)
        + 0.24 * np.sin(ph * 1.5015 + 1.1)
        + 0.16 * np.sin(ph * 1.9985 + 1.7)
        + 0.09 * np.sin(ph * 2.9960 + 2.2)
        + 0.05 * np.sin(ph * 5.0040 + 0.8)
    )

    # Gentle stereo motion tracking laser beam X projection cos(ang)
    pan = 0.38 * np.cos(ang)
    gl = np.cos((pan + 1.0) * (math.pi / 4.0)) * math.sqrt(2.0)
    gr = np.sin((pan + 1.0) * (math.pi / 4.0)) * math.sqrt(2.0)

    # Envelope smoothly gated by laser_active AND carved cleanly to zero for the 120ms micro-breath!
    env = np.clip(act, 0.0, 1.0) ** 1.15 * shimmer
    # Smooth 15ms carve into the 120ms micro-breath pocket right before final KO
    breath_gate = np.ones(n, dtype=np.float64)
    i0 = max(0, int(round((t_breath_start - 0.015) * SR)))
    i1 = max(i0 + 1, int(round(t_breath_start * SR)))
    i2 = min(n, int(round(t_win * SR)))
    if i1 > i0:
        breath_gate[i0:i1] = np.linspace(1.0, 0.01, i1 - i0)
    if i2 > i1:
        breath_gate[i1:i2] = 0.01
    if i2 < n:
        breath_gate[i2:] = 0.0
    env *= breath_gate

    st = np.stack([core_l * gl * env, core_r * gr * env], axis=1).astype(np.float32) * 0.135
    # Warm bandpass sculpt so hum stays silky and never muddies low end or hurts mobile ears
    sos = butter(2, (110.0, 4200.0), "band", fs=SR, output="sos")
    return sosfilt(sos, st, axis=0).astype(np.float32)


def make_glassy_laser_zap(
    rng: np.random.Generator,
    is_final: bool = False,
    vel: float = 0.90,
) -> np.ndarray:
    """Sharp crystalline sci-fi laser vaporization zap + glassy harmonic arc (zero harsh clipping!)."""
    dur_s = 0.44 if is_final else 0.34
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR

    # Rapid sleek downward crystal-laser chirp (3400 Hz -> 290 Hz over 48ms)
    f_zap = 290.0 + 3100.0 * np.exp(-t * 58.0)
    ph = 2.0 * math.pi * np.cumsum(f_zap) / SR
    zap = (
        0.72 * np.sin(ph)
        + 0.35 * np.sin(ph * 1.50)
        + 0.22 * np.sin(ph * 2.50)
    ) * np.minimum(1.0, t / 0.0012) * np.exp(-t * (13.0 if is_final else 17.0))

    # Crystalline glassy crack transient (band-limited 2.2k..8.5k)
    crack = sosfilt(
        butter(2, (2200.0, 8200.0), "band", fs=SR, output="sos"),
        rng.standard_normal(n).astype(np.float32),
    ).astype(np.float32) * np.minimum(1.0, t / 0.0008) * np.exp(-t * 95.0)

    # Glassy modal resonance shimmer tail (D6 / F#6 / A6 crystal ring!)
    ring = (
        0.42 * np.sin(2.0 * math.pi * 1174.66 * t) * np.exp(-t * 11.0)
        + 0.30 * np.sin(2.0 * math.pi * 1760.00 * t + 0.6) * np.exp(-t * 14.0)
        + 0.22 * np.sin(2.0 * math.pi * 2349.32 * t + 1.3) * np.exp(-t * 18.0)
    ) * np.minimum(1.0, t / 0.002)

    sig = zap * 0.68 + crack * 0.46 + ring * 0.44
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.85 * vel).astype(np.float32)


def make_near_miss_shimmer(rng: np.random.Generator, intensity: float = 0.85) -> np.ndarray:
    """Heart-stopping crystalline razor-graze whoosh + high glass micro-ping on millimeter dodges!"""
    dur_s = 0.30
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    # Sleek Doppler crystalline sweep peaking cleanly at t = 0.08s
    env = np.exp(-((t - 0.075) / 0.055) ** 2)
    f_sw = 1480.0 + 720.0 * np.exp(-((t - 0.075) / 0.045) ** 2)
    ph = 2.0 * math.pi * np.cumsum(f_sw) / SR
    air = sosfilt(
        butter(2, (2400.0, 6800.0), "band", fs=SR, output="sos"),
        rng.standard_normal(n).astype(np.float32),
    ).astype(np.float32)
    tone = 0.55 * np.sin(ph) + 0.30 * np.sin(ph * 1.502)
    sig = (tone * 0.60 + air * 0.48) * env * intensity
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.52 * intensity).astype(np.float32)


def build_audio(sim_path: Path, out_wav: Path, mp3_preview: Path | None = None) -> dict[str, float]:
    d = np.load(sim_path)
    fps = int(d["fps"])
    dur = float(d["dur"])
    t_hold = float(d["t_hold"])
    t_shrink = float(d["t_shrink_start"])
    t_final5 = float(d["t_final5"])
    t_laser_on = float(d["t_laser_on"])
    t_final2 = float(d["t_final2"])
    t_slow_start = float(d["t_slowmo_start"])
    t_slow_peak = float(d["t_slowmo_peak"])
    t_breath = float(d["t_breath_start"])
    t_win = float(d["t_win"])

    drop_t = d["drop_t"]
    drop_tribe = d["drop_tribe"]
    drop_x = d["drop_x"]
    drop_z = d["drop_z"]

    kill_t = d["kill_t"]
    kill_tribe = d["kill_tribe"]
    kill_x = d["kill_x"]

    nm_t = d["nm_t"]
    nm_x = d["nm_x"]
    nm_clr = d["nm_clr"]

    laser_active = d["laser_active"]
    laser_ang = d["laser_ang"]
    time_scale = d["time_scale"]

    print(
        f"[survive_2d/sound] Synthesizing {dur:.2f}s broadcast audio "
        f"(drops={len(drop_t)}, kills={len(kill_t)}, near_misses={len(nm_t)}, "
        f"breath={t_breath:.2f}->{t_win:.2f}s)...",
        flush=True,
    )

    rng = np.random.default_rng(int(d["seed"]) + 108)
    foley = sa.FoleySynth(seed=606)
    bank_marimba = sa.get_sample_bank("marimba")
    bank_glock = sa.get_sample_bank("glock")
    bank_chimes = sa.get_sample_bank("handchimes")
    bank_kalimba = sa.get_sample_bank("kalimba")

    tail_s = 3.2
    stem_dur = dur + tail_s
    mixer = sa.StudioMixer(duration_s=dur, tail_s=tail_s, loop_wrap=False)

    celesta_notes: list[tuple[float, float, int, int]] = []
    celesta_pans: list[tuple[float, float]] = []
    strings_notes: list[tuple[float, float, int, int]] = []
    horn_notes: list[tuple[float, float, int, int]] = []
    piano_notes: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = [(0.0, 0)]

    # Midnight Jewel Harmonic Lattice (Dmaj9 / Bm9 / D Lydian — shimmering & unified!)
    scale_act1 = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88]
    scale_act2 = [59, 62, 64, 66, 69, 71, 73, 74, 76, 78, 81, 83, 86]
    tribe_bias = [2, 1, 0, 3, -1]  # Cyan airy, Rose bright, Gold warm, Mint crystal-high, Violet deep-royal

    # -----------------------------------------------------------------------
    # 1. Opening Hold (0.00–1.50s: "100 marbles. Only 1 survives.")
    # -----------------------------------------------------------------------
    for k, (tb, m_lo, m_hi, pan_b) in enumerate((
        (0.18, 62, 74, -0.32),
        (0.62, 66, 78, +0.32),
        (1.06, 69, 81, 0.00),
    )):
        km = bank_kalimba.render_note(m_lo, duration_s=0.75, fade_out_s=0.18)
        mixer.add_event(km, tb, gain=0.22, pan=pan_b, reverb_send=0.42, itd_ms=0.20)
        celesta_notes.append((tb, 0.70, m_hi, 58 + k * 6))
        celesta_pans.append((tb, -pan_b * 0.6))
        mixer.add_event(make_crystal_droplet(rng, sa.midi_to_hz(m_hi), vel=0.52), tb, gain=0.14, pan=pan_b, reverb_send=0.28)

    # Gate Unlock @ 1.50s: Sleek mechanical slide + sparkling Dmaj9 release chord!
    mixer.add_event(make_platinum_lock_slam(rng, vel=0.55), t_hold, gain=0.16, pan=0.0, reverb_send=0.24)
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=1.2, vel=0.52), t_hold, gain=0.18, to_sub=True)
    for k, mp in enumerate((62, 66, 69, 73, 76)):
        t_u = t_hold + k * 0.020
        celesta_notes.append((t_u, 0.90, mp + 12, 70))
        celesta_pans.append((t_u, -0.45 + 0.225 * k))
        gm = bank_glock.render_note(mp + 12, duration_s=0.75, fade_out_s=0.22)
        mixer.add_event(gm, t_u, gain=0.055, pan=-0.45 + 0.225 * k, reverb_send=0.48)

    # -----------------------------------------------------------------------
    # 2. Act 1 & Act 2 Marble Gate-Drop Rain Chimes (Polyphony-Controlled!)
    # -----------------------------------------------------------------------
    # Strict chronological sorting & sliding-window density control -> musical crystal cascade!
    order = np.argsort(drop_t, kind="stable")
    last_drop_tone = -1.0
    last_chime_mel = -1.0
    last_glock_t = -1.0
    left_p = 0
    drop_t_s = drop_t[order]
    n_tone = n_mel = 0

    for rank, k in enumerate(order):
        t_s = float(drop_t[k])
        while left_p < rank and float(drop_t_s[left_p]) < t_s - 0.30:
            left_p += 1
        local_dens = rank - left_p
        dens_atten = 1.0 / math.sqrt(1.0 + 0.16 * local_dens)

        tr = int(drop_tribe[k])
        pan = float(np.clip(float(drop_x[k]) * 0.65, -0.74, 0.74))
        is_act2 = t_s >= t_shrink
        sc = scale_act2 if is_act2 else scale_act1

        # Map height + drop progress to crisp descending/ascending musical melody
        z_norm = float(np.clip((float(drop_z[k]) + 1.05) / 2.10, 0.0, 1.0))
        idx = int(round(z_norm * (len(sc) - 4))) + 1 + tribe_bias[tr]
        idx = max(0, min(len(sc) - 1, idx))
        midi = int(sc[idx])
        freq = sa.midi_to_hz(midi)
        vel = sa.humanize_velocity(0.74 if is_act2 else 0.68, jitter=0.04, rng=rng)

        # Layer A: Crisp descending crystal droplet (rate-limited >= 36ms so never buzzy!)
        if (t_s - last_drop_tone) >= 0.036:
            drp = make_crystal_droplet(rng, freq * 2.0, vel=vel * 0.88, dur_s=0.14 if local_dens > 4 else 0.19)
            mixer.add_event(drp, t_s, gain=0.24 * dens_atten, pan=pan, reverb_send=0.34, itd_ms=0.20)
            last_drop_tone = t_s
            n_tone += 1

        # Layer B: Musical Kalimba/Celesta/Handchime droplet bloom (rate-limited >= 88ms -> liquid music!)
        min_mel_gap = 0.088 if not is_act2 else 0.075
        if (t_s - last_chime_mel) >= min_mel_gap:
            if not is_act2:
                # Act 1: Delicate Kalimba + airy Celesta rain
                km = bank_kalimba.render_note(midi, duration_s=0.45 if local_dens > 3 else 0.62, fade_out_s=0.14)
                mixer.add_event(km, t_s, gain=0.24 * vel * dens_atten, pan=pan, reverb_send=0.38)
                if n_mel % 2 == 0:
                    celesta_notes.append((t_s, 0.48, min(91, midi + 12), int(np.clip(round(62 * vel * dens_atten), 28, 82))))
                    celesta_pans.append((t_s, pan))
            else:
                # Act 2 (shrinking ring): Deeper, richer Marimba + shimmering Handchime weight!
                mm = bank_marimba.render_note(midi - 12, duration_s=0.55, fade_out_s=0.14)
                mixer.add_event(mm, t_s, gain=0.25 * vel * dens_atten, pan=pan, reverb_send=0.34)
                ch = bank_chimes.render_note(min(88, midi + 12), duration_s=0.85, fade_out_s=0.26)
                mixer.add_event(ch, t_s, gain=0.085 * vel * dens_atten, pan=pan, reverb_send=0.52)

            if (t_s - last_glock_t) >= 0.34:
                gm = bank_glock.render_note(min(92, midi + 12), duration_s=0.62, fade_out_s=0.20)
                mixer.add_event(gm, t_s, gain=0.068 * vel * dens_atten, pan=-pan * 0.5, reverb_send=0.48)
                last_glock_t = t_s

            last_chime_mel = t_s
            n_mel += 1

    print(f"[survive_2d/sound] Drop polyphony: {n_tone} crystal droplets, {n_mel} melodic chimes (from {len(drop_t)} exits)", flush=True)

    # Warm midnight harmonic bed across Act 1 (velvety Strings chords keeping Acts 1-2 rich & balanced!)
    for mp in (50, 57, 62, 66):
        strings_notes.append((1.65, 5.1, mp, 54))
    for mp in (47, 54, 59, 66):
        strings_notes.append((6.80, 5.1, mp, 58))

    # -----------------------------------------------------------------------
    # 3. Act 2 Rising Harmonic Pulse During Shrink (12.00 -> t_final5)
    # -----------------------------------------------------------------------
    # Phase transition chime @ 12.00s ("RING SHRINKING")
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(43), dur_s=1.4, vel=0.58), t_shrink, gain=0.18, to_sub=True)
    for k, mp in enumerate((67, 71, 74, 78)):
        celesta_notes.append((t_shrink + k * 0.032, 0.95, mp, 68))

    # Accelerating harmonic pulse climbing D -> E -> F# -> G -> A suspended tension into Final 5!
    pulse_chords = [
        (50, [50, 57, 62, 66]),   # D5/maj
        (52, [52, 59, 64, 67]),   # Em7
        (54, [54, 61, 66, 69]),   # F#m7
        (55, [55, 62, 67, 71]),   # Gmaj7
        (57, [57, 64, 69, 73]),   # Asus/A (high urgency right before Final 5!)
    ]
    t_cur = t_shrink + 0.12
    step_i = 0
    while t_cur < t_final5 - 0.18:
        prog = float(np.clip((t_cur - t_shrink) / max(1.0, t_final5 - t_shrink), 0.0, 1.0))
        c_idx = min(len(pulse_chords) - 1, int(prog * len(pulse_chords)))
        root_m, chord_m = pulse_chords[c_idx]
        # Accelerates smoothly from 0.50s interval -> 0.34s interval as ring compresses!
        dt_pulse = 0.50 - 0.16 * prog
        vel_p = 0.52 + 0.32 * prog

        # Crisp marimba pulse + warm bass thump
        note_m = chord_m[step_i % len(chord_m)]
        mm = bank_marimba.render_note(note_m, duration_s=0.32, fade_out_s=0.10)
        pan_p = -0.34 if (step_i % 2 == 0) else +0.34
        mixer.add_event(mm, t_cur, gain=0.19 * vel_p, pan=pan_p, reverb_send=0.30)

        # Every 2nd beat: rising Strings + subtle Horn tension swell + velvet sub pulse
        if step_i % 2 == 0:
            mixer.add_event(foley.felt_hammer_thump(vel=0.45 * vel_p, base_hz=82.0 + 18.0 * prog), t_cur, gain=0.13, pan=0.0, reverb_send=0.16)
            for mp in chord_m[:3]:
                strings_notes.append((t_cur, dt_pulse * 1.9, mp, int(round(48 + 26 * prog))))
            if prog > 0.45:
                horn_notes.append((t_cur, dt_pulse * 1.7, root_m, int(round(46 + 26 * prog))))

        t_cur += dt_pulse
        step_i += 1

    # -----------------------------------------------------------------------
    # 4. Act 3: Final 5 Gate Lock, Laser Charge, Crystalline Hum, Near-Misses & Zaps!
    # -----------------------------------------------------------------------
    # A) Heavy platinum shutters SNAP SHUT @ t_final5 ("FINAL 5 — LASER ACTIVE")
    mixer.add_event(make_platinum_lock_slam(rng, vel=0.95), t_final5, gain=0.30, pan=0.0, reverb_send=0.26)
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(45), dur_s=1.8, vel=0.80), t_final5, gain=0.26, to_sub=True)
    for mp in (45, 52, 57, 64):
        horn_notes.append((t_final5, 1.35, mp, 76))
    for mp in (45, 57, 64, 69, 73):
        strings_notes.append((t_final5, 1.85, mp, 72))

    # B) Crystalline laser charge-up sweep (t_final5 -> t_laser_on) + ignition sparkle!
    charge_dur = max(0.30, t_laser_on - t_final5)
    mixer.add_event(make_laser_charge_sweep(dur_s=charge_dur, vel=0.82), t_final5, gain=0.34, pan=0.0, reverb_send=0.44)
    mixer.add_event(foley.glass_clink(freq_hz=2640.0, vel=0.80), t_laser_on, gain=0.16, pan=0.0, reverb_send=0.45)

    # C) Continuous sleek sci-fi crystalline laser hum (auto-ducks cleanly during 120ms micro-breath!)
    hum_stem = make_laser_crystalline_hum(
        laser_active, laser_ang, time_scale, fps, dur, t_breath, t_win
    )
    mixer.add_stem(hum_stem, gain=0.90, reverb_send=0.34)

    # D) Tense Act-3 Strings/Horn harmonic bed + sleek horological laser heartbeat pulse (cuts dead clean at t_breath!)
    t_bed_cut = max(t_laser_on + 0.2, t_breath - 0.28)
    if t_final2 > t_laser_on + 0.5:
        d1 = min(t_final2 - t_laser_on - 0.08, 7.2)
        for mp in (42, 54, 61, 64, 69):
            strings_notes.append((t_laser_on + 0.05, d1, mp, 62))
    if t_bed_cut > t_final2 + 0.4:
        d2 = max(0.5, t_bed_cut - t_final2 - 0.12)
        for mp in (45, 52, 57, 64, 68, 73):
            strings_notes.append((t_final2 + 0.06, d2, mp, 68))
        for mp in (45, 52, 57):
            horn_notes.append((t_final2 + 0.06, min(3.4, d2), mp, 64))

    # Sleek rhythmic Final-5 / Final-2 suspense pulse (warps organically into 0.30x slow-mo, stops before 120ms breath!)
    t_p3 = t_laser_on + 0.25
    p3_i = 0
    f5_notes = [54, 61, 64, 61]  # F#m9 tension ostinato
    f2_notes = [57, 64, 68, 69]  # A11 / Emaj7 urgency in Final 2
    while t_p3 < t_breath - 0.16:
        fr_p = min(len(time_scale) - 1, int(round(t_p3 * fps)))
        ts_p = float(time_scale[fr_p])
        is_f2 = t_p3 >= t_final2
        mp = (f2_notes if is_f2 else f5_notes)[p3_i % 4]
        pan_p = -0.30 if (p3_i % 2 == 0) else +0.30
        # Soft bass-marimba & crystal heartbeat pulse (slows down cleanly during 0.30x slow-mo!)
        mm = bank_marimba.render_note(mp, duration_s=0.38 if ts_p < 0.6 else 0.28, fade_out_s=0.10)
        mixer.add_event(mm, t_p3, gain=0.17 if is_f2 else 0.14, pan=pan_p, reverb_send=0.36)
        if p3_i % 2 == 0:
            mixer.add_event(
                foley.felt_hammer_thump(vel=0.48 if is_f2 else 0.36, base_hz=76.0 if ts_p < 0.6 else 92.0),
                t_p3, gain=0.12, pan=0.0, reverb_send=0.18,
            )
        if p3_i % 4 == 0:
            celesta_notes.append((t_p3, 0.42, mp + 12, 50 if is_f2 else 42))
            celesta_pans.append((t_p3, -pan_p))
        base_dt = 0.36 if is_f2 else 0.44
        t_p3 += base_dt / max(0.45, ts_p)
        p3_i += 1

    # E) Heart-stopping Laser Near-Miss Crystalline Shimmers (including 0.30x slow-mo dodge!)
    for k_nm in range(len(nm_t)):
        tn = float(nm_t[k_nm])
        if tn >= t_breath - 0.05:
            continue
        clr_mm = float(nm_clr[k_nm]) * 1000.0
        pan_n = float(np.clip(float(nm_x[k_nm]) * 0.72, -0.78, 0.78))
        is_slow = abs(tn - t_slow_peak) < 0.85
        inten = 1.0 if is_slow else (0.78 if clr_mm < 25.0 else 0.62)
        sh = make_near_miss_shimmer(rng, intensity=inten)
        mixer.add_event(sh, max(0.0, tn - 0.06), gain=0.28 if is_slow else 0.18, pan=pan_n, reverb_send=0.48)
        celesta_notes.append((tn, 0.55 if is_slow else 0.45, 88 if is_slow else 85, 78 if is_slow else 62))
        celesta_pans.append((tn, pan_n))
        if is_slow:
            # Goosebump slow-mo crystalline halo chord bloom on the 4.1mm dodge!
            mixer.add_event(foley.brass_bridge_shimmer(sa.midi_to_hz(76), dur_s=0.65, vel=0.55), tn - 0.04, gain=0.14, pan=pan_n * 0.5, reverb_send=0.52)

    # F) Sharp Glassy Laser Zaps + Crystal Shatter Bursts on each of the 4 Final-5 Kills!
    kill_sub_midis = [47, 45, 42, 38]  # B2 -> A2 -> F#2 -> D2 (grand resolution on final KO!)
    for k_kl in range(len(kill_t)):
        tk = float(kill_t[k_kl])
        pan_k = float(np.clip(float(kill_x[k_kl]) * 0.72, -0.76, 0.76))
        is_final = (k_kl == len(kill_t) - 1)

        # Sharp glassy laser vaporization zap
        zap = make_glassy_laser_zap(rng, is_final=is_final, vel=0.88 if is_final else 0.84)
        mixer.add_event(zap, tk, gain=0.25 if is_final else 0.24, pan=pan_k, reverb_send=0.38)

        # Deep mono sub impact + felt thump
        mixer.add_event(
            foley.velvet_sub_bloom(sa.midi_to_hz(kill_sub_midis[k_kl]), dur_s=2.3 if is_final else 1.4, vel=0.82 if is_final else 0.74),
            tk + (0.04 if is_final else 0.0), gain=0.24 if is_final else 0.22, to_sub=True,
        )
        mixer.add_event(foley.felt_hammer_thump(vel=0.76 if is_final else 0.68, base_hz=74.0 if is_final else 90.0), tk, gain=0.16, pan=pan_k * 0.3, reverb_send=0.18)

        # Shattering luminous crystal droplets radiating from impact!
        n_sh = 6 if is_final else 4
        for j in range(n_sh):
            cl = foley.glass_clink(freq_hz=1950.0 + j * 410.0 + float(rng.uniform(-80, 80)), vel=0.72 - 0.08 * j)
            mixer.add_event(cl, tk + 0.015 + j * 0.028, gain=0.095, pan=float(np.clip(pan_k + rng.uniform(-0.26, 0.26), -0.82, 0.82)), reverb_send=0.46)

        # Dramatic handchimes toll on kills #1, #2, #3 (kill #4 gets full Victory Dmaj9!)
        if not is_final:
            toll = [71, 78] if k_kl == 0 else ([69, 76] if k_kl == 1 else [66, 73, 81])
            for idx_t, mp in enumerate(toll):
                ch = bank_chimes.render_note(mp, duration_s=1.5, fade_out_s=0.38)
                mixer.add_event(ch, tk + idx_t * 0.025, gain=0.09, pan=pan_k * 0.5 + (-0.2 + 0.2 * idx_t), reverb_send=0.54)

    # -----------------------------------------------------------------------
    # 5. 120ms Micro-Breath Silence Pocket -> LUSH TRIUMPHANT Dmaj9 VICTORY CHORD!
    # -----------------------------------------------------------------------
    # Delicate felt damper breath inside the hushed 120ms silence pocket!
    breath_dur = max(0.11, t_win - t_breath)
    mixer.add_event(foley.pedal_damper_breath(dur_s=breath_dur, vel=0.45), t_breath, gain=0.10, pan=0.0, reverb_send=0.12)

    # LUSH TRIUMPHANT Dmaj9 VICTORY CHORD blooming cleanly +45ms after the final zap -> 36.00s!
    t_chord = t_win + 0.045
    win_dur = max(2.2, dur - t_chord + 0.8)
    piano_pedals.append((max(0.0, t_chord - 0.04), 0))
    piano_pedals.append((t_chord + 0.010, 127))
    grand_dmaj9 = [38, 45, 50, 57, 62, 66, 69, 73, 76, 81, 86]
    for idx_p, mp in enumerate(grand_dmaj9):
        piano_notes.append((t_chord + idx_p * 0.018, win_dur, mp, 86 if idx_p < 5 else 80))

    # Wide lush Strings Ensemble + warm triumphant French Horn crown
    for mp in (38, 45, 50, 57, 62, 66, 69, 73, 76, 81):
        strings_notes.append((t_chord + 0.025, win_dur, mp, 84))
    for mp in (45, 50, 57, 62):
        horn_notes.append((t_chord + 0.025, min(2.4, win_dur), mp, 80))

    # Sparkling Celesta + Handchimes victory crown arpeggio + metallic halo shimmer!
    crown_arp = [74, 76, 78, 81, 85, 86, 88, 90]
    for idx_a, mp in enumerate(crown_arp):
        t_a = t_chord + 0.045 + idx_a * 0.055
        celesta_notes.append((t_a, 1.8, mp, 78 - idx_a * 3))
        celesta_pans.append((t_a, -0.56 + 0.16 * idx_a))
        if idx_a % 2 == 0:
            ch = bank_chimes.render_note(min(92, mp), duration_s=2.0, fade_out_s=0.45)
            mixer.add_event(ch, t_a, gain=0.09, pan=-0.50 + 0.14 * idx_a, reverb_send=0.60)
    mixer.add_event(foley.brass_bridge_shimmer(sa.midi_to_hz(74), dur_s=2.2, vel=0.58), t_chord + 0.07, gain=0.12, pan=0.0, reverb_send=0.54)

    # -----------------------------------------------------------------------
    # 6. Render Dry FluidSynth Stems & Mix Into StudioMixer
    # -----------------------------------------------------------------------
    if celesta_notes:
        print(f"[survive_2d/sound] Rendering Celesta stem ({len(celesta_notes)} notes)...", flush=True)
        st_cel = sa.render_fluidsynth_stem(celesta_notes, total_dur_s=stem_dur, program=8, pan_events=celesta_pans, gain=0.56)
        mixer.add_stem(st_cel, gain=0.33, reverb_send=0.48)

    if strings_notes:
        print(f"[survive_2d/sound] Rendering Strings stem ({len(strings_notes)} notes)...", flush=True)
        st_str = sa.render_fluidsynth_stem(strings_notes, total_dur_s=stem_dur, program=48, gain=0.55)
        mixer.add_stem(st_str, gain=0.34, reverb_send=0.54)

    if horn_notes:
        print(f"[survive_2d/sound] Rendering French Horn stem ({len(horn_notes)} notes)...", flush=True)
        st_hrn = sa.render_fluidsynth_stem(horn_notes, total_dur_s=stem_dur, program=60, gain=0.58)
        mixer.add_stem(st_hrn, gain=0.28, reverb_send=0.46)

    if piano_notes:
        print(f"[survive_2d/sound] Rendering Victory Steinway D stem ({len(piano_notes)} notes)...", flush=True)
        st_pno = sa.render_fluidsynth_stem(piano_notes, total_dur_s=stem_dur, program=0, pedal_events=piano_pedals, gain=0.58)
        mixer.add_stem(st_pno, gain=0.38, reverb_send=0.50)

    # Carve a razor-clean 120ms silence breath right before t_win across dry + wet_send + sub!
    # (Preserves natural 8ms fade-in/out so there is ZERO click, maximum goosebump impact!)
    i_b0 = max(0, int(round((t_breath - 0.010) * SR)))
    i_b1 = max(i_b0 + 1, int(round((t_breath + 0.008) * SR)))
    i_b2 = min(mixer.n_buf, int(round((t_win - 0.006) * SR)))
    i_b3 = min(mixer.n_buf, int(round(t_win * SR)))
    if i_b2 > i_b1:
        # Attenuate dry & sub cleanly during the 120ms breath (reverb tail naturally lingers ultra-softly)
        fade_dn = np.linspace(1.0, 0.025, i_b1 - i_b0)[:, None]
        fade_up = np.linspace(0.025, 1.0, max(1, i_b3 - i_b2))[:, None]
        for bus in (mixer.dry, mixer.wet_send, mixer.sub):
            bus[i_b0:i_b1] *= fade_dn
            bus[i_b1:i_b2] *= 0.025
            if i_b3 > i_b2:
                bus[i_b2:i_b3] *= fade_up

    # -----------------------------------------------------------------------
    # 7. True-Stereo Convolution Reverb + Linear -14.0 LUFS / -1.0 dBTP Master
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav,
        reverb_preset="midnight_hall",
        rt60_s=2.05,
        predelay_ms=22.0,
        wet_gain=0.34,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.0,
        phone_bass_warmth=0.22,
        presence_db=1.2,
        end_fade_s=0.20,
    )

    if mp3_preview is not None:
        mp3_preview.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-i", str(out_wav),
                "-c:a", "libmp3lame", "-b:a", "320k", "-ar", "48000",
                str(mp3_preview),
            ],
            check=True,
        )
        print(f"[survive_2d/sound] Wrote 320k MP3 preview -> {mp3_preview}", flush=True)

    return qa


def main() -> None:
    sim_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/survive_2d/sim.npz")
    out_wav = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/survive_2d/survive_2d.wav")
    mp3_preview = out_wav.parent / "survive_2d_preview.mp3"
    qa = build_audio(sim_path, out_wav, mp3_preview)
    if qa.get("norm_type") != "linear":
        print(f"[WARN] Expected linear loudnorm, got {qa.get('norm_type')!r}", flush=True)


if __name__ == "__main__":
    main()
