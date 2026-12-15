"""Audio synthesizer for clair/ (Claude Debussy's Clair de Lune, 1905, Public Domain).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Dreamy, intimate moonlit Debussy piano-celesta using real CC0 VSCO2 Glockenspiel + Marimba +
velvet impressionist harp warmth + deep circular twilight cathedral reverb!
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


def moon_piano(freq, dur=2.8):
    """Soft, luminous Debussy impressionist piano-harp shimmer."""
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.012)) * np.exp(-t / (0.40 * dur))
    y = (0.78 * np.sin(2 * np.pi * freq * t)
         + 0.16 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.35)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.16))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    pond_xy = d["pond_xy"]
    top_midi = d["top_midi"]
    in_midi = d["in_midi"]
    bass1 = d["bass1"]
    bass2 = d["bass2"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    for k in range(len(hit_t)):
        t = float(hit_t[k])
        pan = float(np.clip(pond_xy[k, 0] / 1.2, -0.68, 0.68))
        tm = int(top_midi[k])
        im = int(in_midi[k])
        b1 = int(bass1[k])
        b2 = int(bass2[k])

        # Top melody voice — crystalline moonlight shimmer!
        ft = 440.0 * 2 ** ((tm - 69) / 12.0)
        add_wrap(buf, moon_piano(ft, 2.6), t, gain=0.34, pan=pan)
        add_wrap(buf, pitch_shift(glock5, tm - 72), t, gain=0.22, pan=pan * 0.75)
        add_wrap(buf, pitch_shift(mar4, (tm - 12) - 60), t, gain=0.14, pan=-pan * 0.35)

        # Inner harmony third/sixth voice (slightly rolled 18ms like a concert grand pianist!)
        fi = 440.0 * 2 ** ((im - 69) / 12.0)
        add_wrap(buf, moon_piano(fi, 2.4), t + 0.018, gain=0.26, pan=pan * 0.4)
        add_wrap(buf, pitch_shift(glock5, im - 72), t + 0.018, gain=0.14, pan=-pan * 0.4)

        # Deep warm impressionist bass foundation!
        if b1 > 0:
            add_wrap(buf, pitch_shift(mar2, b1 - 36), t, gain=0.32, pan=-0.16)
            add_wrap(buf, moon_piano(440 * 2 ** ((b1 - 69) / 12), 3.2), t, gain=0.24, pan=0.0)
        if b2 > 0:
            add_wrap(buf, pitch_shift(mar4, b2 - 60), t + 0.028, gain=0.18, pan=+0.16)
            add_wrap(buf, moon_piano(440 * 2 ** ((b2 - 69) / 12), 2.8), t + 0.028, gain=0.18, pan=0.0)

    # Dreamy lush circular moonlit cathedral reverb -> 100% seamless loop!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(41, 0.26), (73, 0.20), (113, 0.15), (167, 0.10)]:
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
