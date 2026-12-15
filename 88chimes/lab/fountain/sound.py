"""Audio synthesizer for fountain/ — "every burst doubles the fireworks".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + shimmering crystal firework bursts:
- Rising sparkle whistle on mortar launch
- Crisp airy crystalline firework POP + blossoming harmonic chime chords doubling 1 -> 2 -> 4 -> 8 -> 16 -> 32!
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Ascending lush Eb-major / C-minor-9th luxury firework chime palette per stage
STAGE_CHORDS = [
    [72, 79, 84],                      # 1x: pure sparkling C5-G5-C6
    [74, 79, 86, 91],                  # 2x: D5-G5-D6-G6
    [72, 76, 79, 84, 88],              # 4x: Cmaj9 shimmer
    [74, 77, 81, 86, 89, 93],          # 8x: Dm9 crystalline cascade
    [76, 79, 83, 88, 91, 95],          # 16x: Em9 dazzling volley
    [72, 76, 79, 83, 84, 88, 91, 96],  # 32x: GRAND FINALE full octave golden symphony!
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


def firework_pop(rng, dur=0.45, size=1.0):
    """Tactile bass thump + crisp crystal sparkle crackle tail."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Soft warm distant mortar thump (95 Hz -> 42 Hz)
    f_thump = 42.0 + 68.0 * np.exp(-t / 0.035)
    thump = np.sin(2 * np.pi * np.cumsum(f_thump) / SR) * np.exp(-t / 0.075) * 0.45 * size
    # Shimmering filtered crackle bursts
    noise = rng.standard_normal(n).astype(np.float32)
    # High-pass sparkle by 1st difference
    hp = np.diff(noise, prepend=0.0)
    env = np.exp(-t / (0.14 * size)) * (1.0 - np.exp(-t / 0.004))
    crackle = hp * env * 0.14
    return (thump + crackle).astype(np.float32)


def chime_pad(midi, dur=2.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.025)) * np.exp(-t / (0.42 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.45)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    burst_launch_t = d["burst_launch_t"]
    burst_t = d["burst_t"]
    burst_x = d["burst_x"]
    burst_stage = d["burst_stage"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    rng = np.random.default_rng(8861)
    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Stage-level rising launch shimmer (1 clean crystalline upward sweep per stage!)
    stage_t0 = [0.10, 1.50, 2.95, 4.45, 6.05, 7.65]
    for si, tl0 in enumerate(stage_t0):
        # 4 quick ascending sparkle notes leading up to the burst
        notes = [72 + si * 2, 76 + si * 2, 79 + si * 2, 84 + si * 2]
        for j, m in enumerate(notes):
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            add_wrap(buf, g[:int(0.45 * SR)], tl0 + j * 0.11, gain=0.14 + 0.02 * si, pan=(j - 1.5) * 0.18)

    # 2. Individual crystal firework bursts!
    for b in range(len(burst_t)):
        tb = float(burst_t[b])
        si = int(burst_stage[b])
        pan = float(np.clip(burst_x[b] / 2.2, -0.75, 0.75))
        chord = STAGE_CHORDS[si]
        # Scale gain smoothly by 1/sqrt(stage_count) so 32 bursts bloom magnificently without clipping!
        cnt = 2 ** si
        gain_scale = 1.0 / (cnt ** 0.42)

        # Crisp firework pop + distant bass bloom
        pop = firework_pop(rng, dur=0.45 if si < 5 else 0.70, size=1.05 if si in (0, 5) else 0.80)
        add_wrap(buf, pop, tb, gain=0.42 * gain_scale, pan=pan)

        # Sparkling glockenspiel chord blossom
        m = chord[b % len(chord)]
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.6 * SR)], tb, gain=0.44 * gain_scale, pan=pan)
        if si <= 2 or (b % 2 == 0):
            m2 = chord[(b + 2) % len(chord)]
            g2 = pitch_shift(glock6, m2 - 84)
            add_wrap(buf, g2[:int(1.2 * SR)], tb + 0.045, gain=0.28 * gain_scale, pan=pan * 0.8)

    # 3. Deep warm bass resonance on each stage bloom + Grand Finale celestial choir chord!
    stage_tb = [0.72, 2.08, 3.50, 4.98, 6.56, 8.20]
    bass_notes = [48, 50, 48, 50, 52, 48]  # C3 -> D3 -> C3 -> D3 -> E3 -> C3!
    for si, (tb0, bm) in enumerate(zip(stage_tb, bass_notes)):
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.8 * SR)], tb0, gain=0.38 + 0.04 * si, pan=0.0)
        add_wrap(buf, chime_pad(bm + 12, dur=2.2), tb0, gain=0.18 + 0.03 * si, pan=0.0)
    # Grand Finale soaring shimmer pad at t=8.20s!
    for m, p in [(60, -0.35), (67, 0.35), (72, -0.20), (76, 0.20), (79, 0.0), (84, 0.0)]:
        add_wrap(buf, chime_pad(m, dur=3.1), 8.20, gain=0.14, pan=p)

    # Vast lakeside midnight night-sky reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(43, 0.26), (89, 0.19), (149, 0.14), (227, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 190) * decay
    mix = buf + wet * 0.52

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
