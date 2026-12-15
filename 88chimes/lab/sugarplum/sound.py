"""Audio synthesizer for sugarplum/ (Tchaikovsky's Dance of the Sugar Plum Fairy, 1892).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel (celesta sparkle!) + warm pizzicato Marimba bass + delicate
octave crystal chime shimmer on Pass 2 + seamless circular winter-hall reverb!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

BASS_CHORDS = {
    0:  [59, 64, 67],
    4:  [59, 64],
    8:  [54, 59, 63],
    10: [55, 59, 64],
    12: [59, 67],
    16: [64, 67],
    20: [60, 64],
    24: [55, 59, 64],
    26: [57, 60, 64],
    28: [54, 59, 63],
    30: [51, 54],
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


def celesta_bell(freq, dur=1.45):
    """Pure, crystalline celesta tine warmth blended under real VSCO2 glockenspiel."""
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (0.30 * dur))
    y = (0.76 * np.sin(2 * np.pi * freq * t)
         + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.16)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.08))
    return (y * env).astype(np.float32)


def pizz_pluck(freq, dur=0.65):
    """Warm wooden string-pizzicato bloom to support Tchaikovsky's iconic bass pulse."""
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / 0.14)
    y = (0.70 * np.sin(2 * np.pi * freq * t)
         + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.07)
         + 0.08 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.035))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]
    hit_idx = d["hit_idx"]
    hit_vel = d["hit_vel"]
    hit_pass = d["hit_pass"]
    chime_xy = d["chime_xy"]
    bass_t = d["bass_t"]
    bass_midi = d["bass_midi"]
    bass_idx = d["bass_idx"]
    bass_pass = d["bass_pass"]
    bass_xy = d["bass_xy"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Iconic staccato celesta melody!
    for t, m, idx, vel, ps in zip(hit_t, hit_midi, hit_idx, hit_vel, hit_pass):
        f = 440.0 * 2 ** ((int(m) - 69) / 12.0)
        pan = float(np.clip(chime_xy[int(idx), 0] / 2.2, -0.68, 0.68))

        # Short crisp staccato trim on glockenspiel so rapid 16ths sparkle without muddying
        g_sig = pitch_shift(glock5, int(m) - 72)
        fade_len = min(len(g_sig), int(0.85 * SR))
        g_sig = g_sig[:fade_len] * np.exp(-np.arange(fade_len, dtype=np.float32) / (0.34 * SR))

        add_wrap(buf, g_sig, float(t), gain=0.44 * float(vel), pan=pan)
        add_wrap(buf, celesta_bell(f, 0.95), float(t), gain=0.30 * float(vel), pan=pan * 0.55)

        # Pass 2: magical upper-octave winter frost-bell halo!
        if int(ps) == 1:
            hi_sig = pitch_shift(glock6, (int(m) + 12) - 84)
            hl = min(len(hi_sig), int(0.65 * SR))
            hi_sig = hi_sig[:hl] * np.exp(-np.arange(hl, dtype=np.float32) / (0.25 * SR))
            add_wrap(buf, hi_sig, float(t) + 0.004, gain=0.20 * float(vel), pan=-pan * 0.5)

    # 2. Authentic pizzicato string-marimba bass + delicate Pass 2 inner chords!
    for k, (bt, bm, bidx, bps) in enumerate(zip(bass_t, bass_midi, bass_idx, bass_pass)):
        bf = 440.0 * 2 ** ((int(bm) - 69) / 12.0)
        bpan = float(np.clip(bass_xy[int(bidx), 0] / 1.4, -0.35, 0.35))
        g_bass = 0.28 if int(bps) == 0 else 0.36
        add_wrap(buf, pitch_shift(mar2, int(bm) - 36), float(bt), gain=g_bass, pan=bpan)
        add_wrap(buf, pizz_pluck(bf, 0.65), float(bt), gain=g_bass * 0.85, pan=0.0)

        step_in_pass = int(round((float(bt) % 6.4) / 0.200))
        if int(bps) == 1 and step_in_pass in BASS_CHORDS:
            for ci, cm in enumerate(BASS_CHORDS[step_in_pass]):
                cf = 440.0 * 2 ** ((cm - 69) / 12.0)
                add_wrap(buf, pitch_shift(mar4, cm - 60), float(bt) + ci * 0.014, gain=0.11, pan=-0.28 + ci * 0.26)
                add_wrap(buf, celesta_bell(cf, 0.80), float(bt) + ci * 0.014, gain=0.06, pan=0.22 - ci * 0.20)

    # Seamless circular winter-ballroom shimmer reverb
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(31, 0.20), (53, 0.15), (83, 0.11), (121, 0.07)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.06)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.82 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
