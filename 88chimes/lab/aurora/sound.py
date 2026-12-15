"""Audio synthesizer for aurora/ — "watch 12 ribbons weave the northern lights".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + ethereal Nordic glass-harp aurora resonance:
- Each of the 12 northern lights ribbons enters with a crystalline upward arpeggio shimmer
- Builds from a solitary arctic chime into a breathtaking panoramic Lydian cathedral canopy!
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Ascending ethereal G-Lydian northern lights chime entries for all 12 ribbons!
RIBBON_NOTES = [
    [67, 74, 79],          # 1: G4-D5-G5
    [71, 78, 83],          # 2: B4-F#5-B5
    [73, 78, 85],          # 3: C#5-F#5-C#6 (Lydian magic!)
    [74, 79, 86],          # 4: D5-G5-D6
    [76, 83, 88],          # 5: E5-B5-E6
    [78, 85, 90],          # 6: F#5-C#6-F#6
    [79, 83, 86, 91],      # 7
    [74, 78, 81, 86],      # 8
    [76, 79, 83, 88],      # 9
    [78, 81, 85, 90],      # 10
    [79, 83, 86, 91],      # 11
    [79, 83, 86, 90, 91],  # 12: FULL AURORA CANOPY!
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


def aurora_shimmer(midi, dur=3.0):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.14)) * np.exp(-t / (0.45 * dur))
    # Gentle shimmering chorused detune for glacial northern lights aura!
    y = (
        0.52 * np.sin(2 * np.pi * freq * t)
        + 0.28 * np.sin(2 * np.pi * (freq * 1.003) * t)
        + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.9)
    )
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    ribbon_t0 = d["ribbon_t0"]
    t_peak0 = float(d["t_peak0"])
    t_fade0 = float(d["t_fade0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Each of the 12 ribbons weaves in with a sweeping stereo chime arpeggio!
    for r, t0 in enumerate(ribbon_t0):
        t0 = float(t0)
        notes = RIBBON_NOTES[r]
        pan_base = -0.58 + 1.16 * (r / 11.0)
        for j, m in enumerate(notes):
            g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
            add_wrap(buf, g[:int(1.6 * SR)], t0 + j * 0.085, gain=0.22 + 0.01 * r, pan=float(np.clip(pan_base + (j - 1) * 0.14, -0.8, 0.8)))
        add_wrap(buf, aurora_shimmer(notes[0] - 12, dur=2.8), t0, gain=0.12, pan=pan_base * 0.6)

    # 2. Deep glacial Arctic marimba bass swells
    for tb, bm in [(0.15, 43), (2.55, 45), (4.90, 47), (t_peak0, 43)]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], tb, gain=0.40, pan=0.0)
        add_wrap(buf, aurora_shimmer(bm + 12, dur=3.2), tb, gain=0.16, pan=0.0)

    # 3. Full 12-ribbon Northern Lights Cathedral Swell at t_peak0!
    for j, m in enumerate([67, 71, 74, 78, 81, 85, 86, 91]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(2.2 * SR)], t_peak0 + j * 0.06, gain=0.22, pan=-0.65 + 0.18 * j)
        add_wrap(buf, aurora_shimmer(m, dur=3.0), t_peak0, gain=0.10, pan=-0.50 + 0.14 * j)

    # 4. Gentle starlight dissolve cascade
    for j, m in enumerate([86, 83, 79, 78, 74, 71, 67]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.8 * SR)], t_fade0 + j * 0.14, gain=0.13 * (1.0 - 0.10 * j), pan=0.45 - 0.15 * j)

    # Vast Arctic fjord cathedral reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(47, 0.28), (97, 0.21), (163, 0.15), (241, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 210) * decay
    mix = buf + wet * 0.56

    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
