"""Audio synthesizer for origami/ — "watch 1 flat sheet fold into a crystal crane".

Delicate Japanese Hirajoshi pentatonic crystal fold snaps on CC0 VSCO2 Glockenspiel + Marimba
blooming into a soaring ethereal crane flight chord!

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>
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


def koto_pad(midi, dur=2.5):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.16)) * np.exp(-t / (0.48 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.75)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_s1 = float(d["t_s1"])
    t_s2 = float(d["t_s2"])
    t_s3 = float(d["t_s3"])
    t_crane = float(d["t_crane"])
    t_hold_end = float(d["t_hold_end"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Serene Japanese Yo Pentatonic (D, E, G, A, B -> pure sunlit grace!)
    YO = [62, 64, 67, 69, 71, 74, 76, 79, 81, 83, 86, 88]

    # Delicate stage-synchronized fold arpeggios
    STAGES = [
        (0.20, 38, [62, 69, 74]),
        (t_s1, 43, [67, 71, 74, 79, 76, 74]),
        (t_s2, 45, [69, 74, 76, 81, 79, 76, 81]),
        (t_s3, 47, [71, 74, 79, 81, 83, 86, 88]),
    ]
    for tb, bm, notes in STAGES:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.2 * SR)], tb, gain=0.34, pan=0.0)
        for j, m in enumerate(notes):
            tk = tb + j * 0.26
            pan = -0.48 + 0.16 * j
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            add_wrap(buf, g[:int(1.5 * SR)], tk, gain=0.22, pan=pan)
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.95 * SR)], tk, gain=0.18, pan=-pan * 0.5)

    # SOARING CRYSTAL CRANE BLOOM at t_crane (7.20s) — Radiant D6/9 chord!
    mb_f = pitch_shift(mar2, 38 - 36)
    add_wrap(buf, mb_f[:int(2.8 * SR)], t_crane, gain=0.50, pan=0.0)
    for j, m in enumerate([62, 64, 69, 71, 74, 76, 81, 86]):
        pan = -0.60 + 0.17 * j
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(2.4 * SR)], t_crane + j * 0.04, gain=0.20, pan=pan)
        if m <= 76:
            add_wrap(buf, koto_pad(m, dur=2.7), t_crane, gain=0.084, pan=pan * 0.65)

    # Wingbeat sparkles during flight (8.2 -> 9.8s)
    for k, m in enumerate([86, 81, 83, 88, 81]):
        g = pitch_shift(glock6 if m >= 84 else glock5, m - (84 if m >= 84 else 72))
        add_wrap(buf, g[:int(1.2 * SR)], 8.15 + k * 0.36, gain=0.15, pan=0.48 * np.sin(k * 1.5))

    # Graceful unfold descending chimes [10.15 -> 11.75s]
    for j, m in enumerate([81, 76, 74, 69, 62]):
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(1.0 * SR)], t_hold_end + j * 0.28, gain=0.14 * (1.0 - 0.12 * j), pan=0.38 - 0.19 * j)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(48, 0.30), (102, 0.22), (176, 0.16), (274, 0.11)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 195) * decay
    mix = buf + wet * 0.58

    mix = np.tanh(mix * 1.12) / np.tanh(1.12)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
