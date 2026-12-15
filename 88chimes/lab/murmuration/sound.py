"""Audio synthesizer for murmuration/ — "watch 500 golden birds fly as 1 mind".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba flock-to-unison harmonic arc (12.00s seamless loop):
- 0.0 -> 2.8s: Delicate scattered high crystal flutter chimes panning across the twilight sky
- 2.8 -> 7.4s: Flutter notes gradually lock onto a soaring ascending E-major pentatonic harmonic stream
- 7.4 -> 9.8s: 100% ONE MIND — majestic sweeping golden harp/chime chord + warm bass swell
- 9.8 -> 12.0s: Graceful shimmering twilight flutter dissolving smoothly back into frame 0!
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


def sky_pad(midi, dur=2.6):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.22)) * np.exp(-t / (0.45 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.6)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    coh = d["coherence"]
    fps = int(d["fps"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # E Major Pentatonic + Lydian sparkle (E4..B6)
    SCALE = [64, 66, 68, 71, 73, 76, 78, 80, 83, 85, 88, 92]
    rng = np.random.default_rng(8702)

    # 1. Continuous flock shimmer stream (96 crystalline bird-wing chimes over 12.00s!)
    N_NOTES = 96
    for k in range(N_NOTES):
        tk = (k / N_NOTES) * dur
        f_idx = min(len(coh) - 1, int(tk * fps))
        c = float(coh[f_idx])
        # When dispersed: random twinkling pan & scale steps; when coherent: sweeping ribbon arpeggio!
        if c < 0.55:
            m = int(SCALE[rng.integers(2, len(SCALE))])
            pan = float(rng.uniform(-0.78, 0.78))
            tj = tk + float(rng.uniform(-0.04, 0.04))
            gain = 0.095 + 0.07 * c
        else:
            # Smooth soaring wave along the ribbon!
            idx_s = int((k * 1) % len(SCALE))
            m = SCALE[idx_s]
            pan = 0.70 * np.sin(2.0 * np.pi * tk / 2.4)
            tj = tk
            gain = 0.14 + 0.06 * c

        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(1.2 * SR)], tj, gain=gain, pan=pan)
        if k % 3 == 0 and c > 0.25:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.85 * SR)], tj, gain=0.14 * c, pan=pan * 0.6)

    # 2. Warm uplifting chord progression building into 100% ONE MIND peak at 7.40s!
    PROGRESSION = [
        (0.40, 40, [64, 71, 76]),        # E5 open twilight
        (3.20, 45, [64, 69, 73, 76]),    # Amaj7 rising
        (5.40, 47, [66, 71, 75, 78]),    # Bsus4 soaring
        (7.40, 40, [64, 68, 71, 76, 80, 83, 88]),  # E MAJ9 GRAND ONE MIND CLIMAX!!
        (9.80, 44, [64, 68, 71, 76]),    # G#m/E gentle sunset resolve
    ]
    for t0, bm, chord in PROGRESSION:
        is_peak = (abs(t0 - 7.40) < 0.1)
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], t0, gain=0.50 if is_peak else 0.30, pan=0.0)
        for j, m in enumerate(chord):
            pan = -0.50 + (1.0 * j / max(1, len(chord) - 1))
            if is_peak:
                g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
                add_wrap(buf, g[:int(2.2 * SR)], t0 + j * 0.045, gain=0.22, pan=pan)
            if m <= 80:
                add_wrap(buf, sky_pad(m, dur=2.5 if is_peak else 2.2), t0 + j * 0.04, gain=0.10 if is_peak else 0.065, pan=pan * 0.7)

    # Open twilight sky cathedral reverb (wrap-around seamless!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(41, 0.28), (89, 0.21), (151, 0.15), (241, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 190) * decay
    mix = buf + wet * 0.54

    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
