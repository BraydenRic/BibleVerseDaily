"""Audio synthesizer for gymno/ — Erik Satie's Gymnopédie No. 1 (1888, public domain).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Marimba + Glockenspiel + warm floating felt-bell resonance:
- Authentic 3/4 rocking Gmaj7 / Dmaj7 waltz accompaniment (warm velvety marimba bass + chord!)
- Haunting floating crystal melody (F#5 - A5 - G5 - F#5 - C#5 - B4 - C#5 - D5 - A4)
- Seamless warm reverberant wrap for infinite late-night cozy looping!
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


def felt_bell(midi, dur=2.6):
    """Warm, tender Satie felt-piano / celesta body tone (pure sine + gentle 2nd/3rd harmonics)."""
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.018)) * np.exp(-t / (0.44 * dur))
    y = (
        0.74 * np.sin(2 * np.pi * freq * t)
        + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.55)
        + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.22)
    )
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    beat_s = float(d["beat_s"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Iconic 6-bar 3/4 rocking waltz accompaniment: Gmaj7 (bars 0,2,4) <-> Dmaj7 (bars 1,3,5)!
    for bar in range(6):
        t_bass = (bar * 3.0) * beat_s
        t_chord = (bar * 3.0 + 1.0) * beat_s
        if bar % 2 == 0:
            # Gmaj7: Bass G2 (43), Chord B3 (59) + D4 (62) + F#4 (66)
            bass_m = 43
            chord_ms = [59, 62, 66]
            pan_b = -0.28
        else:
            # Dmaj7: Bass D2 (38), Chord A3 (57) + C#4 (61) + F#4 (66)
            bass_m = 38
            chord_ms = [57, 61, 66]
            pan_b = 0.28

        # Deep warm bass note (marimba + soft felt body)
        mb = pitch_shift(mar2, bass_m - 36)
        add_wrap(buf, mb[:int(1.8 * SR)], t_bass, gain=0.40, pan=pan_b)
        add_wrap(buf, felt_bell(bass_m + 12, dur=2.2), t_bass, gain=0.16, pan=pan_b)

        # Lush Beat-2 waltz chord (rolled slightly 14ms for expressive acoustic warmth!)
        for j, cm in enumerate(chord_ms):
            mc = pitch_shift(mar4, cm - 60)
            add_wrap(buf, mc[:int(1.5 * SR)], t_chord + j * 0.014, gain=0.22, pan=pan_b * 0.6 + (j - 1) * 0.14)
            add_wrap(buf, felt_bell(cm, dur=2.1), t_chord + j * 0.014, gain=0.11, pan=(j - 1) * 0.16)

    # 2. Haunting Satie melody (Bars 3-6): real crystal glockenspiel sparkle + warm felt-bell sing!
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        pan = float(np.clip((m - 74) / 14.0, -0.52, 0.52))
        is_last = (k == len(hit_t) - 1)
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        L = min(len(g), int((2.4 if is_last else 1.45) * SR))
        add_wrap(buf, g[:L], t, gain=0.34, pan=pan)
        add_wrap(buf, felt_bell(m, dur=2.8 if is_last else 1.85), t, gain=0.30, pan=pan * 0.8)

    # Dreamy Parisian hall shimmer (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(37, 0.25), (71, 0.18), (119, 0.13), (189, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 160) * decay
    mix = buf + wet * 0.50

    mix = np.tanh(mix * 1.12) / np.tanh(1.12)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
