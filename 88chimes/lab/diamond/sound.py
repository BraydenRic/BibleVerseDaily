"""Audio synthesizer for diamond/ — Milestone #75: "watch coal turn into a diamond".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + escalating tectonic pressure rumble -> crystal diamond chime flash:
- Accelerating low-to-high compression heartbeats (1 -> 100 -> 1,000 -> 10,000 -> 50,000 ATM!)
- Crystalline pressure-snap shimmer right at T_FORM (7.45s) blooming into a blazing brilliant-cut Eb-major diamond chord!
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


def diamond_bell(midi, dur=3.0):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.015)) * np.exp(-t / (0.45 * dur))
    y = 0.70 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7) + 0.08 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.35)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_press0 = float(d["t_press0"])
    t_form = float(d["t_form"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Accelerating tectonic compression pulses climbing from deep coal -> magma -> 50,000 ATM!!
    # 28 pulses accelerating quadratically right into T_FORM!
    SCALE = [51, 53, 55, 58, 60, 63, 65, 67, 70, 72, 75, 77, 79, 82, 84, 87]
    for k in range(28):
        u = (k / 28.0) ** 0.74
        tk = t_press0 + (t_form - t_press0 - 0.12) * u
        frac = k / 27.0
        m = SCALE[min(len(SCALE) - 1, int(frac * (len(SCALE) - 1)))]
        pan = 0.48 * np.sin(k * 0.9)
        if k < 14:
            mb = pitch_shift(mar2, (m - 12) - 36)
            add_wrap(buf, mb[:int(0.75 * SR)], tk, gain=0.28 + 0.12 * frac, pan=pan * 0.4)
        mc = pitch_shift(mar4, m - 60)
        add_wrap(buf, mc[:int(0.45 * SR)], tk, gain=0.22 + 0.14 * frac, pan=pan * 0.7)
        if k >= 8:
            g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
            add_wrap(buf, g[:int(0.75 * SR)], tk, gain=0.14 + 0.24 * frac, pan=pan)

    # 2. 50,000 ATM DIAMOND BIRTH AT T_FORM (7.45s): blazing crystalline prism symphony!!
    mb_hit = pitch_shift(mar2, 39 - 36)  # Deep Eb2 sub-impact
    add_wrap(buf, mb_hit[:int(2.4 * SR)], t_form, gain=0.52, pan=0.0)
    DIAMOND_CHORD = [63, 67, 70, 74, 75, 79, 82, 86, 87, 91, 94]  # Radiant Eb Major 9th diamond fire!
    for j, m in enumerate(DIAMOND_CHORD):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(2.4 * SR)], t_form + j * 0.032, gain=0.25, pan=-0.65 + 0.13 * j)
        if m <= 82:
            add_wrap(buf, diamond_bell(m, dur=2.9), t_form + j * 0.02, gain=0.11, pan=-0.45 + 0.10 * j)

    # 3. Gentle decompression chime back to 1 atm!
    for j, m in enumerate([87, 82, 79, 75, 70, 63]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.8 * SR)], t_hold1 + j * 0.18, gain=0.14 * (1.0 - 0.10 * j), pan=0.45 - 0.18 * j)

    # Crystal vault hall reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(41, 0.27), (83, 0.20), (143, 0.14), (223, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 185) * decay
    mix = buf + wet * 0.52

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
