"""Audio synthesizer for jellyfish/ — "watch this crystal jellyfish pulse in deep space".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Deep abyssal crystal harp + bioluminescent marimba pulse swells (exact 12.00s seamless loop):
- 4 lush slow harmonic chords aligned to each graceful jellyfish contraction pulse (F#m9 -> Dmaj9 -> Amaj9 -> E6/9)
- Delicate descending crystalline tentacle shimmer chimes rippling after every contraction
- Warm submarine sub-marimba pulse glow + cathedral oceanic reverb (wrap-around seamless!)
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


def abyss_pad(midi, dur=3.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.28)) * np.exp(-t / (0.48 * dur))
    y = 0.80 * np.sin(2 * np.pi * freq * t) + 0.16 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    n_pulses = int(d["n_pulses"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 4 dreamy bioluminescent harmonic chords (3.00s each -> 12.00s seamless progression!)
    # F#m9 -> Dmaj9 -> Amaj9 -> E6/9 (resolves magically back into F#m9!)
    CHORDS = [
        (42, [54, 61, 64, 68, 73, 76, 80, 85]),  # F#m9
        (38, [50, 57, 61, 66, 69, 73, 78, 81]),  # Dmaj9
        (45, [57, 64, 68, 71, 73, 76, 80, 83]),  # Amaj9
        (40, [52, 59, 61, 64, 68, 71, 76, 80]),  # E6/9
    ]

    dt_pulse = dur / n_pulses  # 3.00s per pulse
    for p_idx in range(n_pulses):
        t0 = p_idx * dt_pulse + 0.18
        bass_m, notes = CHORDS[p_idx % len(CHORDS)]

        # Deep warm oceanic bass pulse swell
        mb = pitch_shift(mar2, bass_m - 36)
        add_wrap(buf, mb[:int(2.6 * SR)], t0, gain=0.46, pan=0.0)
        add_wrap(buf, abyss_pad(bass_m + 12, dur=3.1), t0, gain=0.14, pan=0.0)

        # Warm glowing pad chord on bell contraction
        for k, m in enumerate(notes[:4]):
            pan = -0.35 + 0.23 * k
            add_wrap(buf, abyss_pad(m, dur=3.0), t0 + k * 0.08, gain=0.085, pan=pan)

        # Floating bioluminescent crystal chime droplets rippling down the 16 tentacles!
        for j, m in enumerate(notes):
            tj = t0 + 0.12 + j * 0.28
            pan = 0.58 * np.sin(j * 1.15 + p_idx * 1.4)
            if m < 72:
                mc = pitch_shift(mar4, m - 60)
                add_wrap(buf, mc[:int(1.2 * SR)], tj, gain=0.22, pan=pan * 0.8)
            g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
            add_wrap(buf, g[:int(1.9 * SR)], tj, gain=0.19 if j < 5 else 0.14, pan=pan)

    # Lush oceanic deep-space cathedral reverb (exact seamless wrap!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(53, 0.30), (109, 0.24), (187, 0.18), (293, 0.13), (431, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 240) * decay
    mix = buf + wet * 0.62

    mix = np.tanh(mix * 1.12) / np.tanh(1.12)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
