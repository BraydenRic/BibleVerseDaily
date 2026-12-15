"""Audio synthesizer for northstar/ — "send this to who always guides you home".

Emotional warm D-major cinematic celesta-glockenspiel + marimba longing progression
resolving into a soaring home-coming golden chord at Polaris lock-on!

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


def warm_pad(midi, dur=2.6):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.22)) * np.exp(-t / (0.48 * dur))
    y = 0.80 * np.sin(2 * np.pi * freq * t) + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.9)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_spin0 = float(d["t_spin0"])
    t_lock = float(d["t_lock"])
    t_hold_end = float(d["t_hold_end"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Emotional chord journey: Bm7 (lost in the dark) -> Gmaj7 (searching) -> Asus4 (reaching) -> Dmaj9 (HOME!)
    PROGRESSION = [
        (0.25, 47, [62, 66, 69, 71, 74]),   # Bm7
        (2.75, 43, [62, 66, 67, 71, 74]),   # Gmaj7
        (5.35, 45, [62, 64, 69, 74, 76]),   # Asus4 -> A7
    ]
    for tb, bm, notes in PROGRESSION:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.5 * SR)], tb, gain=0.36, pan=0.0)
        add_wrap(buf, warm_pad(bm + 12, dur=2.5), tb, gain=0.075, pan=0.0)
        for j, m in enumerate(notes):
            tk = tb + j * 0.44
            pan = -0.45 + 0.22 * j
            g = pitch_shift(glock5, m - 72)
            add_wrap(buf, g[:int(1.6 * SR)], tk, gain=0.22, pan=pan)
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(1.0 * SR)], tk + 0.01, gain=0.18, pan=-pan * 0.5)

    # Gentle accelerating magnetic heartbeat pings approaching Polaris lock-on (6.90 -> 7.80s)
    for k, m in enumerate([74, 76, 78, 81]):
        tk = 6.95 + k * 0.23
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.3 * SR)], tk, gain=0.20 + 0.03 * k, pan=-0.25 + 0.16 * k)

    # POLARIS LOCK-ON — Radiant "YOU ARE MY NORTH STAR" Dmaj9 Homecoming Chord at t_lock (7.95s)!
    mb_f = pitch_shift(mar2, 38 - 36)  # deep warm D2
    add_wrap(buf, mb_f[:int(2.8 * SR)], t_lock, gain=0.50, pan=0.0)
    for j, m in enumerate([62, 66, 69, 73, 74, 78, 81, 86]):
        pan = -0.60 + 0.17 * j
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(2.5 * SR)], t_lock + j * 0.042, gain=0.21, pan=pan)
        if m <= 78:
            add_wrap(buf, warm_pad(m, dur=2.6), t_lock, gain=0.088, pan=pan * 0.65)

    # Serene starry tail back to beginning [10.30 -> 11.75s]
    for j, m in enumerate([81, 78, 74, 69, 66]):
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(1.0 * SR)], t_hold_end + j * 0.28, gain=0.13 * (1.0 - 0.12 * j), pan=0.38 - 0.19 * j)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(50, 0.31), (106, 0.23), (182, 0.17), (284, 0.12)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 205) * decay
    mix = buf + wet * 0.60

    mix = np.tanh(mix * 1.12) / np.tanh(1.12)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
