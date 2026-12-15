"""Audio synthesizer for cardioid/ — "watch straight lines weave a heart".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + ethereal crystalline string-art harp glissandos:
- Shimmering plucked harp waves climbing smoothly into each exact integer resonance:
  x2 HEART CARDIOID (2.2s) -> x3 NEPHROID (5.1s) -> x4 TREFOIL (7.65s) -> x5 LOTUS (9.9s)!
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


def harp_pad(midi, dur=2.6):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.04)) * np.exp(-t / (0.45 * dur))
    y = 0.76 * np.sin(2 * np.pi * freq * t) + 0.24 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.65)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 4 Mathematical Envelope Milestones: sweeping harp glissando leading INTO each exact integer bloom!
    STAGES = [
        # (t_sweep0, t_bloom, bass_midi, chord_midis)
        (0.15, 2.20, 48, [60, 64, 67, 71, 74, 79, 84]),  # x2 CARDIOID HEART (Cmaj9!)
        (3.40, 5.10, 45, [57, 64, 69, 72, 76, 81, 88]),  # x3 NEPHROID (Am9!)
        (6.10, 7.65, 41, [53, 60, 65, 69, 72, 76, 81]),  # x4 TREFOIL (Fmaj9!)
        (8.55, 9.90, 43, [55, 62, 67, 71, 74, 79, 86]),  # x5 ROYAL LOTUS (Gmaj9 -> resolves to C!)
    ]
    for si, (ts0, tb, bm, chord) in enumerate(STAGES):
        # Sweeping plucked harp arpeggio during the continuous morph!
        n_plucks = 12
        dt_w = (tb - ts0) / n_plucks
        for k in range(n_plucks):
            tk = ts0 + k * dt_w
            m = chord[k % len(chord)] + (12 if k >= len(chord) else 0)
            m = min(94, m)
            pan = -0.60 + 1.20 * (k / (n_plucks - 1))
            g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
            add_wrap(buf, g[:int(0.85 * SR)], tk, gain=0.18 + 0.01 * k, pan=pan)
            if k % 2 == 0:
                mc = pitch_shift(mar4, (m - 12) - 60)
                add_wrap(buf, mc[:int(0.55 * SR)], tk, gain=0.14, pan=-pan * 0.5)

        # Resonant Integer-Lock Chord Bloom right when m hits 2.0, 3.0, 4.0, 5.0!!
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.0 * SR)], tb, gain=0.42, pan=0.0)
        for j, m in enumerate(chord):
            g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
            add_wrap(buf, g[:int(1.8 * SR)], tb + j * 0.032, gain=0.22, pan=-0.52 + 0.17 * j)
            add_wrap(buf, harp_pad(m, dur=2.2), tb, gain=0.10, pan=-0.40 + 0.13 * j)

    # Silky unwind glissando from 10.65 -> 11.90s cleanly into t=0!
    for j, m in enumerate([86, 83, 79, 76, 74, 71, 67, 64]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.75 * SR)], 10.65 + j * 0.14, gain=0.16 * (1.0 - 0.07 * j), pan=0.50 - 0.14 * j)

    # Crystal string-art concert salon reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(39, 0.27), (79, 0.20), (139, 0.14), (217, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 180) * decay
    mix = buf + wet * 0.52

    mix = np.tanh(mix * 1.16) / np.tanh(1.16)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
