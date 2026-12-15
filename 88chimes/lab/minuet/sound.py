"""Audio synthesizer for minuet/ — Petzold/Bach's Minuet in G Major (BWV Anh. 114, 1725 PD).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + authentic baroque counterpoint left-hand harpsichord bass line!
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


def harpsichord_pluck(midi, dur=0.9):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / (0.36 * dur))
    y = (
        0.58 * np.sin(2 * np.pi * freq * t)
        + 0.26 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.35)
        + 0.16 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.18)
    )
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

    # 1. Crisp Baroque Right-Hand Melody (crystal glockenspiel + delicate harpsichord pluck!)
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        pan = float(np.clip((m - 72) / 9.0, -0.48, 0.48))
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(1.2 * SR)], t, gain=0.40, pan=pan)
        add_wrap(buf, harpsichord_pluck(m, dur=0.95), t, gain=0.22, pan=pan * 0.7)

    # 2. Authentic Bach Left-Hand Baroque Counterpoint Bass Line (Bars 1–8, 48 eighths!)
    # Classic Anna Magdalena Notebook bass line:
    # Bar 1: G3(4), A3(2) | Bar 2: B3(6) | Bar 3: C4(6) | Bar 4: B3(6)
    # Bar 5: A3(6) | Bar 6: G3(6) | Bar 7: D3(2) B2(2) G2(2) | Bar 8: D3(2) D2(2) C3(1) B2(1) -> back to G3!
    LH_NOTES = [
        (0,  55, 1.4), (4,  57, 0.7),   # Bar 1: G3, A3
        (6,  59, 1.8), (10, 55, 0.7),   # Bar 2: B3, G3
        (12, 60, 1.8), (16, 57, 0.7),   # Bar 3: C4, A3
        (18, 59, 1.8), (22, 55, 0.7),   # Bar 4: B3, G3
        (24, 57, 1.8), (28, 54, 0.7),   # Bar 5: A3, F#3
        (30, 55, 1.8), (34, 59, 0.7),   # Bar 6: G3, B3
        (36, 50, 0.9), (38, 47, 0.9), (40, 43, 0.9),  # Bar 7: D3, B2, G2
        (42, 50, 1.2), (44, 38, 1.0), (46, 48, 0.5), (47, 47, 0.5),  # Bar 8: D3 -> D2 -> turnaround!
    ]
    for e, bm, ln in LH_NOTES:
        t = e * eig_s
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(ln * SR)], t, gain=0.38, pan=-0.22)
        mc = pitch_shift(mar4, (bm + 12) - 60)
        add_wrap(buf, mc[:int(min(0.6, ln) * SR)], t, gain=0.16, pan=-0.16)

    # Royal Versailles Palace chamber hall reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(35, 0.25), (73, 0.18), (127, 0.12), (199, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 165) * decay
    mix = buf + wet * 0.46

    mix = np.tanh(mix * 1.16) / np.tanh(1.16)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
