"""Audio synthesizer for jinglebells/ — Jingle Bells (James Lord Pierpont, 1857, Public Domain).

Joyful sparkling holiday Glockenspiel + Marimba + delicate crystalline sleigh-bell shimmer in C Major!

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


def sleigh_shimmer(dur=0.18):
    """Crisp crystalline sleigh-bell metallic high-harmonic jingle shake."""
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.008)) * np.exp(-t / 0.055)
    y = (
        0.35 * np.sin(2 * np.pi * 3520.0 * t)
        + 0.30 * np.sin(2 * np.pi * 4698.0 * t)
        + 0.22 * np.sin(2 * np.pi * 6271.0 * t)
        + 0.15 * np.sin(2 * np.pi * 7902.0 * t)
    )
    return (y * env).astype(np.float32)


def warm_pad(midi, dur=2.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.14)) * np.exp(-t / (0.46 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    ev_t = d["ev_t"]
    ev_midi = d["ev_midi"]
    ev_vel = d["ev_vel"]
    ev_bell = d["ev_bell"]
    t_reveal = float(d["t_reveal"])
    t_hold_end = float(d["t_hold_end"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Cheerful sleigh-ride bass pulse & crystal sleigh-bell jingle on every beat (0.45 -> 8.20s)
    BASS = [
        (0.45, 36), (1.45, 43), (2.45, 36), (3.55, 36),
        (4.35, 41), (5.42, 36), (6.58, 38), (7.80, 43),
    ]
    for tb, bm in BASS:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.6 * SR)], tb, gain=0.38, pan=0.0)

    t_j = 0.45
    j_idx = 0
    sh_sig = sleigh_shimmer()
    while t_j < t_reveal:
        add_wrap(buf, sh_sig, t_j, gain=0.055 if (j_idx % 2 == 0) else 0.032, pan=-0.35 if (j_idx % 2 == 0) else 0.35)
        t_j += 0.27
        j_idx += 1

    # 2. Sparkling Jingle Bells melody — Glockenspiel + warm Marimba + high crystal octave!
    for k in range(len(ev_t)):
        tk = float(ev_t[k])
        m = int(ev_midi[k])
        v = float(ev_vel[k])
        pan = float((int(ev_bell[k]) / 11.0) * 1.1 - 0.55)

        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.4 * SR)], tk, gain=0.29 * v, pan=pan)
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(0.85 * SR)], tk, gain=0.22 * v, pan=pan * 0.5)

    # 3. GRAND CHRISTMAS C-MAJOR REVEAL CHORD at t_reveal (8.35s)!
    mb_f = pitch_shift(mar2, 36 - 36)
    add_wrap(buf, mb_f[:int(2.6 * SR)], t_reveal, gain=0.52, pan=0.0)
    add_wrap(buf, sh_sig, t_reveal, gain=0.085, pan=0.0)
    for j, m in enumerate([60, 64, 67, 72, 76, 79, 84, 88]):
        pan = -0.60 + 0.17 * j
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(2.3 * SR)], t_reveal + j * 0.032, gain=0.21, pan=pan)
        if m <= 76:
            add_wrap(buf, warm_pad(m, dur=2.3), t_reveal, gain=0.084, pan=pan * 0.6)

    # 4. Festive twinkling sleigh fade return [10.45 -> 11.75s]
    for j, m in enumerate([84, 79, 76, 72]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(0.95 * SR)], t_hold_end + j * 0.26, gain=0.14 * (1.0 - 0.14 * j), pan=0.35 - 0.22 * j)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(42, 0.28), (90, 0.21), (156, 0.15), (244, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 180) * decay
    mix = buf + wet * 0.52

    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
