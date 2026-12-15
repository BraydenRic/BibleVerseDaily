"""Audio synthesizer for clock/ ("wait for midnight" — Swiss Skeleton Watch + Westminster Midnight Chime!).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba:
- Crisp accelerating horological escapement tick-chimes + climbing hourly Westminster bells (1:00..11:00)
- Tense heart-stopping final ticks into 12:00:00 MIDNIGHT
- Iconic 4-note Westminster Quarters melody (E5-C5-D5-G4 -> G4-D5-E5-C5) + DEEP RESONANT MIDNIGHT BELL TOLL!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

HOUR_NOTES = [64, 66, 67, 69, 71, 72, 74, 76, 78, 79, 81, 83]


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


def escapement_tick(dur=0.032, hi=True):
    """Crisp luxury Swiss mechanical watch escapement tick/tock!"""
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = np.exp(-t / 0.0045)
    f0 = 4200.0 if hi else 3450.0
    y = 0.70 * np.sin(2 * np.pi * f0 * t) + 0.30 * np.sin(2 * np.pi * (f0 * 1.6) * t)
    return (y * env).astype(np.float32)


def cathedral_bell(freq, dur=2.6):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / (0.36 * dur))
    y = (0.72 * np.sin(2 * np.pi * freq * t)
         + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.28)
         + 0.08 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.14))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hours = d["hours"]
    hour_hit_t = d["hour_hit_t"]
    t_mid = float(d["t_mid"])
    fps = int(d["fps"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)
    tk_hi = escapement_tick(hi=True)
    tk_lo = escapement_tick(hi=False)

    # 1. Crisp Swiss watch escapement ticks synchronized to actual hand speed (speeds up -> slows dramatically into 12:00!)
    # Fire a tick every 0.125 hour (= 7.5 min) so ticks whip fast in middle & slow suspensefully into Midnight!
    last_step = -1
    for f in range(len(hours)):
        t = f / fps
        if t >= t_mid - 0.05:
            break
        st = int(hours[f] * 8.0)
        if st > last_step:
            last_step = st
            add_wrap(buf, tk_hi if (st % 2 == 0) else tk_lo, t, gain=0.14, pan=0.12 if (st % 2 == 0) else -0.12)

    # 2. Ascending hourly chimes (1:00 -> 11:00)
    for k in range(11):
        t = float(hour_hit_t[k])
        m = HOUR_NOTES[k]
        pan = float(0.65 * np.sin((k + 1) * np.pi / 6.0))
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g, t, gain=0.28 + 0.015 * k, pan=pan)
        add_wrap(buf, pitch_shift(mar4, (m - 12) - 60), t, gain=0.22, pan=-pan * 0.4)
        if k % 3 == 0:
            add_wrap(buf, pitch_shift(mar2, 48 - 36), t, gain=0.24, pan=0.0)

    # 3. 12:00:00 MIDNIGHT GRAND ALIGNMENT (t = 9.00 s): Westminster Crystal Chime + Deep Royal Toll!
    # Iconic Westminster motif in C Major: E5 - D5 - C5 - G4 -> majestic C-Major-9th Midnight Toll!
    west = [(0.00, 76), (0.34, 74), (0.68, 72), (1.02, 67)]
    for dt_w, wm in west:
        tw = t_mid + dt_w
        add_wrap(buf, pitch_shift(glock5, wm - 72), tw, gain=0.38, pan=-0.25 + 0.5 * dt_w)
        add_wrap(buf, cathedral_bell(440 * 2 ** ((wm - 69) / 12), 2.2), tw, gain=0.26, pan=0.0)
        add_wrap(buf, pitch_shift(mar4, (wm - 12) - 60), tw, gain=0.20, pan=0.0)

    # Deep majestic Big Ben / Cathedral C2 + G2 + C3 + E4 + G4 + B4 + D5 + G5 Midnight Chord on 12:00!
    for j, cm in enumerate([48, 55, 60, 64, 67, 71, 74, 79, 84]):
        tj = t_mid + j * 0.020
        add_wrap(buf, cathedral_bell(440 * 2 ** ((cm - 69) / 12), 2.7), tj, gain=0.20 if cm >= 60 else 0.28, pan=-0.5 + 1.0 * (j / 8.0))
    for bm, pb in [(36, -0.18), (43, +0.18)]:
        add_wrap(buf, pitch_shift(mar2, bm - 36), t_mid, gain=0.45, pan=pb)
        # Second deep resonant bell toll at t_mid + 1.40 s!
        add_wrap(buf, pitch_shift(mar2, bm - 36), t_mid + 1.40, gain=0.34, pan=-pb)
        add_wrap(buf, cathedral_bell(440 * 2 ** ((bm - 69) / 12), 2.0), t_mid + 1.40, gain=0.24, pan=0.0)

    rev = np.zeros_like(buf)
    for d_ms, g_r in [(37, 0.24), (67, 0.18), (109, 0.13), (157, 0.09)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.15)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.82 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
