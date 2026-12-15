"""Audio synthesizer for butterfly/ — "watch 1 chrysalis bloom into 100 crystal butterflies".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>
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


def bloom_pad(midi, dur=2.8):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.18)) * np.exp(-t / (0.46 * dur))
    y = 0.80 * np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_open0 = float(d["t_open0"])
    t_bloom1 = float(d["t_bloom1"])
    t_hold_end = float(d["t_hold_end"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Radiant E Major Lydian flutter scale!
    SCALE = [64, 66, 68, 70, 71, 73, 76, 78, 80, 83, 85, 88, 90, 92]

    # 1. Chrysalis gentle emerald heartbeat (0.15 -> 1.70s)
    mb0 = pitch_shift(mar2, 40 - 36)
    add_wrap(buf, mb0[:int(2.2 * SR)], 0.15, gain=0.32, pan=0.0)
    for k, m in enumerate([64, 68, 71, 76]):
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(1.4 * SR)], 0.20 + k * 0.35, gain=0.16, pan=-0.25 + 0.16 * k)

    # 2. 64 fluttering emerging crystal butterfly chimes spiraling outward (1.70 -> 7.15s)!
    for k in range(64):
        u = k / 63.0
        tk = t_open0 + (t_bloom1 - t_open0) * (u ** 0.92)
        idx_s = min(len(SCALE) - 1, int(u * (len(SCALE) - 3)) + (k % 3))
        m = SCALE[idx_s]
        pan = 0.72 * np.sin(2.0 * np.pi * u * 3.5)
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.3 * SR)], tk, gain=0.14 + 0.05 * u, pan=pan)
        if k % 5 == 0:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.9 * SR)], tk, gain=0.16, pan=pan * 0.6)

    for tb, bm in [(1.80, 45), (4.40, 47)]:  # A -> B rising
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.2 * SR)], tb, gain=0.36, pan=0.0)

    # 3. 100 / 100 METAMORPHOSIS COMPLETE — radiant E-major-9th canopy bloom at 7.15s!
    mb_f = pitch_shift(mar2, 40 - 36)
    add_wrap(buf, mb_f[:int(2.8 * SR)], t_bloom1, gain=0.50, pan=0.0)
    for j, m in enumerate([64, 68, 71, 75, 76, 80, 83, 88, 92]):
        pan = -0.64 + 0.16 * j
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(2.4 * SR)], t_bloom1 + j * 0.04, gain=0.21, pan=pan)
        if m <= 80:
            add_wrap(buf, bloom_pad(m, dur=2.6), t_bloom1, gain=0.088, pan=pan * 0.65)

    # 4. Graceful magical flutter return [9.75 -> 11.75s]
    for j, m in enumerate([88, 83, 80, 76, 71, 68, 64]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.0 * SR)], t_hold_end + j * 0.25, gain=0.14 * (1.0 - 0.09 * j), pan=0.45 - 0.15 * j)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(45, 0.29), (95, 0.22), (163, 0.16), (259, 0.11)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 195) * decay
    mix = buf + wet * 0.56

    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
