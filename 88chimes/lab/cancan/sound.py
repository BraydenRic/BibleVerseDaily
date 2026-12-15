"""Audio synthesizer for cancan/ — Offenbach's Infernal Galop / Can-Can (1858, public domain).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + festive Parisian opera-house oom-pah accompaniment!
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
    eig_s = float(d["eig_s"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]
    hit_p2 = d["hit_p2"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Joyous sparkling Can-Can melody (Pass 1 solo crystal -> Pass 2 soaring festive octave!)
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        p2 = int(hit_p2[k])
        pan = float(np.clip((m - 78) / 8.0, -0.55, 0.55))
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.85 * SR)], t, gain=0.44 if p2 else 0.38, pan=pan)
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(0.42 * SR)], t, gain=0.28, pan=pan * 0.6)
        if p2 == 1:
            g2 = pitch_shift(glock6, (m + 12) - 84 if m <= 81 else m - 84)
            add_wrap(buf, g2[:int(0.65 * SR)], t + 0.005, gain=0.22, pan=-pan * 0.65)

    # 2. Classic Parisian Can-Can 2/4 Oom-Pah Accompaniment (16 bars = 2 identical 8-bar harmonic cycles!)
    # Bars 1..8: C | G7 | C | C | G7 | G7 | C | G7 -> C!
    BAR_HARM = [
        (48, [60, 64, 67]),  # Bar 1: C
        (43, [59, 62, 65]),  # Bar 2: G7
        (48, [60, 64, 67]),  # Bar 3: C
        (48, [60, 64, 67]),  # Bar 4: C
        (43, [59, 62, 65]),  # Bar 5: G7
        (43, [59, 62, 65]),  # Bar 6: G7
        (48, [60, 64, 67]),  # Bar 7: C
        (43, [59, 62, 65]),  # Bar 8: G7 -> resolves cleanly into Bar 1 C!
    ]
    for bar in range(16):
        p2 = (bar >= 8)
        bm, ch = BAR_HARM[bar % 8]
        e0 = bar * 4
        # Oom (beats 0, 2) + crisp Pah off-beat chord (beats 1, 3)!
        for sub, b_off in [(0, 0), (2, 7 if bm == 48 else -5)]:
            tb = (e0 + sub) * eig_s
            mb = pitch_shift(mar2, (bm + (0 if sub == 0 else (-5 if bm == 48 else 5))) - 36)
            add_wrap(buf, mb[:int(0.55 * SR)], tb, gain=0.44 if p2 else 0.34, pan=-0.14)
        for sub in (1, 3):
            tc = (e0 + sub) * eig_s
            for j, cm in enumerate(ch):
                mc = pitch_shift(mar4, cm - 60)
                add_wrap(buf, mc[:int(0.30 * SR)], tc, gain=0.18 if p2 else 0.13, pan=-0.24 + 0.24 * j)

    # Bright Parisian Grand Opera acoustics (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(31, 0.24), (63, 0.17), (109, 0.12), (173, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 145) * decay
    mix = buf + wet * 0.44

    mix = np.tanh(mix * 1.20) / np.tanh(1.20)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
