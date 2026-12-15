"""Audio synthesizer for snowglobe/ — We Wish You a Merry Christmas (16th-century PD).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + warm holiday celesta chords (G -> C -> A7 -> D -> B7 -> Em -> C -> D7 -> G)!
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


def bell_body(midi, dur=1.4):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.012)) * np.exp(-t / (0.38 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.30)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    beat_s = float(d["beat_s"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Joyous crystal glockenspiel melody + warm festive celesta body!
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        pan = float(np.clip((m - 79) / 10.0, -0.52, 0.52))
        is_end = (k == len(hit_t) - 1)
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        L = min(len(g), int((1.9 if is_end else 0.85) * SR))
        add_wrap(buf, g[:L], t, gain=0.44 if is_end else 0.38, pan=pan)
        add_wrap(buf, bell_body(m, dur=1.8 if is_end else 0.95), t, gain=0.22, pan=pan * 0.7)

    # 2. Classic 3/4 Christmas Waltz Harmony (G -> C -> A7 -> D -> B7 -> Em -> C -> D7 -> G!)
    CHORDS = [
        (1.0,  43, [55, 59, 62]),   # Bar 1: G major ("wish you a Merry")
        (4.0,  48, [55, 60, 64]),   # Bar 2: C major ("Christmas")
        (7.0,  45, [57, 61, 64]),   # Bar 3: A7 ("wish you a Merry")
        (10.0, 50, [54, 57, 62]),   # Bar 4: D major ("Christmas")
        (13.0, 47, [54, 59, 63]),   # Bar 5: B7 ("wish you a Merry")
        (16.0, 40, [55, 59, 64]),   # Bar 6: Em ("Christmas")
        (19.0, 48, [55, 60, 64]),   # Bar 7a: C ("Happy")
        (20.0, 45, [57, 60, 64]),   # Bar 7b: Am7
        (21.0, 50, [54, 57, 62]),   # Bar 7c: D7 ("New")
        (22.0, 43, [55, 59, 62, 67, 74]),  # Bar 8: Joyous G major finale ("Year!!")
    ]
    for bt, bm, chs in CHORDS:
        tb = bt * beat_s
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.2 * SR)], tb, gain=0.40, pan=-0.12)
        for j, cm in enumerate(chs):
            mc = pitch_shift(mar4, cm - 60)
            add_wrap(buf, mc[:int(0.95 * SR)], tb + j * 0.015, gain=0.20, pan=(j - 1.5) * 0.16)
        # Gentle waltz beat-2 & beat-3 accompaniment chime on full 3-beat bars
        if bt in (1.0, 4.0, 7.0, 10.0, 13.0, 16.0):
            for w_off in (1.0, 2.0):
                tw = (bt + w_off) * beat_s
                for j, cm in enumerate(chs[:3]):
                    mc = pitch_shift(mar4, cm - 60)
                    add_wrap(buf, mc[:int(0.42 * SR)], tw, gain=0.12, pan=(j - 1) * 0.15)

    # Sparkling snowglobe shimmer on "Year!!" finale (t = 11.0s)
    for j, m in enumerate([79, 83, 86, 91]):
        gs = pitch_shift(glock6, m - 84)
        add_wrap(buf, gs[:int(1.4 * SR)], 11.0 + j * 0.035, gain=0.22, pan=(j - 1.5) * 0.26)

    # Cozy winter cathedral shimmer (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(31, 0.24), (59, 0.17), (103, 0.12), (167, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 140) * decay
    mix = buf + wet * 0.44

    mix = np.tanh(mix * 1.25) / np.tanh(1.25)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
