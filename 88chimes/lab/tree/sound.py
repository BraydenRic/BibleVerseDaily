"""Audio synthesizer for tree/ — "watch 1 seed grow a crystal tree".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + blossoming organic spring harp resonance:
- 7 ascending exponential branch-splitting marimba + glockenspiel arpeggios (1 -> 2 -> 4 -> ... -> 64!)
- Shimmering 128-petal crystal wind-chime blossom burst at t=7.15s + warm E-major renewal chord!
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Ascending hopeful E-major / E-Lydian fractal growth arpeggios per generation!
GEN_NOTES = [
    [64],                                  # Gen 0: 1 golden seed trunk (E4)
    [68, 71],                              # Gen 1: 2 branches (G#4, B4)
    [71, 73, 76, 80],                      # Gen 2: 4 branches
    [73, 76, 78, 80, 83],                  # Gen 3: 8 branches
    [76, 78, 80, 83, 85, 88],              # Gen 4: 16 branches
    [78, 80, 83, 85, 88, 90, 92],          # Gen 5: 32 branches
    [80, 83, 85, 88, 90, 92, 95, 96],      # Gen 6: 64 branches!
]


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


def spring_pad(midi, dur=3.0):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.08)) * np.exp(-t / (0.45 * dur))
    y = 0.74 * np.sin(2 * np.pi * freq * t) + 0.26 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    gen_t0 = d["gen_t0"]
    t_bloom0 = float(d["t_bloom0"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. 7 exponential branch-sprouting waves (warm wood marimba + sparkling glockenspiel!)
    BASS_PROG = [40, 44, 47, 45, 44, 47, 40]  # E2 -> G#2 -> B2 -> A2 -> G#2 -> B2 -> E2!
    for g_idx, t0 in enumerate(gen_t0):
        t0 = float(t0)
        notes = GEN_NOTES[g_idx]
        mb = pitch_shift(mar2, BASS_PROG[g_idx] - 36)
        add_wrap(buf, mb[:int(1.4 * SR)], t0, gain=0.34 + 0.02 * g_idx, pan=0.0)
        step = 0.72 / max(len(notes), 1)
        for j, m in enumerate(notes):
            pan = -0.52 + 1.04 * (j / max(len(notes) - 1, 1)) if len(notes) > 1 else 0.0
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.65 * SR)], t0 + j * step, gain=0.22, pan=pan * 0.7)
            gl = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
            add_wrap(buf, gl[:int(1.2 * SR)], t0 + j * step, gain=0.24, pan=pan)

    # 2. 128 SAKURA BLOSSOMS BURST OPEN: magical sparkling glass wind-chime cascade at t_bloom0!
    BLOOM = [64, 68, 71, 75, 76, 80, 83, 87, 88, 92, 95]
    for j, m in enumerate(BLOOM):
        gl = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, gl[:int(2.2 * SR)], t_bloom0 + j * 0.072, gain=0.26, pan=-0.65 + 0.13 * j)
        if m <= 83:
            add_wrap(buf, spring_pad(m, dur=2.8), t_bloom0 + j * 0.04, gain=0.11, pan=-0.45 + 0.12 * j)

    # 3. Gentle downward fold chimes back into golden seed!
    for j, m in enumerate([88, 83, 80, 76, 71, 68, 64]):
        gl = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, gl[:int(0.8 * SR)], t_hold1 + j * 0.16, gain=0.14 * (1.0 - 0.10 * j), pan=0.42 - 0.14 * j)

    # Sunlit glass conservatory reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(39, 0.26), (79, 0.19), (137, 0.13), (213, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 175) * decay
    mix = buf + wet * 0.50

    mix = np.tanh(mix * 1.16) / np.tanh(1.16)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
