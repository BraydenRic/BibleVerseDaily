"""Audio synthesizer for orbit/ ("8 planets · wait for grand alignment") using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Each planet has its own resonant pitch in a cosmic Eb-maj9#11 chord (outer Neptune low warm
marimba bass -> inner Mercury sparkling high glockenspiel). Every 12-o'clock crossing rings
its chime until all 8 voices strike simultaneously at SYNC_T in an awe-inspiring celestial chord!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# 8-voice cosmic Eb-maj9#11 chord (inner high -> outer deep resonant bass!)
PLANET_MIDI = [89, 86, 82, 79, 75, 70, 67, 51]  # F6, D6, Bb5, G5, Eb5, Bb4, G4, Eb3!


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


def cosmic_bell(freq, dur=1.65):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / (0.34 * dur))
    y = (0.68 * np.sin(2 * np.pi * freq * t)
         + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.22)
         + 0.10 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.10))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    sync_t = float(d["sync_t"])
    crossings = d["crossings"]  # (t, planet_idx)

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar_c4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar_c2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    for row in crossings:
        ct, k = float(row[0]), int(row[1])
        m = PLANET_MIDI[k]
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        pan = float(((k / 7.0) - 0.5) * 1.1)
        is_sync = abs(ct - sync_t) < 0.03
        boost = 1.45 if is_sync else 1.0

        if k == 7:
            add_wrap(buf, pitch_shift(mar_c2, m - 36), ct, gain=0.45 * boost, pan=0.0)
            add_wrap(buf, cosmic_bell(f, 2.2), ct, gain=0.28 * boost, pan=0.0)
        elif k >= 5:
            add_wrap(buf, pitch_shift(mar_c4, m - 60), ct, gain=0.30 * boost, pan=pan)
            add_wrap(buf, cosmic_bell(f, 1.6), ct, gain=0.22 * boost, pan=-pan * 0.5)
        else:
            add_wrap(buf, pitch_shift(glock, m - 72), ct, gain=0.26 * boost, pan=pan)
            add_wrap(buf, cosmic_bell(f, 1.3), ct, gain=0.18 * boost, pan=-pan * 0.5)

    # Warm cosmic sub-swell anchoring the 8-planet Grand Alignment at sync_t!
    tb = np.arange(int(1.6 * SR), dtype=np.float32) / SR
    sub = np.sin(2 * np.pi * (77.78 * np.exp(-tb * 0.6) + 38.89) * tb) * np.exp(-tb / 0.45) * (1.0 - np.exp(-tb / 0.015))
    add_wrap(buf, sub.astype(np.float32), sync_t, gain=0.55, pan=0.0)

    # Circular cathedral reverb -> 100% seamless infinite cosmic loop!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(37, 0.21), (61, 0.16), (89, 0.12), (131, 0.08)]:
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
