"""Audio synthesizer for silent/ (Silent Night, Franz Xaver Gruber 1818, Public Domain).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Pure winter Christmas lullaby magic: real CC0 VSCO2 Glockenspiel celesta + velvety warm harp
+ rolling 6/8 lullaby marimba arpeggios (C -> G7 -> C) + serene circular cathedral reverb!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

ARP_MAP = {
    "C":    (48, [55, 60, 64, 67]),   # C3 -> G3-C4-E4-G4
    "C2":   (48, [60, 64, 67, 72]),
    "G7":   (43, [55, 59, 62, 65]),   # G2 -> G3-B3-D4-F4
    "G72":  (43, [55, 59, 62, 67]),
    "Cend": (48, [55, 60, 64, 67, 72]),
}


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


def lullaby_bell(freq, dur=2.6):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.008)) * np.exp(-t / (0.38 * dur))
    y = (0.78 * np.sin(2 * np.pi * freq * t)
         + 0.16 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.30)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.14))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]
    hit_idx = d["hit_idx"]
    hit_tag = d["hit_tag"]
    lan_pos = d["lan_pos"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        li = int(hit_idx[k])
        tag = str(hit_tag[k])
        pan = float(np.clip(lan_pos[0, li, 0] / 2.0, -0.68, 0.68))

        # Crystalline tender celesta melody!
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g, t, gain=0.34, pan=pan)
        add_wrap(buf, lullaby_bell(f, 2.4), t, gain=0.32, pan=pan * 0.5)

        # Gentle 6/8 rolling lullaby accompaniment underneath!
        if tag in ARP_MAP:
            root, arp = ARP_MAP[tag]
            add_wrap(buf, pitch_shift(mar2, root - 36), t, gain=0.30, pan=-0.12)
            add_wrap(buf, lullaby_bell(440 * 2 ** ((root - 69) / 12), 2.8), t, gain=0.22, pan=0.0)
            for j, am in enumerate(arp):
                tj = t + j * 0.2667
                ap = -0.35 + 0.70 * (j / max(len(arp) - 1, 1))
                add_wrap(buf, pitch_shift(mar4, am - 60), tj, gain=0.14, pan=ap)
                add_wrap(buf, lullaby_bell(440 * 2 ** ((am - 69) / 12), 1.8), tj, gain=0.12, pan=-ap * 0.4)

    # Dreamy circular midnight-chapel snowfall reverb -> 0.0000 seam!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(41, 0.26), (73, 0.20), (113, 0.14), (167, 0.09)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.08)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.80 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
