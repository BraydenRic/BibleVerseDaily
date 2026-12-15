"""Audio synthesizer for waltz/ — Strauss's The Blue Danube Waltz (1866, public domain).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + sumptuous Viennese 3/4 ballroom waltz accompaniment!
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


def waltz_string(midi, dur=1.5):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.025)) * np.exp(-t / (0.45 * dur))
    y = 0.72 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.6)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    beat_s = float(d["beat_s"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]
    hit_echo = d["hit_echo"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Iconic Blue Danube Melody (warm sweeping cello/marimba theme + sparkling high crystal echoes!)
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        is_e = int(hit_echo[k])
        pan = 0.42 if is_e else -0.25
        if is_e == 0:
            # Warm sweeping low/mid theme doubled at octave for clear smartphone shimmer!
            mc = pitch_shift(mar4, m - 60)
            add_wrap(buf, mc[:int(0.95 * SR)], t, gain=0.40, pan=pan)
            g = pitch_shift(glock5, (m + 12) - 72)
            add_wrap(buf, g[:int(1.2 * SR)], t, gain=0.34, pan=pan * 0.7)
            add_wrap(buf, waltz_string(m + 12, dur=1.4), t, gain=0.20, pan=pan * 0.5)
        else:
            # Signature high twinkling Viennese ballroom chandelier echoes ("PING! PING!")
            g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
            add_wrap(buf, g[:int(0.85 * SR)], t, gain=0.42, pan=pan)

    # 2. Classic Viennese 3/4 "OOM - pah - pah" Ballroom Accompaniment (16 bars = 48 beats!)
    # Bars 1..6: D major | Bars 7..14: A7 | Bars 15..16: D major home!
    for bar in range(16):
        is_a7 = (6 <= bar <= 13)
        bm = 45 if is_a7 else 50  # A2 vs D3!
        ch = [55, 61, 64] if is_a7 else [54, 57, 62]  # A7 vs D major!
        b0 = bar * 3
        # Beat 1: warm "OOM" bass
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(0.9 * SR)], b0 * beat_s, gain=0.38, pan=-0.16)
        # Beats 2 & 3: lilting "pah - pah" ballroom waltz chords!
        for sub, gn in [(1, 0.16), (2, 0.13)]:
            tc = (b0 + sub) * beat_s
            for j, cm in enumerate(ch):
                mc = pitch_shift(mar4, cm - 60)
                add_wrap(buf, mc[:int(0.35 * SR)], tc, gain=gn, pan=-0.22 + 0.22 * j)

    # Grand Viennese Golden Musikverein Hall reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(39, 0.27), (81, 0.20), (137, 0.14), (215, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 180) * decay
    mix = buf + wet * 0.50

    mix = np.tanh(mix * 1.16) / np.tanh(1.16)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
