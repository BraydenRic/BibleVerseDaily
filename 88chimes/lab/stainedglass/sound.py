"""Audio synthesizer for stainedglass/ — "watch 1 shard become a cathedral window".

Cathedral pipe-organ warm harmonic swell + sparkling ascending crystal rosette chimes in C Major!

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


def organ_pipe(midi, dur=2.6):
    """Warm resonant cathedral pipe-organ tone (principal 8' + octave 4' + twelfth)."""
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.14)) * np.exp(-np.maximum(0.0, t - dur * 0.52) / (dur * 0.28))
    y = (
        0.58 * np.sin(2 * np.pi * freq * t)
        + 0.25 * np.sin(2 * np.pi * freq * 2.0 * t)
        + 0.11 * np.sin(2 * np.pi * freq * 3.0 * t)
        + 0.06 * np.sin(2 * np.pi * freq * 4.0 * t)
    )
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_bloom0 = float(d["t_bloom0"])
    t_bloom1 = float(d["t_bloom1"])
    t_hold_end = float(d["t_hold_end"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 5 Ring Bloom Cathedral Chords: C -> Am7 -> Fmaj7 -> G6 -> Cmaj9!
    RING_CHORDS = [
        (0.45, 36, [60, 64, 67, 72]),
        (1.90, 45, [64, 67, 72, 76]),
        (3.40, 41, [65, 69, 72, 76, 79]),
        (5.00, 43, [67, 71, 74, 79, 83]),
        (6.55, 43, [71, 74, 79, 83, 86]),
    ]
    for tb, bm, chord in RING_CHORDS:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.2 * SR)], tb, gain=0.35, pan=0.0)
        add_wrap(buf, organ_pipe(bm + 12, dur=2.2), tb, gain=0.088, pan=0.0)
        for j, m in enumerate(chord):
            tk = tb + j * 0.22
            pan = -0.52 + 0.26 * (j % 5)
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            add_wrap(buf, g[:int(1.6 * SR)], tk, gain=0.22, pan=pan)
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(1.0 * SR)], tk, gain=0.17, pan=-pan * 0.5)

    # 129 / 129 CATHEDRAL COMPLETE — Majestic Sunbeam Pipe-Organ + Carillon Chorus at t_bloom1 (8.05s)!
    mb_f = pitch_shift(mar2, 36 - 36)
    add_wrap(buf, mb_f[:int(2.8 * SR)], t_bloom1, gain=0.52, pan=0.0)
    for j, m in enumerate([48, 55, 60, 64, 67, 72, 76, 79, 84, 88]):
        pan = -0.62 + 0.14 * j
        if m >= 60:
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            add_wrap(buf, g[:int(2.5 * SR)], t_bloom1 + j * 0.036, gain=0.20, pan=pan)
        if m <= 76:
            add_wrap(buf, organ_pipe(m, dur=2.6), t_bloom1, gain=0.082, pan=pan * 0.6)

    # Graceful cathedral chime fade-return [10.25 -> 11.75s]
    for j, m in enumerate([84, 79, 76, 72, 67]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.0 * SR)], t_hold_end + j * 0.26, gain=0.14 * (1.0 - 0.12 * j), pan=0.40 - 0.20 * j)

    # Vast Gothic Cathedral Reverb
    wet = np.zeros_like(buf)
    for d_ms, decay in [(58, 0.34), (124, 0.26), (214, 0.19), (328, 0.14)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 230) * decay
    mix = buf + wet * 0.64

    mix = np.tanh(mix * 1.12) / np.tanh(1.12)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
