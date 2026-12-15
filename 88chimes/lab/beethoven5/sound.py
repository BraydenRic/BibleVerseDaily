"""Audio synthesizer for beethoven5/ — Beethoven's Symphony No. 5 in C minor (Op. 67, 1808 PD).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Thunderous concert-hall crystal tubular chimes + resonant bass marimba timpani impacts:
- Instant 0.8s recognition on the iconic G-G-G-Eb!! / F-F-F-D!! fate motif
- Rich orchestral octave doubling + warm brassy cathedral resonance on every fermata & C-minor climax!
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


def brass_sustain(midi, dur=1.4):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.025)) * np.exp(-t / (0.48 * dur))
    y = (
        0.65 * np.sin(2 * np.pi * freq * t)
        + 0.25 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
        + 0.10 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.35)
    )
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    ev_t = d["ev_t"]
    ev_m = d["ev_m"]
    ev_d = d["ev_d"]
    ev_a = d["ev_a"]
    ev_b = d["ev_b"]
    ev_p = d["ev_p"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    for i in range(len(ev_t)):
        t = float(ev_t[i])
        m = int(ev_m[i])
        nd = float(ev_d[i])
        acc = float(ev_a[i])
        bm = int(ev_b[i])
        pan = -0.58 + 1.16 * (float(ev_p[i]) / 11.0)

        # Crisp crystal chime lead note + warm lower octave body (just like Beethoven's unison strings!)
        g_hi = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        clip_len = int(min(len(g_hi), max(0.32, nd * 1.45) * SR))
        add_wrap(buf, g_hi[:clip_len], t, gain=0.28 * min(1.35, acc), pan=pan)

        # Octave-below unison marimba punch for unmistakable symphonic weight!
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(min(len(mc), max(0.30, nd * 1.3) * SR))], t, gain=0.30 * min(1.35, acc), pan=pan * 0.65)

        # Deep thunderous bass slam + warm sustain on fermata notes & climax!
        if bm > 0:
            mb = pitch_shift(mar2, bm - 36)
            add_wrap(buf, mb[:int(min(len(mb), max(1.0, nd * 1.6) * SR))], t, gain=0.48 * min(1.3, acc / 1.2), pan=0.0)
            if acc >= 1.4:
                add_wrap(buf, brass_sustain(m - 12, dur=max(1.1, nd * 1.2)), t, gain=0.16, pan=pan * 0.4)
                add_wrap(buf, brass_sustain(bm, dur=max(1.2, nd * 1.3)), t, gain=0.18, pan=0.0)

    # Final thunderous C-minor symphonic chord at 10.18s (C2, C3, G3, C4, Eb4, G4, C5, Eb5, G5)!
    t_end = float(ev_t[-1])
    for j, cm in enumerate([48, 55, 60, 63, 67, 72, 75, 79, 84]):
        pan = -0.60 + 0.15 * j
        if cm <= 67:
            add_wrap(buf, brass_sustain(cm, dur=1.85), t_end, gain=0.12, pan=pan * 0.5)
        if cm >= 60:
            g = pitch_shift(glock5 if cm < 84 else glock6, cm - (72 if cm < 84 else 84))
            add_wrap(buf, g[:int(1.7 * SR)], t_end + j * 0.015, gain=0.18, pan=pan)

    # Grand Vienna Konzerthaus reverberation (seamless wrap!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(39, 0.28), (83, 0.21), (143, 0.15), (229, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 180) * decay
    mix = buf + wet * 0.50

    mix = np.tanh(mix * 1.20) / np.tanh(1.20)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
