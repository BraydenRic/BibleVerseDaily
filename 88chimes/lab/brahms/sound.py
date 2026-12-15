"""Audio synthesizer for brahms/ — Brahms' Lullaby (Wiegenlied, Op. 49 No. 4, 1868 PD).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + ultra-soothing midnight music-box celesta lullaby:
- Authentic 3/4 Brahms syncopated rocking bass-chord cradle (C -> C -> F -> C -> G7 -> G7 -> G7 -> C!)
- Silky music-box crystal glockenspiel melody + velvety warm lullaby overtone!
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


def lullaby_tone(midi, dur=1.8):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.020)) * np.exp(-t / (0.45 * dur))
    y = 0.80 * np.sin(2 * np.pi * freq * t) + 0.16 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.5)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    eig_s = float(d["eig_s"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Iconic Brahms' Lullaby Music-Box Melody!
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        pan = float(np.clip((m - 79) / 8.0, -0.45, 0.45))
        is_down = (k in (2, 5, 8, 11, 15, 19, 26))
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        L = min(len(g), int((1.8 if is_down else 1.0) * SR))
        add_wrap(buf, g[:L], t, gain=0.42 if is_down else 0.34, pan=pan)
        add_wrap(buf, lullaby_tone(m, dur=1.8 if is_down else 1.0), t, gain=0.26 if is_down else 0.20, pan=pan * 0.65)

    # 2. Classic Brahms Rocking 3/4 Cradle Accompaniment (8 bars starting at eig 2: 2, 8, 14, 20, 26, 32, 38, 44!)
    # Format: (downbeat_eig, bass_midi, rock_chord_midis)
    BARS = [
        (2,  48, [60, 64, 67]),   # Bar 1: C major
        (8,  48, [60, 64, 67]),   # Bar 2: C major
        (14, 48, [60, 65, 69]),   # Bar 3: F/C gentle tender lift
        (20, 48, [60, 64, 67]),   # Bar 4: C major
        (26, 43, [59, 62, 65]),   # Bar 5: G7
        (32, 43, [59, 62, 65]),   # Bar 6: G7
        (38, 43, [59, 62, 67]),   # Bar 7: G7 resolving
        (44, 48, [60, 64, 67]),   # Bar 8: C major home!
    ]
    for e0, bm, ch in BARS:
        t0 = (e0 * eig_s) % dur
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.6 * SR)], t0, gain=0.38, pan=-0.16)
        add_wrap(buf, lullaby_tone(bm + 12, dur=1.5), t0, gain=0.14, pan=-0.12)
        # Signature Brahms rocking waltz off-beats (beats 1.5, 2, 3)
        for beat_off, gain_c in [(2, 0.16), (4, 0.13)]:
            tc = ((e0 + beat_off) * eig_s) % dur
            for j, cm in enumerate(ch):
                mc = pitch_shift(mar4, cm - 60)
                add_wrap(buf, mc[:int(0.60 * SR)], tc + j * 0.012, gain=gain_c, pan=-0.22 + 0.22 * j)

    # Dreamy velvet midnight music-box nursery reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(37, 0.27), (73, 0.20), (127, 0.14), (199, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 165) * decay
    mix = buf + wet * 0.50

    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
