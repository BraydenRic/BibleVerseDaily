"""Audio synthesizer for williamtell/ — Rossini's William Tell Overture Finale (1829 PD).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Electrifying galloping crystal glockenspiel + warm marimba orchestral gallop in E Major!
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
    ev_b = d["ev_b"]
    ev_a = d["ev_a"]
    ev_bar = d["ev_bar"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    for i in range(len(ev_t)):
        t = float(ev_t[i])
        m = int(ev_m[i])
        bm = int(ev_b[i])
        acc = float(ev_a[i])
        pan = -0.58 + 1.16 * (float(ev_bar[i]) / 11.0)

        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(0.65 * SR)], t, gain=0.28 * min(1.35, acc), pan=pan)
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(0.45 * SR)], t, gain=0.24 * min(1.35, acc), pan=pan * 0.65)
        if bm > 0:
            mb = pitch_shift(mar2, bm - 36)
            add_wrap(buf, mb[:int(0.85 * SR)], t, gain=0.38 * min(1.3, acc), pan=0.0)

    # Grand celebratory E-major Victory Chord on final note!
    t_end = float(ev_t[-1])
    for j, cm in enumerate([52, 59, 64, 68, 71, 76, 80, 83, 88]):
        pan = -0.60 + 0.15 * j
        if cm >= 64:
            g = pitch_shift(glock5 if cm < 84 else glock6, cm - (72 if cm < 84 else 84))
            add_wrap(buf, g[:int(1.6 * SR)], t_end + j * 0.014, gain=0.18, pan=pan)
        else:
            mb = pitch_shift(mar2, cm - 36)
            add_wrap(buf, mb[:int(1.6 * SR)], t_end, gain=0.36, pan=0.0)

    # Crisp opera-house reverb (wrap-around seamless!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(31, 0.24), (67, 0.17), (119, 0.11)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 140) * decay
    mix = buf + wet * 0.42

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
