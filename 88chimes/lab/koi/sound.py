"""Audio synthesizer for koi/ — "2 golden koi · yin and yang".

Ultra-calm D-major Japanese/Zen pentatonic on CC0 VSCO2 Marimba + Glockenspiel water chimes
+ silky 6-second inhale / 6-second exhale breathing swell pad!

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>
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


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Silky 6s-inhale / 6s-exhale warm Zen singing-bowl harmonic breath bed (exact seamless!)
    t = np.arange(N, dtype=np.float32) / SR
    breath_env = 0.45 + 0.55 * (0.5 - 0.5 * np.cos(2.0 * np.pi * t / dur))
    f_d3 = 146.83  # D3
    f_a3 = 220.00  # A3 (pure fifth!)
    f_fs4 = 369.99 # F#4 (serene major third!)
    pad_l = (0.48 * np.sin(2 * np.pi * f_d3 * t) + 0.30 * np.sin(2 * np.pi * f_a3 * t) + 0.16 * np.sin(2 * np.pi * f_fs4 * t)) * breath_env
    pad_r = (0.48 * np.sin(2 * np.pi * f_d3 * t + 0.12) + 0.30 * np.sin(2 * np.pi * f_a3 * t + 0.25) + 0.16 * np.sin(2 * np.pi * f_fs4 * t + 0.35)) * breath_env
    buf[:, 0] += pad_l * 0.115
    buf[:, 1] += pad_r * 0.115

    # 2. Gentle D-major Zen Pentatonic water-lily marimba & crystal glockenspiel melody (0.25 -> 11.45s)
    # D, E, F#, A, B (MIDI: 62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86)
    MELODY = [
        # Inhale (ascending serene wave, 0.25 -> 5.75s)
        (0.25, 62, 0.26, -0.35), (1.00, 66, 0.24, 0.25), (1.75, 69, 0.28, -0.20),
        (2.50, 74, 0.30, 0.40),  (3.25, 76, 0.26, -0.30), (4.00, 78, 0.28, 0.32),
        (4.75, 81, 0.30, -0.25), (5.50, 86, 0.32, 0.18),
        # Exhale (gentle descending cascade back home to D, 6.25 -> 11.25s)
        (6.25, 83, 0.28, -0.38), (7.00, 81, 0.26, 0.32), (7.75, 78, 0.26, -0.28),
        (8.50, 74, 0.28, 0.26),  (9.25, 71, 0.24, -0.22), (10.00, 69, 0.24, 0.20),
        (10.75, 66, 0.22, -0.18), (11.35, 62, 0.20, 0.12),
    ]
    for tk, m, g_amp, pan in MELODY:
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.8 * SR)], tk, gain=g_amp * 0.72, pan=pan)
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(1.2 * SR)], tk + 0.015, gain=g_amp * 0.65, pan=-pan * 0.5)

    # Soft warm low marimba Zen bell anchor at t=0.20 (inhale) and t=6.00 (exhale crest)
    for tb, bm in [(0.20, 38), (3.10, 45), (6.00, 50), (9.00, 45)]:  # D2 -> A2 -> D3 -> A2
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], tb, gain=0.28, pan=0.0)

    # Luscious Temple Pond Reverb (wrapped seamlessly modulo N!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(54, 0.32), (114, 0.24), (192, 0.18), (298, 0.13)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 210) * decay
    mix = buf + wet * 0.62

    mix = np.tanh(mix * 1.10) / np.tanh(1.10)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.82 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
