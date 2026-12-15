"""Audio synthesizer for holynight/ — Adolphe Adam's O Holy Night (1847, public domain).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + majestic soaring cathedral organ-harp resonance:
- Authentic 12/8 flowing triplet arpeggio accompaniment (C -> C -> F -> C -> C -> G7 -> C!)
- Radiant soaring crystal chime melody peaking gloriously on high C6 ("shining!")!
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


def cathedral_voice(midi, dur=2.4):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.03)) * np.exp(-t / (0.46 * dur))
    y = (
        0.68 * np.sin(2 * np.pi * freq * t)
        + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
        + 0.10 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.4)
    )
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    eig_s = float(d["eig_s"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Soaring Christmas Cathedral Melody!
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        pan = float(np.clip((m - 77) / 9.0, -0.48, 0.48))
        is_soar = (m >= 81 or k in (3, 9, 14, 20))
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        L = min(len(g), int((2.2 if is_soar else 1.1) * SR))
        add_wrap(buf, g[:L], t, gain=0.44 if is_soar else 0.36, pan=pan)
        add_wrap(buf, cathedral_voice(m, dur=2.2 if is_soar else 1.1), t, gain=0.28 if is_soar else 0.22, pan=pan * 0.65)
        if m == 84:
            # Radiant angelic sparkle overtone on high C6 ("shining!!")
            g_hi = pitch_shift(glock6, 0)
            add_wrap(buf, g_hi[:int(1.8 * SR)], t + 0.015, gain=0.22, pan=0.0)

    # 2. Classic 12/8 Rolling Cathedral Harp Triplets (8 half-bars of 6 eighths each = 48 eighths!)
    # Half-bars: C | C | F | C | C | C | G7 | C!
    HALF_BARS = [
        (0,  48, [60, 64, 67, 72, 67, 64]),  # C
        (6,  48, [60, 64, 67, 72, 67, 64]),  # C
        (12, 41, [57, 60, 65, 69, 65, 60]),  # F (under "stars are brightly")
        (18, 48, [60, 64, 67, 72, 67, 64]),  # C (under soaring C6 "shining!!")
        (24, 48, [60, 64, 67, 72, 67, 64]),  # C
        (30, 48, [60, 64, 67, 72, 67, 64]),  # C
        (36, 43, [59, 62, 65, 67, 65, 62]),  # G7 ("Savior's")
        (42, 48, [60, 64, 67, 72, 67, 64]),  # C ("birth!" -> wraps cleanly to Bar 1!)
    ]
    for e0, bm, arp in HALF_BARS:
        tb = e0 * eig_s
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.8 * SR)], tb, gain=0.40, pan=-0.16)
        add_wrap(buf, cathedral_voice(bm + 12, dur=1.8), tb, gain=0.16, pan=-0.12)
        for j, am in enumerate(arp):
            ta = (e0 + j) * eig_s
            ma = pitch_shift(mar4, am - 60)
            add_wrap(buf, ma[:int(0.55 * SR)], ta, gain=0.15, pan=-0.35 + 0.14 * j)

    # Grand Midnight Christmas Cathedral reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(43, 0.28), (89, 0.21), (151, 0.15), (233, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 190) * decay
    mix = buf + wet * 0.54

    mix = np.tanh(mix * 1.16) / np.tanh(1.16)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
