"""Audio synthesizer for moonlight/ (Beethoven's Moonlight Sonata) using real CC0 chimes + marimba!

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Haunting, warm velvet piano-harp triplets + deep C#m-B-A-F#-G# marimba octave bass with
circular cathedral reverb for an infinitely seamless mesmerizing loop!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

BASS_MAP = {
    0:  [37, 49],
    12: [35, 47],
    24: [33, 45],
    30: [30, 42],
    36: [32, 44],
    42: [32, 44],
}
TOP_MELODY = {24: 68, 36: 68, 45: 68}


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


def velvet_harp(freq, dur=2.2):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.005)) * np.exp(-t / (0.38 * dur))
    y = (0.72 * np.sin(2 * np.pi * freq * t)
         + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.24)
         + 0.08 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.11))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    midi = d["midi"]
    str_x = d["str_x"]
    note_str = d["note_str"]

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar_c4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar_c2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    for i in range(len(midi)):
        t = float(hit_t[i])
        m = int(midi[i])
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        pan = float(np.clip(str_x[note_str[i]] * 0.72, -0.72, 0.72))

        # Warm intimate moonlit triplet voice (velvet harp + soft marimba + subtle upper crystal sparkle!)
        add_wrap(buf, velvet_harp(f, 1.85), t, gain=0.28, pan=pan)
        add_wrap(buf, pitch_shift(mar_c4, m - 60), t, gain=0.22, pan=pan * 0.6)
        add_wrap(buf, pitch_shift(glock, (m + 12) - 72), t, gain=0.14, pan=-pan * 0.4)

        if i in BASS_MAP:
            for j, bm in enumerate(BASS_MAP[i]):
                bf = 440.0 * 2 ** ((bm - 69) / 12.0)
                add_wrap(buf, pitch_shift(mar_c2, bm - 36), t + j * 0.02, gain=0.40, pan=-0.12 + j * 0.24)
                add_wrap(buf, velvet_harp(bf, 2.8), t + j * 0.02, gain=0.24, pan=0.0)

        if i in TOP_MELODY:
            tm = TOP_MELODY[i]
            tf = 440.0 * 2 ** ((tm - 69) / 12.0)
            add_wrap(buf, pitch_shift(glock, tm - 72), t, gain=0.38, pan=0.15)
            add_wrap(buf, velvet_harp(tf, 2.4), t, gain=0.26, pan=-0.15)

    # Lush circular cathedral reverb -> 100% seamless infinite loop!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(37, 0.22), (61, 0.17), (91, 0.13), (137, 0.09)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.06)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.80 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
