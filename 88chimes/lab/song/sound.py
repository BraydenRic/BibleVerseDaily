"""Audio synthesizer for song/ (Beethoven's Fur Elise) using real CC0 glockenspiel + marimba!

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Plays every note on the exact millisecond the marble hits each crystal bar, layered with
warm marimba left-hand arpeggio chords and a seamless wrapped studio reverb tail!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

BASS_CHORDS = {
    8:  [45, 52, 57],
    12: [40, 47, 52],
    16: [45, 52, 57],
    26: [45, 52, 57],
    30: [40, 47, 52],
    34: [45, 52, 57, 64],
}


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
    """Add stereo sound with circular wrap-around so the reverb tail loops with zero click!"""
    N = len(buf)
    i0 = int(round(t * SR)) % N
    gl = gain * np.cos((pan + 1.0) * np.pi / 4.0)
    gr = gain * np.sin((pan + 1.0) * np.pi / 4.0)
    idx = (i0 + np.arange(len(sig))) % N
    np.add.at(buf[:, 0], idx, sig * gl)
    np.add.at(buf[:, 1], idx, sig * gr)


def celesta_note(freq, dur=1.25):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.0022)) * np.exp(-t / (0.30 * dur))
    y = (0.68 * np.sin(2 * np.pi * freq * t)
         + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.16)
         + 0.10 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.07))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    midi = d["midi"]
    key_x = d["key_x"]

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar_c4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar_c2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    for i in range(len(midi)):
        t = float(hit_t[i])
        m = int(midi[i])
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        pan = float(np.clip(key_x[i] * 0.72, -0.72, 0.72))

        # Crisp music-box crystal melody: real VSCO glockenspiel + warm celesta + soft marimba body!
        add_wrap(buf, pitch_shift(glock, m - 72), t, gain=0.46, pan=pan)
        add_wrap(buf, celesta_note(f, 1.15), t, gain=0.22, pan=pan * 0.6)
        add_wrap(buf, pitch_shift(mar_c4, m - 60), t, gain=0.16, pan=-pan * 0.3)

        # Rolling Beethoven left-hand bass accompaniment on phrase cadences!
        if i in BASS_CHORDS:
            for j, bm in enumerate(BASS_CHORDS[i]):
                bf = 440.0 * 2 ** ((bm - 69) / 12.0)
                add_wrap(buf, pitch_shift(mar_c2, bm - 36), t + j * 0.11, gain=0.32, pan=-0.22 + j * 0.15)
                add_wrap(buf, celesta_note(bf, 1.45), t + j * 0.11, gain=0.16, pan=0.18 - j * 0.12)

    # Circular stereo studio reverb so loop seam is 100% seamless!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(31, 0.18), (53, 0.14), (79, 0.10), (113, 0.07)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.08)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.80 / pk

    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
