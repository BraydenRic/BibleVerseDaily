"""Audio synthesizer for universe/ — MILESTONE #100: "13.8 billion years in 12s · wait for the end".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Monumental cinematic cosmic symphony in C Major / Lydian:
- 0.00 -> 1.40s: Humming cosmic singularity crystal heartbeat
- 1.40s: BREATHTAKING BIG BANG GOLDEN CHORD EXPLOSION!
- 4.20 -> 7.35s: Swirling cosmic star-formation harp arpeggio (Fmaj9 -> G13 -> Am9)
- 7.35 -> 10.25s: 13.8 BILLION YEARS · AND HERE YOU ARE — tear-jerking Cmaj9 Cathedral Symphony Bloom!
- 10.25 -> 12.00s: Peaceful infinite return back into the primordial heartbeat!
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


def cosmos_pad(midi, dur=3.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.16)) * np.exp(-t / (0.48 * dur))
    y = (
        0.74 * np.sin(2 * np.pi * freq * t)
        + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.9)
        + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.45)
    )
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_bang = float(d["t_bang"])
    t_gal = float(d["t_gal"])
    t_heart = float(d["t_heart"])
    t_end_hold = float(d["t_end_hold"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Singularity humming crystal tension (0.10 -> 1.35s)
    add_wrap(buf, cosmos_pad(48, dur=1.6), 0.05, gain=0.14, pan=0.0)
    for k, tk in enumerate([0.15, 0.55, 0.90, 1.15]):
        g = pitch_shift(glock5, (72 + k * 2) - 72)
        add_wrap(buf, g[:int(0.8 * SR)], tk, gain=0.14 + 0.04 * k, pan=0.0)

    # 2. THE BIG BANG EXPLOSION at t_bang (1.40s)!!
    mb_bb = pitch_shift(mar2, 36 - 36)  # Deep C2 cosmic boom!
    add_wrap(buf, mb_bb[:int(3.0 * SR)], t_bang, gain=0.58, pan=0.0)
    for j, m in enumerate([48, 55, 60, 67, 72, 76, 79, 84, 88]):
        pan = -0.70 + 0.175 * j
        if m <= 72:
            add_wrap(buf, cosmos_pad(m, dur=2.9), t_bang, gain=0.085, pan=pan * 0.6)
        if m >= 60:
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            add_wrap(buf, g[:int(2.2 * SR)], t_bang + j * 0.025, gain=0.20, pan=pan)

    # 3. Star & Galaxy Formation sweeping arpeggio (2.40 -> 7.35s: Fmaj9 -> G6/9 -> Am9!)
    GAL_SCALE = [60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84, 86, 88]
    for k in range(36):
        u = k / 35.0
        tk = 2.40 + (t_heart - 2.40) * u
        m = GAL_SCALE[(k * 2 + (k // 6)) % len(GAL_SCALE)]
        pan = 0.68 * np.sin(2.0 * np.pi * u * 2.5)
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.4 * SR)], tk, gain=0.14 + 0.04 * u, pan=pan)
        if k % 4 == 0:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(1.0 * SR)], tk, gain=0.16, pan=pan * 0.6)

    for tb, bm, pnotes in [
        (t_gal,        41, [53, 57, 60, 64]),  # Fmaj7 Galaxy birth!
        (t_gal + 1.60, 43, [55, 59, 62, 67]),  # G6 Earth forms!
    ]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.2 * SR)], tb, gain=0.40, pan=0.0)
        for j, pm in enumerate(pnotes):
            add_wrap(buf, cosmos_pad(pm, dur=2.2), tb, gain=0.070, pan=-0.35 + 0.22 * j)

    # 4. 13.8 BILLION YEARS · AND HERE YOU ARE — GRAND HEART-MELTING C-MAJOR-9 SYMPHONY BLOOM (7.35s)!!
    mb_you = pitch_shift(mar2, 36 - 36)
    add_wrap(buf, mb_you[:int(3.2 * SR)], t_heart, gain=0.58, pan=0.0)
    mb_oct = pitch_shift(mar2, 48 - 36)
    add_wrap(buf, mb_oct[:int(3.0 * SR)], t_heart + 0.02, gain=0.42, pan=0.0)
    for j, m in enumerate([48, 55, 60, 64, 67, 71, 74, 76, 79, 83, 84, 88, 91]):
        pan = -0.72 + 1.44 * (j / 12.0)
        tj = t_heart + j * 0.038
        if m <= 76:
            add_wrap(buf, cosmos_pad(m, dur=3.2), tj, gain=0.095, pan=pan * 0.6)
        if m >= 60:
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            add_wrap(buf, g[:int(2.6 * SR)], tj, gain=0.22, pan=pan)

    # Soft celestial tail closing smoothly back to singularity [10.25 -> 11.75s]
    for j, m in enumerate([88, 84, 79, 76, 72, 67, 60]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.1 * SR)], t_end_hold + j * 0.20, gain=0.14 * (1.0 - 0.10 * j), pan=0.48 - 0.16 * j)

    # Infinite cosmos cathedral reverb (exact seamless wrap!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(53, 0.30), (111, 0.24), (191, 0.18), (307, 0.13), (449, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 230) * decay
    mix = buf + wet * 0.60

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
