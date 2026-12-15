"""Audio synthesizer for soulmate/ ("send this to who calms your chaos").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Emotional contrast sound design on real CC0 VSCO2 Glockenspiel + Marimba + warm felt resonance:
- 0.0 -> 2.8 s: restless, tense, syncopated minor crystalline ticks (racing anxious thoughts!)
- 2.8 -> 4.6 s: warm descending breath as the peace orb enters
- 4.6 -> 10.45 s: lush, tender, slow Eb-Major-9th peace progression melting every storm into calm!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"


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


def warm_pad(midi, dur=3.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.14)) * np.exp(-t / (0.48 * dur))
    y = 0.80 * np.sin(2 * np.pi * freq * t) + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.65)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_enter = float(d["t_enter"])
    t_touch = float(d["t_touch"])
    t_dissolve = float(d["t_dissolve"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Restless chaotic opening (0.08 -> 2.85 s): fast erratic minor crystal ticks slowing as peace arrives!
    chaos_notes = [75, 74, 79, 77, 72, 82, 74, 75, 80, 77, 79, 74, 75, 72, 79, 77, 74, 75, 80, 77]
    t = 0.08
    k = 0
    while t < t_touch - 0.15:
        u = max(0.0, (t - t_enter) / (t_touch - t_enter))
        # Fast anxious 110ms -> slows peacefully to 340ms as they walk in!
        dt = 0.115 + 0.24 * (u ** 1.4)
        m = chaos_notes[k % len(chaos_notes)]
        g = pitch_shift(glock5, m - 72)
        L = min(len(g), int(0.28 * SR))
        g = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.10 * SR))
        add_wrap(buf, g, t, gain=0.26 * (1.0 - 0.45 * u), pan=float(0.68 * np.sin(k * 1.9)))
        t += dt
        k += 1

    # 2. Gentle warm arrival chord at t_enter = 2.80 s (Cm9 softening into light)
    add_wrap(buf, pitch_shift(mar2, 0)[:int(1.8 * SR)], t_enter, gain=0.38, pan=0.0)
    for m_p in [48, 55, 62, 67]:
        add_wrap(buf, warm_pad(m_p, dur=2.2), t_enter, gain=0.10, pan=0.0)

    # 3. T_TOUCH = 4.60 s -> 10.45 s: PURE PEACE!! Lush slow Eb-Major-9th -> Ab-Major-9th -> Eb-Major-9th!
    PEACE_CHORDS = [
        (t_touch,      39, [58, 63, 67, 70, 74, 79]),   # Ebmaj9 ("and everything slows down...")
        (t_touch + 2.2, 44, [60, 63, 67, 70, 75, 79]),  # Abmaj9 (warm tender swell)
        (t_touch + 4.0, 39, [58, 63, 67, 70, 74, 79, 82]),  # Ebmaj9 ("some people just feel like peace")
    ]
    for tc, bm, notes in PEACE_CHORDS:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.2 * SR)], tc, gain=0.50, pan=0.0)
        for j, m in enumerate(notes):
            t_n = tc + j * 0.085  # Slow, loving harp-like roll!
            if m < 72:
                sig = pitch_shift(mar4, m - 60)[:int(1.4 * SR)]
                add_wrap(buf, sig, t_n, gain=0.22, pan=(j - 3.0) * 0.16)
            else:
                sig = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))[:int(1.9 * SR)]
                add_wrap(buf, sig, t_n, gain=0.28, pan=(j - 3.0) * 0.18)
            add_wrap(buf, warm_pad(m - 12 if m >= 72 else m, dur=2.6), tc, gain=0.08, pan=(j - 3.0) * 0.14)

    # 4. Gentle dissolving ripples back to frame 0 (t_dissolve -> dur - 0.15)
    for k, m in enumerate([79, 77, 75, 74, 72]):
        td = t_dissolve + k * 0.25
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(0.55 * SR)], td, gain=0.18, pan=(2.0 - k) * 0.18)

    # Dreamy intimate cinematic hall reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(37, 0.26), (71, 0.19), (119, 0.14), (191, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 160) * decay
    mix = buf + wet * 0.52

    mix = np.tanh(mix * 1.20) / np.tanh(1.20)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
