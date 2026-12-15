"""Audio synthesizer for swan/ — Tchaikovsky's Swan Lake Theme (1877, public domain).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + singing moonlit oboe-crystal resonance:
- Authentic B-minor Tchaikovsky triplet-harp arpeggios (Bm -> G -> Em7 -> Bm -> C#dim -> F#7 -> Bm)
- Pass 1 (bars 1–4): Haunting solo crystal glockenspiel + singing oboe-warmth overtone
- Pass 2 (bars 5–8): Soaring octave harmony + lush orchestral marimba bass pulse!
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


def swan_voice(midi, dur=1.6):
    """Lyrical oboe-crystal singing harmonic warmth (rich 1st + 2nd + 3rd harmonic!)."""
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.022)) * np.exp(-t / (0.46 * dur))
    vib = 1.0 + 0.0022 * np.sin(2 * np.pi * 5.2 * t)
    ph = 2 * np.pi * freq * np.cumsum(vib) / SR
    y = 0.64 * np.sin(ph) + 0.26 * np.sin(2 * ph) * np.exp(-t / 0.65) + 0.10 * np.sin(3 * ph) * np.exp(-t / 0.35)
    return (y * env).astype(np.float32)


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

    # 1. Iconic B-minor Swan Lake Melody!
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        p2 = int(hit_p2[k])
        pan = float(np.clip((m - 74) / 10.0, -0.45, 0.45))
        is_long = (k in (0, 5, 7, 9, 15, 18, 23, 25, 27, 33))

        g = pitch_shift(glock5, m - 72)
        L = min(len(g), int((1.8 if is_long else 0.9) * SR))
        add_wrap(buf, g[:L], t, gain=0.40 if p2 else 0.34, pan=pan)
        add_wrap(buf, swan_voice(m, dur=1.8 if is_long else 0.95), t, gain=0.28 if p2 else 0.22, pan=pan * 0.6)

        # Pass 2 soaring angelic octave shimmer on right golden wing!
        if p2 == 1:
            g_hi = pitch_shift(glock6, (m + 12) - 84)
            L2 = min(len(g_hi), int((1.5 if is_long else 0.75) * SR))
            add_wrap(buf, g_hi[:L2], t + 0.008, gain=0.22 if is_long else 0.16, pan=-pan * 0.65)

    # 2. Iconic Tchaikovsky Rippling Harp Arpeggio Accompaniment (8 bars, 16 eighth-note waves!)
    # Harmony per half-bar (4 eighths each):
    # Bar 1: Bm | Bm   Bar 2: Bm | G    Bar 3: Em | G    Bar 4: Bm | F#7
    # Bar 5: Bm | Bm   Bar 6: Bm | G    Bar 7: Em | G    Bar 8: Bm | F#7
    HALF_BARS = [
        (0,  47, [59, 62, 66, 62]),  # Bm
        (4,  47, [59, 62, 66, 62]),  # Bm
        (8,  47, [59, 62, 66, 62]),  # Bm
        (12, 43, [55, 59, 62, 59]),  # G
        (16, 40, [52, 55, 59, 55]),  # Em
        (20, 43, [55, 59, 62, 59]),  # G
        (24, 47, [59, 62, 66, 62]),  # Bm
        (28, 42, [54, 58, 61, 64]),  # F#7 turnaround!
        # Pass 2 (fuller majestic sweep!)
        (32, 47, [59, 62, 66, 71]),  # Bm
        (36, 47, [59, 62, 66, 71]),  # Bm
        (40, 47, [59, 62, 66, 71]),  # Bm
        (44, 43, [55, 59, 62, 67]),  # G
        (48, 40, [52, 55, 59, 64]),  # Em
        (52, 43, [55, 59, 62, 67]),  # G
        (56, 47, [59, 62, 66, 71]),  # Bm home!
        (60, 42, [54, 58, 61, 66]),  # F#7 cadence smoothly back to Bar 1!
    ]
    for e0, bm, arp in HALF_BARS:
        p2 = (e0 >= 32)
        tb = e0 * eig_s
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.4 * SR)], tb, gain=0.42 if p2 else 0.30, pan=-0.18)
        add_wrap(buf, swan_voice(bm + 12, dur=1.2), tb, gain=0.14 if p2 else 0.09, pan=-0.15)
        for j, am in enumerate(arp):
            ta = (e0 + j) * eig_s
            ma = pitch_shift(mar4, am - 60)
            add_wrap(buf, ma[:int(0.55 * SR)], ta, gain=0.18 if p2 else 0.13, pan=-0.32 + 0.22 * j)

    # Grand Russian ballet concert hall moonlit reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(39, 0.26), (79, 0.19), (133, 0.13), (209, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 175) * decay
    mix = buf + wet * 0.50

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
