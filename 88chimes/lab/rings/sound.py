"""Audio synthesizer for rings/ ("12 spinning rings · wait for alignment").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + polyrhythmic 12-ring orbital harmonic chime cascade:
- Swirling 12-voice harmonic polyrhythm building smoothly toward 50% mirror cross (4.5s) and
  snapping into a colossal 12-note A-Major-9th Cosmic Portal Unison Chord right at T_ALIGN = 9.00 s!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# 12 Ascending A-Major / Lydian harmonic notes — one dedicated pitch per gimbal ring!
RING_MIDI = [69, 71, 73, 75, 76, 78, 80, 81, 83, 85, 87, 88]


def load_sample(path):
    y, sr = sf.read(str(path), always_2d=True)
    y = y.mean(1).astype(np.float32)
    if sr != SR:
        n = int(round(len(y) * SR / sr))
        y = np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y).astype(np.float32)
    return y


def pitch_shift(y, semis):
    rate = 2.0 ** (semis / 12.0)
    idx = np.arange(0, len(y) - 1, rate)
    return np.interp(idx, np.arange(len(y)), y).astype(np.float32)


def add_wrap(buf, sig, t, gain=1.0, pan=0.0):
    N = len(buf)
    i0 = int(round(t * SR)) % N
    gl = gain * np.cos((pan + 1.0) * np.pi / 4.0)
    gr = gain * np.sin((pan + 1.0) * np.pi / 4.0)
    idx = (i0 + np.arange(len(sig))) % N
    np.add.at(buf[:, 0], idx, sig * gl)
    np.add.at(buf[:, 1], idx, sig * gr)


def portal_pad(midi, dur=2.5):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.03)) * np.exp(-t / (0.44 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.35)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_align = float(d["t_align"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. True harmonic polyrhythmic chime pings: Ring i (freq = i+1) chimes on each half-turn crossing!
    for i in range(12):
        m = RING_MIDI[i]
        n_hits = i + 2   # 2..13 harmonic beats converging cleanly on T_ALIGN!
        pan = (i - 5.5) * 0.12
        g_raw = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        L = min(len(g_raw), int(0.45 * SR))
        g = g_raw[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.20 * SR))
        for k in range(1, n_hits):
            tk = t_align * (k / n_hits)
            if 0.08 <= tk < t_align - 0.04:
                add_wrap(buf, g, tk, gain=0.14 + 0.04 * (tk / t_align), pan=pan * float(np.cos(k)))

    # 2. Warm orbital marimba heartbeat pulsing every 0.75s into alignment
    for k in range(12):
        tm = 0.08 + k * 0.74
        if tm < t_align - 0.1:
            mb = pitch_shift(mar4, RING_MIDI[k % 6] - 12 - 60)
            add_wrap(buf, mb[:int(0.55 * SR)], tm, gain=0.22, pan=float(0.45 * np.sin(k * 0.8)))

    # 3. T_ALIGN = 9.00 s: 100% PORTAL ALIGNED!! All 12 rings strike together in a glorious A-Major-9th chord!
    add_wrap(buf, pitch_shift(mar2, 9)[:int(2.2 * SR)], t_align, gain=0.62, pan=0.0)   # Deep A2!
    for i, m in enumerate(RING_MIDI):
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g[:int(2.0 * SR)], t_align + i * 0.015, gain=0.22, pan=(i - 5.5) * 0.14)
    for m_p, amp in [(45, 0.16), (57, 0.13), (64, 0.10), (68, 0.08), (73, 0.08)]:
        add_wrap(buf, portal_pad(m_p, dur=2.4), t_align, gain=amp, pan=0.0)

    # 4. Gentle fan-out unwind shimmer (t_hold1 -> dur - 0.14)
    for k, m in enumerate([88, 85, 81, 78, 76, 73, 69]):
        tu = t_hold1 + k * 0.20
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g[:int(0.55 * SR)], tu, gain=0.20, pan=(3.0 - k) * 0.16)

    # Vast cosmic observatory reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(33, 0.25), (63, 0.18), (111, 0.13), (179, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 150) * decay
    mix = buf + wet * 0.46

    mix = np.tanh(mix * 1.45) / np.tanh(1.45)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
