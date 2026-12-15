"""Audio synthesizer for joyworld/ — Joy to the World (1719 PD) on Cathedral Christmas Crystal Bells.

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


def bell_warm(midi, dur=1.8):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.03)) * np.exp(-t / (0.45 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.6)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    ev_t = d["ev_t"]
    ev_m = d["ev_m"]
    ev_b = d["ev_b"]
    ev_a = d["ev_a"]
    ev_bell = d["ev_bell"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    for i in range(len(ev_t)):
        t = float(ev_t[i])
        m = int(ev_m[i])
        bm = int(ev_b[i])
        acc = float(ev_a[i])
        # Bell 7 (D6) is left (-0.56), Bell 0 (D5) is right (+0.56)
        pan = 0.56 - 1.12 * (float(ev_bell[i]) / 7.0)

        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.25 * SR)], t, gain=0.30 * min(1.3, acc), pan=pan)
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(0.85 * SR)], t, gain=0.22 * min(1.3, acc), pan=pan * 0.6)
        if bm > 0:
            mb = pitch_shift(mar2, bm - 36)
            add_wrap(buf, mb[:int(1.6 * SR)], t, gain=0.38 * min(1.3, acc), pan=0.0)

    # Grand Festive D-Major Christmas Cathedral Finale Chord!
    t_end = float(ev_t[-1])
    for j, cm in enumerate([50, 57, 62, 66, 69, 74, 78, 81, 86]):
        pan = -0.58 + 0.145 * j
        if cm <= 74:
            add_wrap(buf, bell_warm(cm, dur=2.0), t_end, gain=0.11, pan=pan * 0.55)
        if cm >= 62:
            g = pitch_shift(glock5 if cm < 84 else glock6, cm - (72 if cm < 84 else 84))
            add_wrap(buf, g[:int(1.9 * SR)], t_end + j * 0.018, gain=0.20, pan=pan)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(41, 0.28), (89, 0.21), (151, 0.15), (241, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 185) * decay
    mix = buf + wet * 0.52

    mix = np.tanh(mix * 1.16) / np.tanh(1.16)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
