"""Audio synthesizer for cymatics/ ("what sound looks like at 432 Hz").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Pure Pythagorean harmonic Chladni acoustic resonance tuned EXACTLY to 144 Hz -> 216 Hz -> 324 Hz -> 432 Hz,
layered with real CC0 VSCO2 Glockenspiel & Marimba chimes pitched precisely to A=432 Hz concert tuning!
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


def singing_plate(freq, dur=2.2):
    """Warm crystalline bowed-metal Chladni resonance plate tone at exact Hz!"""
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.08)) * np.exp(-t / (0.48 * dur))
    y = (
        0.68 * np.sin(2 * np.pi * freq * t)
        + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.9)
        + 0.10 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.45)
    )
    return (y * env).astype(np.float32)


def freq_to_midi(freq):
    return 69.0 + 12.0 * np.log2(freq / 440.0)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 4 Exact Pythagorean Chladni Lock-Ins: 144 Hz, 216 Hz, 324 Hz, 432 Hz!
    LOCKS = [
        (0.04, 144.0, [288.0, 432.0, 576.0]),
        (2.40, 216.0, [432.0, 648.0, 864.0]),
        (5.10, 324.0, [648.0, 864.0, 972.0, 1296.0]),
        (7.90, 432.0, [432.0, 648.0, 864.0, 1080.0, 1296.0, 1728.0]),  # Blazing 432 Hz golden harmonic chord!!
    ]
    for idx_m, (tl, f0, harms) in enumerate(LOCKS):
        is_432 = (idx_m == 3)
        # Bowed Chladni plate fundamental + octave shimmer
        add_wrap(buf, singing_plate(f0, dur=2.6 if is_432 else 1.7), tl, gain=0.26 if is_432 else 0.19, pan=0.0)
        add_wrap(buf, singing_plate(f0 * 2.0, dur=2.3 if is_432 else 1.4), tl, gain=0.14 if is_432 else 0.10, pan=0.0)

        # Deep marimba acoustic anchor pitched to exact f0!
        m_low = freq_to_midi(f0 * 0.5)
        mb = pitch_shift(mar2, m_low - 36.0)
        add_wrap(buf, mb[:int(1.6 * SR)], tl, gain=0.48 if is_432 else 0.34, pan=0.0)

        # Crystalline glockenspiel harmonic chimes locking onto the exact Chladni nodal ratios!
        for j, fh in enumerate(harms):
            mh = freq_to_midi(fh)
            g = pitch_shift(glock5 if mh < 80 else glock6, mh - (72.0 if mh < 80 else 84.0))
            add_wrap(buf, g[:int((2.0 if is_432 else 1.1) * SR)], tl + j * 0.028, gain=0.28 if is_432 else 0.24, pan=(j - 0.5 * (len(harms) - 1)) * 0.24)

    # Shimmering acoustic grain-dance transitions between modes (1.15->2.35, 3.85->5.05, 6.55->7.85, 10.35->11.75)
    SWEEPS = [
        (1.15, 2.30, 144.0, 216.0),
        (3.85, 5.00, 216.0, 324.0),
        (6.55, 7.80, 324.0, 432.0),
        (10.35, 11.65, 432.0, 144.0),
    ]
    for ts0, ts1, fa, fb in SWEEPS:
        n_sh = 14
        for k in range(n_sh):
            u = k / (n_sh - 1)
            tk = ts0 + (ts1 - ts0) * u
            fk = fa * ((fb / fa) ** u) * 2.0
            mk = freq_to_midi(fk)
            g = pitch_shift(glock5 if mk < 80 else glock6, mk - (72.0 if mk < 80 else 84.0))
            L = min(len(g), int(0.32 * SR))
            g = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.14 * SR))
            add_wrap(buf, g, tk, gain=0.16, pan=float(0.58 * np.sin(k * 1.1)))

    # Resonant acoustic laboratory hall shimmer (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(33, 0.25), (61, 0.18), (107, 0.13), (173, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 145) * decay
    mix = buf + wet * 0.46

    mix = np.tanh(mix * 1.32) / np.tanh(1.32)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
