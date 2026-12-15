"""Audio synthesizer for hall/ — Grieg's In the Hall of the Mountain King (1875, public domain).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Marimba + Glockenspiel + dramatic orchestral pizzicato-to-tutti crescendo:
- Pass 1 (1.0x, B3..B4): Sneaky hushed pizzicato marimba tiptoe + hollow cavern bass pulse
- Pass 2 (1.5x, B4..B5): Louder crisp glockenspiel + driving stomping B-F# fifth bass
- Pass 3 (2.1x, B4+B5..B5+B6): Blazing full-octave orchestral climax + thunderous troll-king timpani hits!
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


def cavern_timpani(midi, dur=0.55):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    f_env = freq * (1.0 + 0.08 * np.exp(-t / 0.025))
    y = np.sin(2 * np.pi * np.cumsum(f_env) / SR) * np.exp(-t / 0.16)
    return y.astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]
    hit_pass = d["hit_pass"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Iconic Accelerando Melody across 3 escalating intensity tiers!
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        p = int(hit_pass[k])
        pan = float(np.clip(((m % 12) - 5.5) / 8.0, -0.55, 0.55))

        if p == 0:
            # Pass 1: Sneaky crisp pizzicato marimba + delicate crystal glint!
            mc = pitch_shift(mar4, m - 60)
            add_wrap(buf, mc[:int(0.45 * SR)], t, gain=0.40, pan=pan)
            g = pitch_shift(glock5, (m + 12) - 72)
            add_wrap(buf, g[:int(0.32 * SR)], t, gain=0.14, pan=pan * 0.7)
        elif p == 1:
            # Pass 2: Punchy marimba + bright crystal glockenspiel doubling!
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.42 * SR)], t, gain=0.42, pan=pan * 0.8)
            g = pitch_shift(glock5, m - 72)
            add_wrap(buf, g[:int(0.50 * SR)], t, gain=0.38, pan=pan)
        else:
            # Pass 3: FULL TROLL-KING FRENZY — roaring octave crystal + marimba power!!
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.38 * SR)], t, gain=0.44, pan=-pan * 0.6)
            g1 = pitch_shift(glock5, m - 72)
            add_wrap(buf, g1[:int(0.55 * SR)], t, gain=0.44, pan=pan)
            g2 = pitch_shift(glock6, (m + 12) - 84)
            add_wrap(buf, g2[:int(0.45 * SR)], t, gain=0.34, pan=-pan * 0.8)

    # 2. Classic Mountain King Stomping B-F# Bass Ostinato (accelerates identically with each pass!!)
    PASS_SPEC = [
        (0.00, 0.175, 0.24, 0.18),  # Pass 1: quiet stalking footsteps
        (5.60, 0.115, 0.42, 0.36),  # Pass 2: heavy marching footsteps
        (9.28, 0.085, 0.58, 0.56),  # Pass 3: thunderous cavern stampede!
    ]
    for t0, es, g_mar, g_timp in PASS_SPEC:
        for beat in range(16):  # 16 quarter notes (4 bars * 4 beats)
            tb = t0 + beat * 2 * es
            bm = 35 if (beat % 2 == 0) else 42  # B1 / F#2 stomping fifth!
            mb = pitch_shift(mar2, bm - 36)
            add_wrap(buf, mb[:int(0.65 * SR)], tb, gain=g_mar, pan=-0.12 if (beat % 2 == 0) else 0.12)
            add_wrap(buf, cavern_timpani(bm + 12, dur=0.45), tb, gain=g_timp, pan=0.0)

    # Echoing stone mountain cavern reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(31, 0.24), (67, 0.17), (113, 0.12), (179, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 145) * decay
    mix = buf + wet * 0.44

    mix = np.tanh(mix * 1.24) / np.tanh(1.24)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.86 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
