"""Audio synthesizer for turkish/ — Mozart's Turkish March (Rondo Alla Turca, K. 331, 1783 PD).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba synced directly to all 76 Mozart notes + authentic Viennese
left-hand "oom-pah" bass chords (Am -> Em -> B7 -> Em, richer octave harmony on Pass 2!).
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
    step_s = float(d["step_s"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]
    hit_rep = d["hit_rep"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Crisp, bouncy Mozart melody on crystal glockenspiel + warm marimba body!
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        rep = int(hit_rep[k])
        pan = float(np.clip((m - 76) / 14.0, -0.55, 0.55))

        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        L = min(len(g), int(0.48 * SR))
        g = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.20 * SR))
        add_wrap(buf, g, t, gain=0.40 + 0.04 * rep, pan=pan)

        # Punchy woody marimba xylophone layer so 16th-note runs articulate with razor clarity!
        mw = pitch_shift(mar4, m - 60)
        L2 = min(len(mw), int(0.32 * SR))
        add_wrap(buf, mw[:L2], t, gain=0.22 + 0.03 * rep, pan=pan * 0.6)

        # Pass 2: add sparkling upper-third harmony on the heroic high eighth-note bars (36..58)
        if rep == 1 and (k % 38) >= 25 and m >= 78:
            g_lo = pitch_shift(glock5, (m - 3) - 72)
            add_wrap(buf, g_lo[:int(0.36 * SR)], t, gain=0.16, pan=-pan * 0.4)

    # 2. Authentic Viennese Left-Hand "Oom-Pah" Bass & Chords across both 8-bar passes!
    # Format per 64-step pass: (step, bass_midi, chord_midis)
    LH_PATTERN = [
        (4,  45, [57, 60, 64]),   # Bar 1: Am (A2 -> A3-C4-E4)
        (12, 45, [57, 60, 64]),   # Bar 2: Am
        (20, 45, [57, 60, 64]),   # Bar 3a: Am
        (24, 45, [57, 60, 64]),   # Bar 3b: Am
        (28, 45, [57, 60, 64]),   # Bar 4a: Am
        (32, 45, [57, 60, 64]),   # Bar 4b: Am
        (36, 40, [52, 55, 59]),   # Bar 5a: Em
        (40, 40, [52, 55, 59]),   # Bar 5b: Em
        (44, 40, [52, 55, 59]),   # Bar 6a: Em
        (48, 40, [52, 55, 59]),   # Bar 6b: Em
        (52, 47, [57, 59, 63]),   # Bar 7a: B7
        (56, 47, [57, 59, 63]),   # Bar 7b: B7
        (60, 40, [52, 55, 59]),   # Bar 8:  Em cadence!
    ]
    for rep in range(2):
        for st, bm, chs in LH_PATTERN:
            t_b = (rep * 64 + st) * step_s
            t_c = (rep * 64 + st + 2) * step_s
            mb = pitch_shift(mar2, bm - 36)
            add_wrap(buf, mb[:int(0.55 * SR)], t_b, gain=0.38 + 0.05 * rep, pan=-0.18)
            for j, cm in enumerate(chs):
                mc = pitch_shift(mar4, cm - 60)
                add_wrap(buf, mc[:int(0.32 * SR)], t_c, gain=0.14 + 0.02 * rep, pan=0.12 + (j - 1) * 0.12)

    # Crisp Viennese recital-hall shimmer (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(27, 0.22), (53, 0.15), (93, 0.10), (149, 0.06)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 120) * decay
    mix = buf + wet * 0.36

    mix = np.tanh(mix * 1.30) / np.tanh(1.30)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
