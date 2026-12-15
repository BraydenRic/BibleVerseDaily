"""Audio synthesizer for greensleeves/ — Greensleeves / What Child Is This (1580, public domain).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + enchanting Renaissance Celtic lute-harp 6/8 accompaniment!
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


def celtic_harp(midi, dur=1.6):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.008)) * np.exp(-t / (0.42 * dur))
    y = 0.72 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.50) + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.22)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    eig_s = float(d["eig_s"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Haunting Renaissance Melody (crystal glockenspiel + warm Celtic harp pluck!)
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        pan = float(np.clip((m - 71) / 8.0, -0.48, 0.48))
        # Shift up an octave on sparkling glockenspiel while keeping singing harp right at original pitch!
        g = pitch_shift(glock5, (m + 12) - 72 if m < 69 else m - 72)
        add_wrap(buf, g[:int(1.4 * SR)], t, gain=0.38, pan=pan)
        add_wrap(buf, celtic_harp(m, dur=1.6), t, gain=0.28, pan=pan * 0.6)

    # 2. Classic 6/8 Passamezzo Antico / Greensleeves Rolling Harp Bass (8 bars starting at eig 1: 1, 7, 13, 19, 25, 31, 37, 43!)
    BARS = [
        (1,  45, [57, 60, 64, 60, 57]),  # Bar 1: Am
        (7,  43, [55, 59, 62, 59, 55]),  # Bar 2: G
        (13, 45, [57, 60, 64, 60, 57]),  # Bar 3: Am
        (19, 40, [52, 56, 59, 56, 52]),  # Bar 4: E major
        (25, 45, [57, 60, 64, 60, 57]),  # Bar 5: Am
        (31, 43, [55, 59, 62, 59, 55]),  # Bar 6: G
        (37, 41, [53, 57, 60, 56, 52]),  # Bar 7: F -> E7 cadence!
        (43, 45, [57, 60, 64, 60, 57]),  # Bar 8: Am home!
    ]
    for e0, bm, arp in BARS:
        tb = (e0 * eig_s) % dur
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.6 * SR)], tb, gain=0.38, pan=-0.18)
        for j, am in enumerate(arp):
            ta = ((e0 + j) * eig_s) % dur
            mc = pitch_shift(mar4, am - 60)
            add_wrap(buf, mc[:int(0.55 * SR)], ta, gain=0.14, pan=-0.30 + 0.15 * j)

    # Enchanted castle stone-hall harp reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(39, 0.27), (81, 0.20), (139, 0.14), (217, 0.09)]:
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
