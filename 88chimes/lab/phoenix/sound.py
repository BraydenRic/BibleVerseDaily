"""Audio synthesizer for phoenix/ — "from ashes to gold · watch it rise".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Epic inspiring heroic orchestral-chime arc (Dm -> Bb -> C -> D MAJOR TRIUMPHANT REBIRTH CHORD!!):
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


def hero_pad(midi, dur=2.8):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.14)) * np.exp(-t / (0.48 * dur))
    y = 0.72 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.8) + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.4)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_rise0 = float(d["t_rise0"])
    t_rise1 = float(d["t_rise1"])
    t_hold_end = float(d["t_hold_end"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Smoldering ashes in D minor (0.15 -> 1.90s)
    mb0 = pitch_shift(mar2, 38 - 36)
    add_wrap(buf, mb0[:int(2.2 * SR)], 0.20, gain=0.34, pan=0.0)
    for tk, m in [(0.25, 62), (0.80, 65), (1.35, 69)]:
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(1.4 * SR)], tk, gain=0.18, pan=-0.15)

    # 2. Rising fiery thermal vortex arpeggio (1.90 -> 6.75s: Bb -> C -> Dm -> A7sus4 -> SOARING!)
    RISE_NOTES = [
        62, 65, 69, 70, 74, 77, 79, 81, 82, 84, 86, 88, 90, 93
    ]
    for k in range(48):
        u = k / 47.0
        tk = t_rise0 + (t_rise1 - t_rise0) * (u ** 0.90)
        idx_n = min(len(RISE_NOTES) - 1, int(u * (len(RISE_NOTES) - 1)))
        m = RISE_NOTES[idx_n]
        pan = 0.65 * np.sin(2.0 * np.pi * u * 3.0)
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.2 * SR)], tk, gain=0.15 + 0.08 * u, pan=pan)
        if k % 3 == 0:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.8 * SR)], tk, gain=0.20, pan=pan * 0.6)

    for tb, bm in [(2.10, 46), (3.65, 48), (5.20, 45)]:  # Bb -> C -> A!
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.0 * SR)], tb, gain=0.40, pan=0.0)

    # 3. RISE AGAIN — TRIUMPHANT D MAJOR PICARDY REBIRTH CATHEDRAL CHORD at t_rise1 (6.75s)!!
    mb_p = pitch_shift(mar2, 38 - 36)
    add_wrap(buf, mb_p[:int(3.2 * SR)], t_rise1, gain=0.58, pan=0.0)
    for j, m in enumerate([50, 57, 62, 66, 69, 74, 78, 81, 86, 90, 93]):
        pan = -0.68 + 0.136 * j
        tj = t_rise1 + j * 0.032
        if m <= 78:
            add_wrap(buf, hero_pad(m, dur=3.0), tj, gain=0.095, pan=pan * 0.6)
        if m >= 62:
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            add_wrap(buf, g[:int(2.6 * SR)], tj, gain=0.22, pan=pan)

    # Secondary triumphant wingbeat shimmer chord at 8.35s
    for j, m in enumerate([62, 66, 69, 74, 78, 81, 86]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.8 * SR)], 8.35 + j * 0.04, gain=0.17, pan=-0.50 + 0.17 * j)

    # Graceful falling golden embers [9.80 -> 11.75s]
    for j, m in enumerate([86, 81, 78, 74, 69, 65, 62]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.0 * SR)], t_hold_end + j * 0.24, gain=0.14 * (1.0 - 0.10 * j), pan=0.45 - 0.15 * j)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(43, 0.29), (93, 0.22), (161, 0.16), (257, 0.11)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 195) * decay
    mix = buf + wet * 0.56

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
