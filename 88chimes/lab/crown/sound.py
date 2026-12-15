"""Audio synthesizer for crown/ — Milestone #70: "send this to who deserves their crown".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + cinematic royal emotional crescendo:
- Begins with fragile lonely minor twilight chimes ("they carried so much quietly...")
- Swells upward through warm Bb-major -> C-major -> triumphant D-major royal coronation fanfare
  as the 288 crystal & gold shards assemble into the floating 3D Royal Crown!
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


def royal_pad(midi, dur=3.4):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.14)) * np.exp(-t / (0.46 * dur))
    y = (
        0.62 * np.sin(2 * np.pi * freq * t)
        + 0.24 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.9)
        + 0.14 * np.sin(2 * np.pi * (freq * 1.0025) * t)
    )
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_lock1 = float(d["t_lock1"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Emotional Heartstring Progression: Bm -> G -> D -> A -> SOARING D MAJOR CORONATION!!
    CHORDS = [
        (0.20, 47, [59, 62, 66, 71, 74]),      # Bm (quiet carrying burden)
        (2.40, 43, [55, 59, 62, 67, 71]),      # Gmaj7 (warm empathy lift)
        (4.80, 45, [57, 61, 64, 69, 73, 76]),  # A7sus -> rising hope
        (t_lock1, 50, [62, 66, 69, 74, 78, 81, 86]),  # D MAJOR ROYAL CROWN CORONATION!!
    ]
    for ci, (t0, bm, notes) in enumerate(CHORDS):
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], t0, gain=0.34 + 0.06 * ci, pan=0.0)
        add_wrap(buf, royal_pad(bm + 12, dur=3.0), t0, gain=0.18 + 0.03 * ci, pan=0.0)
        for j, m in enumerate(notes):
            pan = -0.50 + 1.00 * (j / max(len(notes) - 1, 1))
            if ci == 3:
                # Radiant sweeping diamond-harp coronation fanfare!
                g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
                add_wrap(buf, g[:int(2.4 * SR)], t0 + j * 0.055, gain=0.30, pan=pan)
                add_wrap(buf, royal_pad(m, dur=3.2), t0 + j * 0.03, gain=0.14, pan=pan * 0.7)
            else:
                # Tender emotional climbing crystal raindrops!
                g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
                add_wrap(buf, g[:int(1.4 * SR)], t0 + j * 0.34, gain=0.22 + 0.04 * ci, pan=pan * 0.7)
                mc = pitch_shift(mar4, (m - 12) - 60)
                add_wrap(buf, mc[:int(0.8 * SR)], t0 + j * 0.34, gain=0.16, pan=-pan * 0.4)

    # 2. Sparkling diamond spire lock-in chimes right before full coronation (t=6.2..7.3s)!
    for k, m in enumerate([74, 76, 78, 81, 83, 86, 88, 90]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.8 * SR)], 6.15 + k * 0.14, gain=0.20 + 0.02 * k, pan=-0.55 + 0.16 * k)

    # 3. Gentle starlight return chime into frame 0
    for j, m in enumerate([86, 81, 78, 74, 71]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.9 * SR)], t_hold1 + j * 0.22, gain=0.15 * (1.0 - 0.12 * j), pan=0.40 - 0.20 * j)

    # Majestic cathedral throne-hall reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(45, 0.28), (93, 0.21), (157, 0.15), (239, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 205) * decay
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
