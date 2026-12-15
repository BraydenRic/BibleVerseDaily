"""Audio synthesizer for carmen/ — Bizet's Carmen Habanera (1875 PD) with unmistakable dotted Habanera bass!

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


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    ev_t = d["ev_t"]
    ev_m = d["ev_m"]
    ev_a = d["ev_a"]
    ev_rib = d["ev_rib"]
    q = float(d["q_beat"])
    t0 = float(d["t0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Iconic hypnotic Habanera ostinato bass pattern every 2-beat bar: D2(0.0) - A2(0.75q) - F2(1.0q) - A2(1.5q)!
    for bar in range(11):
        tb = t0 + bar * (2.0 * q)
        if tb > 10.6:
            break
        for off_q, bm, g_b in [(0.0, 38, 0.42), (0.75, 45, 0.24), (1.0, 41, 0.30), (1.5, 45, 0.24)]:
            mb = pitch_shift(mar2, bm - 36)
            add_wrap(buf, mb[:int(0.55 * SR)], tb + off_q * q, gain=g_b, pan=0.0)

    # 2. Seductive descending chromatic crystal melody!
    for i in range(len(ev_t)):
        t = float(ev_t[i])
        m = int(ev_m[i])
        acc = float(ev_a[i])
        # rib 12 (D6) is left (-0.58), rib 0 (D5) is right (+0.58)
        pan = 0.58 - 1.16 * (float(ev_rib[i]) / 12.0)

        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.1 * SR)], t, gain=0.30 * min(1.3, acc), pan=pan)
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(0.7 * SR)], t, gain=0.22 * min(1.3, acc), pan=pan * 0.65)

    # 3. Dramatic Spanish D-minor Final Cadence Chord!
    t_end = float(ev_t[-1])
    for j, cm in enumerate([38, 50, 57, 62, 65, 69, 74, 77, 81, 86]):
        pan = -0.60 + 0.133 * j
        if cm >= 62:
            g = pitch_shift(glock5 if cm < 84 else glock6, cm - (72 if cm < 84 else 84))
            add_wrap(buf, g[:int(1.8 * SR)], t_end + j * 0.016, gain=0.19, pan=pan)
        else:
            mb = pitch_shift(mar2, cm - 36)
            add_wrap(buf, mb[:int(1.8 * SR)], t_end, gain=0.38, pan=0.0)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(37, 0.27), (79, 0.20), (139, 0.14), (221, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 165) * decay
    mix = buf + wet * 0.48

    mix = np.tanh(mix * 1.16) / np.tanh(1.16)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
