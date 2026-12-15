"""Audio synthesizer for heartbeat/ — "send this to who makes your heart beat faster".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real tactile bass marimba lub-dub heartbeat pulsing faster (68 -> 122 BPM) under a romantic rose-gold chime melody!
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


def love_pad(midi, dur=2.8):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.16)) * np.exp(-t / (0.48 * dur))
    y = 0.80 * np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    beat_times = d["beat_times"]
    beat_exc = d["beat_exc"]
    t_fast = float(d["t_fast"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Romantic Eb Major / G minor heartbeat progression!
    # 1. Every exact heartbeat (18 lub-dubs accelerating from 68 -> 122 BPM!)
    lub = pitch_shift(mar2, 39 - 36)[:int(0.42 * SR)]  # deep warm Eb2 lub
    dub = pitch_shift(mar2, 46 - 36)[:int(0.32 * SR)]  # warm Bb2 dub
    MELODY = [70, 72, 75, 79, 77, 75, 72, 70, 75, 79, 82, 84, 82, 79, 77, 75, 72, 70]

    for i in range(len(beat_times)):
        tb = float(beat_times[i])
        ex = float(beat_exc[i])
        # Tactile lub-dub heartbeat!
        add_wrap(buf, lub, tb, gain=0.38 + 0.14 * ex, pan=0.0)
        add_wrap(buf, dub, tb + 0.14 * (1.0 - 0.25 * ex), gain=0.22 + 0.10 * ex, pan=0.0)

        # Romantic crystalline chime bloom riding each heartbeat!
        m = MELODY[i % len(MELODY)]
        pan = 0.45 * np.sin(i * 0.9)
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.6 * SR)], tb, gain=0.18 + 0.08 * ex, pan=pan)
        if ex > 0.35:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.9 * SR)], tb, gain=0.16 * ex, pan=pan * 0.6)

    # 2. Heart-melting Ebmaj9 romantic bloom right when companion spark enters (t_fast = 5.20s)!
    for t0, chord in [
        (t_fast,        [51, 58, 63, 67, 70, 74, 79, 82, 87]),  # Ebmaj9
        (t_fast + 2.30, [56, 60, 63, 67, 72, 75, 79, 84]),      # Abmaj9
    ]:
        for j, m in enumerate(chord):
            pan = -0.60 + 1.20 * (j / max(1, len(chord) - 1))
            if m <= 74:
                add_wrap(buf, love_pad(m, dur=2.6), t0 + j * 0.03, gain=0.085, pan=pan * 0.6)
            if m >= 67:
                g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
                add_wrap(buf, g[:int(2.0 * SR)], t0 + j * 0.055, gain=0.17, pan=pan)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(45, 0.28), (97, 0.21), (167, 0.15), (263, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 190) * decay
    mix = buf + wet * 0.54

    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
