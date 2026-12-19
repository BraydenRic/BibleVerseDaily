"""Ultra-Clean Minimalist Audio Synthesizer for `double_honest_2d` ("Every bounce, it doubles").

ZERO background music. ZERO pads. ZERO orchestral swells. ZERO piano/harp layers.
Literally pure silence between splits + ONE hyper-clean, ultra-satisfying glassy
marimba/ceramic plunk per genuine wall split — stepping cleanly up a bright D-major
pentatonic scale as the marble count climbs from 1 -> 2 -> 4 -> ... -> 256!

CLI:
    ~/rifeenv/bin/python audio.py [sim.npz] [out.wav]
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000

# Bright D-major pentatonic scale across 3 octaves (Hz) — clean, pure, hypnotic
SCALE_HZ = np.array([
    293.66, 329.63, 369.99, 440.00, 493.88,      # D4 E4 F#4 A4 B4
    587.33, 659.25, 739.99, 880.00, 987.77,      # D5 E5 F#5 A5 B5
    1174.66, 1318.51, 1479.98, 1760.00, 1975.53, # D6 E6 F#6 A6 B6
    2349.32,                                      # D7
], dtype=np.float64)


def synth_clean_pop(
    rng: np.random.Generator,
    freq: float,
    decay_s: float,
    vel: float,
) -> np.ndarray:
    """Single ultra-clean glassy ceramic-marimba bounce+split pop (zero mud)."""
    n = max(int(0.05 * SR), int(round(min(0.45, decay_s * 4.5) * SR)))
    t = np.arange(n, dtype=np.float64) / SR

    # Soft 1.2ms attack avoids any digital click while preserving razor-crisp pop
    attack = np.minimum(1.0, t / 0.0012)

    # Pure woody-glass fundamental + subtle bright 2nd & 4th marimba/crystal harmonics
    env1 = np.exp(-t / max(0.018, decay_s))
    env2 = np.exp(-t / max(0.008, decay_s * 0.36))
    env3 = np.exp(-t / max(0.004, decay_s * 0.14))

    # Subtle 1.8% upward pitch chirp in first 6ms gives the signature "satisfying pop" feel
    phase1 = 2.0 * math.pi * freq * (t - 0.018 * 0.005 * np.exp(-t / 0.005))
    body = (
        0.78 * np.sin(phase1) * env1
        + 0.24 * np.sin(2.0 * math.pi * (freq * 2.0) * t) * env2
        + 0.10 * np.sin(2.0 * math.pi * (freq * 3.98) * t) * env3
    )

    # Tiny 2ms tactile glass-tap transient (zero harshness)
    noise = rng.standard_normal(n)
    bp = butter(2, (2200.0, 6800.0), "band", fs=SR, output="sos")
    tap = sosfilt(bp, noise) * np.exp(-t / 0.0022) * 0.16

    amp = 0.55 + 0.45 * float(np.clip(vel, 0.0, 1.0))
    return (attack * (body + tap) * amp).astype(np.float32)


def render_audio(sim_path: Path, out_wav: Path) -> None:
    sim = np.load(sim_path, allow_pickle=True)
    dur = float(sim["dur"])
    ev_t = sim["ev_t"]
    ev_x = sim["ev_x"]
    ev_vel = sim["ev_vel"]
    ev_count = sim["ev_count"]

    n_total = int(round((dur + 0.5) * SR))
    stereo = np.zeros((n_total, 2), dtype=np.float64)
    rng = np.random.default_rng(8821)

    # Sort events chronologically and apply smart micro-spacing ONLY when dense (>80 balls)
    # so rapid waterfall splits stay crisp and sparkling without clipping/mud.
    order = np.argsort(ev_t)
    last_voiced_t = -1.0
    note_step = 0

    for idx in order:
        t0 = float(ev_t[idx])
        cnt = int(ev_count[idx])
        vel = float(ev_vel[idx])
        x = float(ev_x[idx])

        # Early phase (1..48): voice EVERY SINGLE split with 100% fidelity!
        # Dense avalanche phase (49..256): enforce crisp 16ms minimum separation so pops sparkle cleanly.
        min_gap = 0.0 if cnt <= 48 else (0.012 if cnt <= 128 else 0.018)
        if t0 - last_voiced_t < min_gap:
            continue
        last_voiced_t = t0

        # Smoothly climb the pentatonic scale + slightly tighten decay as count rises (1..512)
        progress = math.log2(max(1, cnt)) / 9.0  # 0.0 -> 1.0
        # Walk up scale smoothly with gentle cyclic rise so pitch stays musical & crisp
        scale_pos = min(len(SCALE_HZ) - 1, int(round(progress * (len(SCALE_HZ) - 4))) + (note_step % 4))
        freq = float(SCALE_HZ[scale_pos])
        note_step += 1

        # Clean decay: warm & resonant when solo (0.14s), snappy crystal droplets at 256 (0.032s)
        decay_s = 0.145 * ((0.032 / 0.145) ** (progress ** 0.85))
        # Gain gently scales down during dense waterfall so overall loudness stays super clean
        density_gain = 1.0 if cnt <= 16 else (0.82 if cnt <= 64 else (0.62 if cnt <= 128 else 0.48))

        pop = synth_clean_pop(rng, freq, decay_s, vel) * density_gain

        # Subtle natural stereo pan tied to X wall hit position (never extreme)
        pan = float(np.clip(x * 0.42, -0.45, 0.45))
        g_l = math.cos((pan + 1.0) * math.pi * 0.25)
        g_r = math.sin((pan + 1.0) * math.pi * 0.25)

        s0 = int(round(t0 * SR))
        s1 = min(n_total, s0 + len(pop))
        if s1 > s0:
            seg = pop[: s1 - s0]
            stereo[s0:s1, 0] += seg * g_l
            stereo[s0:s1, 1] += seg * g_r

    # Trim to exact duration + gentle soft-clip safety + calm comfortable volume (-7.5 dBFS peak)
    n_out = int(round(dur * SR))
    buf = stereo[:n_out]
    peak = float(np.max(np.abs(buf)))
    if peak > 1e-6:
        buf = buf * (0.42 / peak)

    # Gentle 40ms tail fade only at very end
    fade_n = min(int(0.04 * SR), n_out)
    buf[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]

    # Write 16-bit PCM WAV via ffmpeg
    raw_f32 = out_wav.with_suffix(".f32.raw")
    buf.astype(np.float32).tofile(raw_f32)
    subprocess.run([
        "ffmpeg", "-nostdin", "-y", "-v", "error",
        "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw_f32),
        "-c:a", "pcm_s16le", str(out_wav)
    ], check=True)
    raw_f32.unlink(missing_ok=True)
    print(f"[double_honest_2d/audio] Rendered minimalist audio -> {out_wav} ({dur:.2f}s, {note_step} voiced pops)")


def main() -> None:
    sim_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/double_honest_2d/sim.npz")
    out_wav = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/double_honest_2d/double_honest_2d.wav")
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    render_audio(sim_path, out_wav)


if __name__ == "__main__":
    main()
