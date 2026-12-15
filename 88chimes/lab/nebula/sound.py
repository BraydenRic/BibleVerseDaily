"""Audio synthesizer for nebula/ — "from 1 atom to a golden nebula · as above, so below".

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


def cosmic_pad(midi, dur=3.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.22)) * np.exp(-t / (0.48 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.8)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_sol = float(d["t_sol"])
    t_neb = float(d["t_neb"])
    t_ret = float(d["t_ret"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Cosmic Bb Lydian harmonic scale (Bb, C, D, E, F, G, A!)
    SCALE = [58, 60, 62, 65, 67, 70, 72, 74, 77, 79, 82, 84, 86, 89]

    # 1. Atom scale (0.0 -> 2.70s): rapid sparkling quantum orbital chimes!
    for k in range(18):
        tk = 0.12 + k * 0.14
        m = SCALE[6 + (k % 6)]
        pan = 0.65 * np.sin(k * 1.1)
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(0.85 * SR)], tk, gain=0.17, pan=pan)

    # 2. Solar System zoom-out (2.70 -> 6.00s): warm expanding orbital swells (Gmin9 -> EbMaj9)
    for tb, bm, chord in [
        (t_sol,        43, [55, 62, 65, 69, 74, 77]),
        (t_sol + 1.70, 39, [51, 58, 63, 67, 70, 74]),
    ]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], tb, gain=0.40, pan=0.0)
        for j, m in enumerate(chord):
            pan = -0.52 + 0.21 * j
            if m <= 70:
                add_wrap(buf, cosmic_pad(m, dur=2.6), tb, gain=0.075, pan=pan * 0.6)
            if m >= 62:
                g = pitch_shift(glock5, m - 72)
                add_wrap(buf, g[:int(1.8 * SR)], tb + j * 0.14, gain=0.19, pan=pan)

    # 3. GOLDEN NEBULA (6.00 -> 9.75s): Vast awe-inspiring Bbmaj9#11 Nebula Bloom!
    mb_n = pitch_shift(mar2, 46 - 36)
    add_wrap(buf, mb_n[:int(3.2 * SR)], t_neb, gain=0.52, pan=0.0)
    for j, m in enumerate([46, 53, 58, 62, 65, 69, 72, 74, 77, 81, 82, 86, 89]):
        pan = -0.70 + 1.40 * (j / 12.0)
        tj = t_neb + j * 0.045
        if m <= 74:
            add_wrap(buf, cosmic_pad(m, dur=3.2), tj, gain=0.090, pan=pan * 0.6)
        if m >= 62:
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            add_wrap(buf, g[:int(2.4 * SR)], tj, gain=0.20, pan=pan)

    # 4. Reverse zoom collapsing smoothly back into quantum chimes [9.75 -> 11.8s]
    for j, m in enumerate([89, 86, 82, 77, 74, 70, 65]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.0 * SR)], t_ret + j * 0.24, gain=0.14 * (1.0 - 0.10 * j), pan=0.50 - 0.16 * j)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(51, 0.30), (109, 0.23), (187, 0.17), (299, 0.12)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 220) * decay
    mix = buf + wet * 0.60

    mix = np.tanh(mix * 1.16) / np.tanh(1.16)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
