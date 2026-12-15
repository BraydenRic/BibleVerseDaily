"""Audio synthesizer for ember/ — "send this to who kept your light alive".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Deeply emotional cinematic piano-chime arc (exact 12.00s seamless loop):
- 0.0 -> 2.3s: Sparse fragile minor solo chimes (Am9) shivering in the cold dark
- 2.3 -> 5.1s: Warm gentle companion harmony enters (Fmaj7 -> G6)
- 5.1 -> 9.75s: Heart-melting soaring Cmaj9 golden hearth bloom with lush rising crystal chimes!
- 9.75 -> 12.0s: Tender quiet candlelight resolve fading seamlessly back to frame 0!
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


def warm_pad(midi, dur=3.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.25)) * np.exp(-t / (0.48 * dur))
    y = 0.82 * np.sin(2 * np.pi * freq * t) + 0.16 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_touch = float(d["t_touch"])
    t_hold_end = float(d["t_hold_end"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Fragile lonely opening in A minor (0.15 -> 2.15s)
    mb_am = pitch_shift(mar2, 45 - 36)  # A2
    add_wrap(buf, mb_am[:int(2.2 * SR)], 0.20, gain=0.26, pan=0.0)
    for t_n, m in [(0.25, 69), (0.85, 72), (1.45, 76), (2.05, 71)]:
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(1.6 * SR)], t_n, gain=0.19, pan=-0.12)

    # 2. Guardian enters — warm hope swells (Fmaj7 at 2.35s -> G6 at 3.80s)
    for t0, bm, notes in [
        (2.35, 41, [65, 69, 72, 76, 79]),  # Fmaj9
        (3.75, 43, [67, 71, 74, 76, 81]),  # G6/9
    ]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.2 * SR)], t0, gain=0.36, pan=0.0)
        for j, m in enumerate(notes):
            tj = t0 + j * 0.22
            pan = -0.35 + 0.18 * j
            g = pitch_shift(glock5, m - 72)
            add_wrap(buf, g[:int(1.8 * SR)], tj, gain=0.20, pan=pan)
            if j < 3:
                add_wrap(buf, warm_pad(m - 12, dur=2.6), t0, gain=0.075, pan=pan * 0.5)

    # 3. GOLDEN EMBRACE & WARMTH WAVE at t_touch (5.10s) — Cmaj9 -> Fmaj9 -> Cmaj9!
    for t0, bm, chord in [
        (t_touch,      48, [60, 64, 67, 71, 74, 76, 79, 84, 88]),  # Cmaj9 RADIANT BLOOM!
        (t_touch+2.30, 41, [60, 65, 69, 72, 76, 79, 81, 84]),      # Fmaj9 warm embrace!
    ]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.8 * SR)], t0, gain=0.48, pan=0.0)
        for j, m in enumerate(chord):
            tj = t0 + j * 0.085
            pan = -0.62 + 1.24 * (j / max(1, len(chord) - 1))
            if m >= 64:
                g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
                add_wrap(buf, g[:int(2.4 * SR)], tj, gain=0.21, pan=pan)
            if m <= 76:
                add_wrap(buf, warm_pad(m, dur=2.8), t0 + j * 0.04, gain=0.085, pan=pan * 0.6)
            if j % 2 == 0 and m <= 76:
                mc = pitch_shift(mar4, m - 60)
                add_wrap(buf, mc[:int(1.4 * SR)], tj, gain=0.18, pan=pan * 0.5)

    # 4. Tender quiet candlelight outro resolving softly back into Am [9.75 -> 11.75s]
    for j, m in enumerate([79, 76, 74, 72, 69]):
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(1.4 * SR)], t_hold_end + j * 0.36, gain=0.16 * (1.0 - 0.12 * j), pan=0.25 - 0.12 * j)

    # Warm intimate acoustic hall reverb (wrap-around seamless!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(49, 0.29), (103, 0.22), (179, 0.16), (281, 0.11)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 210) * decay
    mix = buf + wet * 0.58

    mix = np.tanh(mix * 1.14) / np.tanh(1.14)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
