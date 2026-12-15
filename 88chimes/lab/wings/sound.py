"""Audio synthesizer for wings/ — Milestone #80: "send this to who lifts you up".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + breathtaking angelic uplifting harp & choir-pad resonance:
- Starts quiet & tender in F#m -> lifts smoothly through Dmaj7 -> E6 -> SOARING A-MAJOR ANGEL WINGS!!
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


def angel_pad(midi, dur=3.4):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.16)) * np.exp(-t / (0.46 * dur))
    y = (
        0.58 * np.sin(2 * np.pi * freq * t)
        + 0.24 * np.sin(2 * np.pi * (freq * 1.003) * t)
        + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.9)
    )
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_open1 = float(d["t_open1"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 4 Uplifting Emotional Chords: F#m -> Dmaj7 -> Eadd9 -> RADIANT A MAJOR ANGELIC SOAR!!
    CHORDS = [
        (0.15, 42, [61, 66, 69, 73]),                  # F#m (quiet folded wings)
        (2.40, 38, [62, 66, 69, 73, 76]),              # Dmaj7 (beginning to unfurl)
        (4.65, 40, [64, 68, 71, 76, 80, 83]),          # Eadd9 (sweeping skyward!)
        (t_open1, 45, [57, 64, 69, 73, 76, 81, 85, 88, 93]),  # FULL A MAJOR ANGEL WINGS!!
    ]
    for ci, (t0, bm, notes) in enumerate(CHORDS):
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], t0, gain=0.34 + 0.06 * ci, pan=0.0)
        add_wrap(buf, angel_pad(bm + 12, dur=3.2), t0, gain=0.18 + 0.03 * ci, pan=0.0)
        for j, m in enumerate(notes):
            pan = -0.58 + 1.16 * (j / max(len(notes) - 1, 1))
            if ci == 3:
                # Sweeping stereo heavenly harp wings unfurling!
                g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
                add_wrap(buf, g[:int(2.4 * SR)], t0 + j * 0.052, gain=0.28, pan=pan)
                if m <= 85:
                    add_wrap(buf, angel_pad(m, dur=3.2), t0 + j * 0.03, gain=0.12, pan=pan * 0.7)
            else:
                g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
                add_wrap(buf, g[:int(1.4 * SR)], t0 + j * 0.34, gain=0.22 + 0.04 * ci, pan=pan * 0.7)
                mc = pitch_shift(mar4, (m - 12) - 60)
                add_wrap(buf, mc[:int(0.8 * SR)], t0 + j * 0.34, gain=0.15, pan=-pan * 0.4)

    # Gentle feather-fold chime descent back into frame 0!
    for j, m in enumerate([88, 85, 81, 76, 73, 69]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.9 * SR)], t_hold1 + j * 0.20, gain=0.14 * (1.0 - 0.11 * j), pan=0.45 - 0.18 * j)

    # Ethereal celestial cathedral sky reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(47, 0.28), (97, 0.21), (163, 0.15), (241, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 210) * decay
    mix = buf + wet * 0.56

    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
