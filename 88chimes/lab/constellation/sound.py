"""Audio synthesizer for constellation/ — "connect 36 stars · guess the shape".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + ethereal celestial starlight resonance:
- Crisp ascending pentatonic crystal star-chime pings on every star connection (1 -> 36!)
- Soaring heavenly Fmaj9 butterfly bloom chord at 36/36 reveal (t=8.35s)
- Delicate reverse stardust cascade cleanly resetting to frame 0!
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Ethereal F-Lydian / F-major celestial star scale climbing across 3 octaves!
STAR_SCALE = [65, 67, 69, 72, 74, 76, 77, 79, 81, 84, 86, 88, 89, 91, 93]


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


def celesta_pad(midi, dur=2.8):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.05)) * np.exp(-t / (0.44 * dur))
    y = 0.76 * np.sin(2 * np.pi * freq * t) + 0.24 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.6)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    edge_t1 = d["edge_t1"]
    star_pos0 = d["star_pos"][0]
    edges = d["edges"]
    t_draw1 = float(d["t_draw1"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Crisp crystal star connection ping for every single constellation beam!
    for e, te in enumerate(edge_t1):
        te = float(te)
        _, b = edges[e]
        pan = float(np.clip(star_pos0[b, 0] / 2.2, -0.72, 0.72))
        frac = e / max(len(edge_t1) - 1, 1)
        # Climbing melodic arpeggio with magical contour!
        idx_s = int(frac * (len(STAR_SCALE) - 3)) + (e % 3)
        m = STAR_SCALE[min(len(STAR_SCALE) - 1, idx_s)]
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.85 * SR)], te, gain=0.22 + 0.10 * frac, pan=pan)
        if e % 3 == 0:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.55 * SR)], te, gain=0.16, pan=pan * 0.6)

    # 2. Warm floating bass foundations at key architectural phases!
    for tb, bm in [(0.35, 41), (2.40, 43), (4.45, 45), (6.40, 48), (t_draw1, 41)]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.0 * SR)], tb, gain=0.40, pan=0.0)
        add_wrap(buf, celesta_pad(bm + 12, dur=2.4), tb, gain=0.15, pan=0.0)

    # 3. 36/36 BUTTERFLY REVEAL: breathtaking shimmering Fmaj9#11 harp bloom!
    REVEAL_CHORD = [65, 69, 72, 76, 79, 81, 84, 88, 93]
    for j, m in enumerate(REVEAL_CHORD):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(2.2 * SR)], t_draw1 + j * 0.042, gain=0.26, pan=-0.55 + 0.14 * j)
        add_wrap(buf, celesta_pad(m, dur=2.6), t_draw1 + j * 0.035, gain=0.12, pan=-0.45 + 0.11 * j)

    # 4. Gentle sparkling stardust dissolve back to t=0!
    for j, m in enumerate([88, 84, 81, 79, 76, 72, 69, 65]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.8 * SR)], t_hold1 + j * 0.11, gain=0.14 * (1.0 - 0.08 * j), pan=0.45 - 0.13 * j)

    # Vast midnight observatory dome reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(43, 0.27), (89, 0.20), (149, 0.14), (229, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 190) * decay
    mix = buf + wet * 0.54

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
