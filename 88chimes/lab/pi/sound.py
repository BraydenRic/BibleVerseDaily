"""Audio synthesizer for pi/ — "watch a circle unroll to prove π = 3.14159".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + mathematical precision crystal scale:
- Delicate rhythmic golden wheel-spoke chimes while unrolling (0 -> 1 -> 2 -> 3)
- Crisp resonant milestone bells right on 1.0, 2.0, 3.0 -> BLAZING D-MAJOR-9TH EUREKA CHORD right on π = 3.14159!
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


def eureka_pad(midi, dur=2.6):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.04)) * np.exp(-t / (0.45 * dur))
    y = 0.76 * np.sin(2 * np.pi * freq * t) + 0.24 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.65)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_cross = d["t_cross"]  # [t_1, t_2, t_3, t_pi]
    t_roll0 = float(d["t_roll0"])
    t_roll1 = float(d["t_roll1"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Precision wheel-unrolling harmonic scale steps (24 crystalline clicks spanning 0 -> pi!)
    PI_SCALE = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86]  # D major pentatonic + 7th
    for k in range(24):
        u = (k + 0.5) / 24.0
        tk = t_roll0 + (t_roll1 - t_roll0) * u
        pan = -0.62 + 1.24 * u
        m = PI_SCALE[min(len(PI_SCALE) - 1, int(u * (len(PI_SCALE) - 1)))]
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(0.45 * SR)], tk, gain=0.18, pan=pan * 0.7)
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.65 * SR)], tk, gain=0.16 + 0.08 * u, pan=pan)

    # 2. Crisp resonant milestone chimes at exact 1.0, 2.0, 3.0!
    M_MILESTONES = [(0, 74, 50, -0.22), (1, 78, 54, 0.14), (2, 81, 57, 0.48)]  # D5, F#5, A5!
    for idx, m, bm, pan in M_MILESTONES:
        tc = float(t_cross[idx])
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(1.6 * SR)], tc, gain=0.46, pan=pan)
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.5 * SR)], tc, gain=0.38, pan=0.0)

    # 3. EXACT π = 3.14159 EUREKA BLOOM at t_roll1 (7.95s)!!
    mb_pi = pitch_shift(mar2, 50 - 36)
    add_wrap(buf, mb_pi[:int(2.4 * SR)], t_roll1, gain=0.52, pan=0.0)
    for j, m in enumerate([62, 66, 69, 73, 74, 78, 81, 86, 90]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(2.2 * SR)], t_roll1 + j * 0.035, gain=0.25, pan=-0.55 + 0.14 * j)
        if m <= 81:
            add_wrap(buf, eureka_pad(m, dur=2.3), t_roll1, gain=0.11, pan=-0.40 + 0.12 * j)

    # 4. Crisp smooth rewind zip chimes back to 0!
    for j, m in enumerate([86, 81, 78, 74, 69, 66, 62]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.55 * SR)], t_hold1 + j * 0.16, gain=0.14 * (1.0 - 0.09 * j), pan=0.52 - 0.17 * j)

    # Precision museum acoustic chamber reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(37, 0.26), (77, 0.19), (133, 0.13), (209, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 170) * decay
    mix = buf + wet * 0.48

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
