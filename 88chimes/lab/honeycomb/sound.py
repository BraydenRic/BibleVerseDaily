"""Audio synthesizer for honeycomb/ ("1 crystal -> 169 honeycomb").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba synced directly to all 8 concentric crystal honeycomb rings:
- Each ring ignition (1 -> 7 -> 19 -> 37 -> 61 -> 91 -> 127 -> 169) launches a swirling hexagonal
  glockenspiel arpeggio rising in harmonic density & pitch (E-Major / Lydian honey scale!)
- Blazing 169-cell E-Major-9th golden cathedral resonance at T_COMPLETE!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Warm golden E-Major / Lydian harmonic scale
SCALE = [64, 66, 68, 70, 71, 73, 75, 76, 78, 80, 82, 83, 85, 87, 88, 92]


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


def honey_pad(midi, dur=2.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.03)) * np.exp(-t / (0.42 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.35)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_comp = float(d["t_complete"])
    t_fade0 = float(d["t_fade0"])
    ring_t0 = d["ring_t0"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Ring 0 warm opening golden strike at t = 0.05s
    add_wrap(buf, pitch_shift(mar2, 4)[:int(1.6 * SR)], 0.05, gain=0.36, pan=0.0)
    add_wrap(buf, pitch_shift(glock5, 4)[:int(1.2 * SR)], 0.05, gain=0.34, pan=0.0)

    # Rings 1..7: escalating swirling hexagonal crystal chimes (6, 8, 10, 12, 14, 16, 18 chimes per ring!)
    for rn in range(1, 8):
        t0 = float(ring_t0[rn])
        n_hits = 4 + 2 * rn
        sweep = 0.72 if rn < 7 else 0.95
        # Deep marimba anchor on each ring expansion
        mb = pitch_shift(mar4, SCALE[rn] - 12 - 60)
        add_wrap(buf, mb[:int(0.65 * SR)], t0, gain=0.28, pan=0.0)
        for k in range(n_hits):
            th = t0 + sweep * (k / n_hits)
            sc_i = min(len(SCALE) - 1, rn + (k % 5))
            m = SCALE[sc_i]
            pan = float(0.68 * np.sin(2.0 * np.pi * k / n_hits))
            g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
            L = min(len(g), int(0.42 * SR))
            g = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.18 * SR))
            add_wrap(buf, g, th, gain=0.26 - 0.012 * rn, pan=pan)

    # T_COMPLETE: 169 / 169 PURE HONEYCOMB!! Radiant E-Major-9th golden cathedral chord!
    add_wrap(buf, pitch_shift(mar2, 4)[:int(2.0 * SR)], t_comp, gain=0.58, pan=0.0)
    for j, m in enumerate([64, 68, 71, 75, 78, 80, 83, 88, 92]):
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g[:int(1.8 * SR)], t_comp + j * 0.022, gain=0.28, pan=(j - 4.0) * 0.18)
    for m_p, amp in [(52, 0.15), (64, 0.12), (68, 0.10), (71, 0.09), (78, 0.07)]:
        add_wrap(buf, honey_pad(m_p, dur=2.2), t_comp, gain=amp, pan=0.0)

    # Reverse fold shimmer (Ring 7 -> Ring 1 smoothly descending back to 1 center gold crystal)
    for k, m in enumerate([88, 83, 80, 76, 73, 71, 68, 64]):
        tf = t_fade0 + k * 0.15
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g[:int(0.55 * SR)], tf, gain=0.22, pan=(3.5 - k) * 0.16)

    # Warm crystalline hall reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(31, 0.24), (59, 0.17), (103, 0.12), (167, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 140) * decay
    mix = buf + wet * 0.46

    mix = np.tanh(mix * 1.40) / np.tanh(1.40)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
