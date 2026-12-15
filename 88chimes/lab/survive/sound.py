"""Audio synthesizer for survive/ ("100 balls enter. only 1 survives") using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Each elimination plays a sparkling descending crystal plink as the crowd thins (100 -> 50 -> 10),
shifting into suspenseful heartbeat chimes during the final-5 showdown, then erupting in a
glorious major-9th survivor victory fanfare when only 1 orb remains!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Vivid A-major pentatonic scale
SCALE = [57, 59, 61, 64, 66, 69, 71, 73, 76, 78, 81, 83, 85, 88, 90]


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


def add_stereo(buf, sig, t, gain=1.0, pan=0.0):
    i0 = int(round(t * SR))
    if i0 < 0 or i0 >= len(buf):
        return
    n = min(len(sig), len(buf) - i0)
    if n <= 0:
        return
    gl = gain * np.cos((pan + 1.0) * np.pi / 4.0)
    gr = gain * np.sin((pan + 1.0) * np.pi / 4.0)
    buf[i0:i0 + n, 0] += sig[:n] * gl
    buf[i0:i0 + n, 1] += sig[:n] * gr


def drop_bell(freq, dur=0.45):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    # Subtle downward pitch sparkle as orb falls out of the ring!
    f_inst = freq * (1.0 - 0.08 * np.minimum(1.0, t / 0.18))
    ph = 2.0 * np.pi * np.cumsum(f_inst) / SR
    env = (1.0 - np.exp(-t / 0.002)) * np.exp(-t / (0.28 * dur))
    y = 0.72 * np.sin(ph) + 0.25 * np.sin(2.0 * ph) * np.exp(-t / 0.12)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    fps = int(d["fps"])
    dur = len(d["pos"]) / fps
    elims = d["elims"]  # (t, ball_id, hx, hz, alive_after)

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    buf = np.zeros((int(round((dur + 0.15) * SR)), 2), np.float32)

    last_t = -1.0
    for idx_e, row in enumerate(elims):
        ht, bid, hx, hz, al = float(row[0]), int(row[1]), float(row[2]), float(row[3]), int(row[4])
        pan = float(np.clip(hx * 0.75, -0.75, 0.75))
        prog = 1.0 - al / 100.0

        if al == 1:
            # LONE SURVIVOR! Triumphant A-maj9 chime fanfare + warm sub-bloom!
            chord = [57, 61, 64, 68, 69, 73, 76, 80, 81, 85]
            for j, m in enumerate(chord):
                f = 440.0 * 2 ** ((m - 69) / 12.0)
                add_stereo(buf, pitch_shift(glock, m - 72), ht + j * 0.024, gain=0.46, pan=(j - 4.5) * 0.18)
                add_stereo(buf, drop_bell(f, 1.35), ht + j * 0.024, gain=0.22, pan=-(j - 4.5) * 0.15)
            tb = np.arange(int(0.75 * SR), dtype=np.float32) / SR
            boom = np.sin(2 * np.pi * (110.0 * np.exp(-tb * 2.2) + 55.0) * tb) * np.exp(-tb / 0.20)
            add_stereo(buf, boom.astype(np.float32), ht, gain=0.55, pan=0.0)
            continue

        # Final 5 eliminations get dramatic resonant marimba + bright glockenspiel accents!
        if al <= 5:
            m = SCALE[min(len(SCALE) - 1, 9 + (5 - al))]
            f = 440.0 * 2 ** ((m - 69) / 12.0)
            add_stereo(buf, pitch_shift(mar, (m - 12) - 60), ht, gain=0.36, pan=pan)
            add_stereo(buf, pitch_shift(glock, m - 72), ht, gain=0.38, pan=pan)
            add_stereo(buf, drop_bell(f, 0.65), ht, gain=0.22, pan=pan)
            last_t = ht
            continue

        if ht - last_t < 0.025:
            m = SCALE[idx_e % len(SCALE)]
            f = 440.0 * 2 ** ((m - 69) / 12.0)
            add_stereo(buf, drop_bell(f, 0.20), ht, gain=0.06, pan=pan)
            continue
        last_t = ht

        step = int(prog * (len(SCALE) - 5)) + (idx_e % 5)
        m = SCALE[min(len(SCALE) - 1, step)]
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, pitch_shift(glock, m - 72), ht, gain=0.22, pan=pan)
        add_stereo(buf, drop_bell(f, 0.32), ht, gain=0.14, pan=pan)

    # Shimmer re-bloom during return
    t_ret = float(d["ret_start"]) / fps
    for j, m in enumerate([69, 73, 76, 81, 85]):
        add_stereo(buf, pitch_shift(glock, m - 72), t_ret + 0.35 + j * 0.14, gain=0.14, pan=-0.35 + j * 0.18)

    buf = buf[:int(round(dur * SR))]
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(29, 0.16), (49, 0.12), (73, 0.09), (109, 0.06)]:
        sh = int(d_ms * SR / 1000)
        rev[sh:, 0] += buf[:-sh, 1] * g_r
        rev[sh:, 1] += buf[:-sh, 0] * g_r
    buf += rev

    buf = np.tanh(buf * 1.12)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.80 / pk
    fade = int(0.03 * SR)
    buf[:fade] *= np.linspace(0, 1, fade)[:, None]
    buf[-fade:] *= np.linspace(1, 0, fade)[:, None]
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
