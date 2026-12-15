"""Audio synthesizer for newton/ ("what if Newton's cradle escalated?").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba tactile crystal clack-chimes escalating musically:
- 1-ball -> crisp single crystalline D-major ping
- 2-ball -> lush 2-note fifth/third harmony dyad
- 3-ball -> radiant 3-note soaring triad
- Symmetric clash -> blazing twin stereo stereo impact -> ALL-7 D-Major-9th wave bloom!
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


def crystal_clack(dur=0.055):
    """Crisp tactile quartz-on-quartz micro-clack transient layered with the chime."""
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = np.exp(-t / 0.008)
    y = 0.65 * np.sin(2 * np.pi * 2950 * t) + 0.35 * np.sin(2 * np.pi * 4620 * t)
    return (y * env).astype(np.float32)


def warm_bell(freq, dur=1.8):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (0.34 * dur))
    y = (0.76 * np.sin(2 * np.pi * freq * t)
         + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.20)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.10))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    hit_mode = d["hit_mode"]
    hit_side = d["hit_side"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)
    clack = crystal_clack()

    CHORDS = {
        1: [[74], [78], [81], [74]],
        2: [[69, 74], [73, 78], [74, 81], [76, 83]],
        3: [[66, 71, 74], [69, 74, 78], [71, 76, 81], [74, 78, 83]],
        4: [[62, 69, 74, 78], [64, 71, 76, 81], [66, 73, 78, 83]],
    }
    mode_cnt = {1: 0, 2: 0, 3: 0, 4: 0}

    for t, m_id, side in zip(hit_t, hit_mode, hit_side):
        t = float(t)
        m_id = int(m_id)
        side = int(side)
        pan = 0.42 * side
        add_wrap(buf, clack, t, gain=0.14 if m_id < 4 else 0.20, pan=pan)

        if m_id <= 4:
            idx = mode_cnt[m_id] % len(CHORDS[m_id])
            mode_cnt[m_id] += 1
            notes = CHORDS[m_id][idx]
            for j, mn in enumerate(notes):
                g = pitch_shift(glock5 if mn < 80 else glock6, mn - (72 if mn < 80 else 84))
                p_j = pan + (j - 0.5 * (len(notes) - 1)) * 0.22
                add_wrap(buf, g, t + j * 0.012, gain=0.26, pan=float(np.clip(p_j, -0.75, 0.75)))
                add_wrap(buf, pitch_shift(mar4, (mn - 12) - 60), t + j * 0.012, gain=0.20, pan=-pan * 0.4)
            if m_id >= 3:
                bm = 38 if (idx % 2 == 0) else 45
                add_wrap(buf, pitch_shift(mar2, bm - 36), t, gain=0.28 + 0.08 * (m_id - 3), pan=0.0)
        else:
            # GRAND CLIMAX (m_id == 5, t = 8.70 s): Radiant 7-crystal D-Major-9th shockwave & wave arpeggio!
            climax = [50, 57, 62, 66, 69, 73, 74, 78, 81, 86, 90]
            for j, cm in enumerate(climax):
                tj = t + j * 0.025
                pj = -0.65 + 1.30 * (j / (len(climax) - 1))
                g = pitch_shift(glock5 if cm < 80 else glock6, cm - (72 if cm < 80 else 84))
                add_wrap(buf, g, tj, gain=0.26, pan=pj)
                add_wrap(buf, warm_bell(440 * 2 ** ((cm - 69) / 12), 2.2), tj, gain=0.20, pan=pj * 0.5)
            for bm, pb in [(38, -0.18), (45, +0.18)]:
                add_wrap(buf, pitch_shift(mar2, bm - 36), t, gain=0.44, pan=pb)
            # Gentle shimmering wave chimes swaying left <-> right during 9.20..10.90 s!
            for k, wm in enumerate([81, 78, 74, 78, 81, 86, 81, 78]):
                tk = t + 0.55 + k * 0.22
                g = pitch_shift(glock5 if wm < 80 else glock6, wm - (72 if wm < 80 else 84))
                add_wrap(buf, g, tk, gain=0.16, pan=0.55 * np.sin(k * 1.1))

    rev = np.zeros_like(buf)
    for d_ms, g_r in [(31, 0.22), (59, 0.16), (97, 0.11)]:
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
