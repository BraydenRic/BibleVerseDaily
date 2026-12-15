"""Audio synthesizer for vivaldi/ — Vivaldi's Spring (The Four Seasons, Op. 8 No. 1, 1725 PD).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + bright sunlit baroque string-chime accompaniment (E Major)!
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


def spring_body(midi, dur=1.4):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.012)) * np.exp(-t / (0.40 * dur))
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

    # 1. Joyous sunlit Vivaldi Spring melody on crystal glockenspiel + warm marimba harmony!
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        pan = float(np.clip((m - 79) / 8.0, -0.50, 0.50))
        is_long = (k in (6, 14, 22))  # Held B5, B5, and final F#5!
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        L = min(len(g), int((1.8 if is_long else 0.72) * SR))
        add_wrap(buf, g[:L], t, gain=0.44 if is_long else 0.38, pan=pan)
        add_wrap(buf, spring_body(m, dur=1.7 if is_long else 0.85), t, gain=0.22, pan=pan * 0.7)
        # Baroque third harmony underneath (authentic orchestral violins I & II!)
        third_map = {76: 71, 78: 75, 80: 76, 81: 76, 83: 80}
        m3 = third_map[m]
        g3 = pitch_shift(glock5, m3 - 72)
        add_wrap(buf, g3[:int(0.65 * SR)], t, gain=0.18, pan=-pan * 0.4)

    # 2. Classic Baroque E-Major Continuo Bass & Eighth-Note Harpsichord/Marimba Pulse!
    # Bars 1-5: joyous E Major pedal (E2 = 40) with gentle B7 lift on beat 4; Bar 6: B Major half-cadence (B2 = 47)!
    BARS = [
        (1.0,  40, [52, 56, 59]),   # Bar 1: E major
        (5.0,  40, [52, 56, 59]),   # Bar 2: E major
        (9.0,  40, [52, 56, 59]),   # Bar 3: E major
        (13.0, 40, [52, 56, 59]),   # Bar 4: E major
        (17.0, 40, [52, 56, 59]),   # Bar 5a: E major
        (19.0, 45, [57, 61, 64]),   # Bar 5b: A major subdominant lift!
        (21.0, 47, [54, 59, 63]),   # Bar 6: B major baroque cadence!
    ]
    for bt, bm, chs in BARS:
        tb = bt * beat_s
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.4 * SR)], tb, gain=0.42, pan=-0.15)
        for j, cm in enumerate(chs):
            mc = pitch_shift(mar4, cm - 60)
            add_wrap(buf, mc[:int(0.95 * SR)], tb + j * 0.015, gain=0.20, pan=(j - 1) * 0.18)
        # Crisp baroque quarter-note pulse
        n_q = 4 if bt in (1.0, 5.0, 9.0, 13.0) else (2 if bt in (17.0, 19.0) else 3)
        for q in range(1, n_q):
            tq = (bt + q) * beat_s
            for j, cm in enumerate(chs):
                mc = pitch_shift(mar4, cm - 60)
                add_wrap(buf, mc[:int(0.40 * SR)], tq, gain=0.13, pan=(j - 1) * 0.16)

    # Sunlit Italian palazzo hall shimmer (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(29, 0.23), (57, 0.16), (99, 0.11), (161, 0.07)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 135) * decay
    mix = buf + wet * 0.42

    mix = np.tanh(mix * 1.25) / np.tanh(1.25)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
