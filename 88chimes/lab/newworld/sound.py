"""Audio synthesizer for newworld/ — Dvorak Symphony No. 9 Largo ("From the New World", 1893, PD).

Soul-stirring warm English-horn/reed harmonic melody + CC0 VSCO2 Glockenspiel & Marimba!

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


def warm_reed(midi, dur=0.95):
    """Expressive warm English-horn / orchestral string harmonic pad."""
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    att = 1.0 - np.exp(-t / 0.08)
    rel = np.exp(-np.maximum(0.0, t - dur * 0.55) / (dur * 0.28))
    vib = 1.0 + 0.0035 * np.sin(2.0 * np.pi * 4.8 * t) * np.minimum(1.0, t / 0.25)
    ph = 2.0 * np.pi * freq * np.cumsum(vib) / SR
    y = 0.64 * np.sin(ph) + 0.24 * np.sin(2.0 * ph) + 0.10 * np.sin(3.0 * ph) * np.exp(-t / 0.8)
    return (y * att * rel).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    ev_t = d["ev_t"]
    ev_midi = d["ev_midi"]
    ev_vel = d["ev_vel"]
    ev_chime = d["ev_chime"]
    t_reveal = float(d["t_reveal"])
    t_hold_end = float(d["t_hold_end"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Warm orchestral bass harmonies (C -> Am -> F -> G -> C -> F -> G -> C!)
    BASS = [
        (0.45, 36), (1.85, 45), (2.62, 41), (3.25, 43), (4.65, 43),
        (5.35, 36), (6.65, 45), (7.38, 41), (7.80, 43),
    ]
    for tb, bm in BASS:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.2 * SR)], tb, gain=0.35, pan=0.0)
        add_wrap(buf, warm_reed(bm + 12, dur=1.8), tb, gain=0.072, pan=0.0)

    # Iconic Largo melody (Glockenspiel shimmer + Marimba warmth + English-horn expressive pad!)
    for k in range(len(ev_t)):
        tk = float(ev_t[k])
        m = int(ev_midi[k])
        v = float(ev_vel[k])
        pan = float((int(ev_chime[k]) / 13.0) * 1.1 - 0.55)
        next_t = float(ev_t[k + 1]) if k + 1 < len(ev_t) else t_reveal + 1.8
        ndur = min(1.6, max(0.36, next_t - tk + 0.16))

        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(1.7 * SR)], tk, gain=0.26 * v, pan=pan)
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(1.1 * SR)], tk + 0.01, gain=0.22 * v, pan=pan * 0.5)
        add_wrap(buf, warm_reed(m - 12, dur=ndur), tk, gain=0.145 * v, pan=pan * 0.4)

    # GRAND C-MAJOR "GOIN' HOME" REVEAL CHORD at t_reveal (8.45s)!
    mb_f = pitch_shift(mar2, 36 - 36)
    add_wrap(buf, mb_f[:int(2.8 * SR)], t_reveal, gain=0.50, pan=0.0)
    for j, m in enumerate([60, 64, 67, 72, 76, 79, 84]):
        pan = -0.58 + 0.19 * j
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(2.4 * SR)], t_reveal + j * 0.038, gain=0.20, pan=pan)
        if m <= 76:
            add_wrap(buf, warm_reed(m, dur=2.5), t_reveal, gain=0.088, pan=pan * 0.6)

    # Serene sunset fading chimes [10.45 -> 11.75s]
    for j, m in enumerate([79, 76, 74, 72]):
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(1.0 * SR)], t_hold_end + j * 0.28, gain=0.14 * (1.0 - 0.14 * j), pan=0.35 - 0.22 * j)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(50, 0.31), (108, 0.23), (186, 0.17), (290, 0.12)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 200) * decay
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
