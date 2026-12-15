"""Audio synthesizer for hilbert/ — "1 single line fills every crystal · Hilbert curve".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Fractal recursive crystal chime arpeggio mirroring the Order-4 Hilbert Curve's self-similar quadrants:
- 4 distinct harmonic quadrants (Fmaj7 -> Dm9 -> Bbmaj9 -> C13 -> Fmaj9 GRAND SPACE-FILLED CHORD!)
- Accelerating crisp crystal ticks as the unbroken golden path weaves through all 256 nodes!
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


def crystal_pad(midi, dur=2.3):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.05)) * np.exp(-t / (0.45 * dur))
    y = 0.76 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    coords = d["coords"]
    t_draw0 = float(d["t_draw0"])
    t_draw1 = float(d["t_draw1"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 4 fractal quadrants of the Hilbert Curve -> 4 luminous chords (F -> Dm -> Bb -> C)!
    QUADS = [
        (41, [65, 69, 72, 76, 77, 81, 84, 88]),  # Q1: Fmaj7
        (38, [62, 65, 69, 72, 76, 77, 81, 86]),  # Q2: Dm9
        (46, [62, 65, 69, 70, 74, 77, 81, 86]),  # Q3: Bbmaj9
        (48, [64, 67, 70, 74, 76, 79, 84, 88]),  # Q4: C9 soaring!
    ]

    # Place 128 crisp recursive chimes (every 2nd Hilbert vertex) following the exact p = u^1.22 timing!
    for k in range(128):
        v_idx = k * 2
        u_lin = v_idx / 255.0
        # Invert p = u^1.22 * 255 -> u = u_lin^(1/1.22)
        tk = t_draw0 + (t_draw1 - t_draw0) * (u_lin ** (1.0 / 1.22))
        q_i = min(3, v_idx // 64)
        _, scale = QUADS[q_i]
        # Fractal self-similar note pattern inside each 4-node U-turn!
        sub_step = (k % 4) + ((k // 4) % 4)
        m = scale[sub_step % len(scale)]
        pan = float(np.clip(coords[v_idx, 0] / 2.2, -0.75, 0.75))

        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(0.85 * SR)], tk, gain=0.14 + 0.04 * u_lin, pan=pan)
        if k % 4 == 0:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.65 * SR)], tk, gain=0.18, pan=pan * 0.65)

    # Quadrant completion bass blooms (exact start of Q1, Q2, Q3, Q4!)
    for q_i in range(4):
        u_q = (q_i * 64) / 255.0
        tq = t_draw0 + (t_draw1 - t_draw0) * (u_q ** (1.0 / 1.22))
        bm = QUADS[q_i][0]
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.8 * SR)], tq, gain=0.38, pan=0.0)

    # 256 / 256 SPACE FILLED GRAND F-MAJOR-9TH EUREKA BLOOM at t_draw1 (8.35s)!!
    mb_fin = pitch_shift(mar2, 41 - 36)
    add_wrap(buf, mb_fin[:int(2.4 * SR)], t_draw1, gain=0.52, pan=0.0)
    for j, m in enumerate([65, 69, 72, 76, 77, 81, 84, 88, 93]):
        pan = -0.62 + 0.155 * j
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(2.2 * SR)], t_draw1 + j * 0.032, gain=0.23, pan=pan)
        if m <= 81:
            add_wrap(buf, crystal_pad(m, dur=2.2), t_draw1, gain=0.095, pan=pan * 0.65)

    # Crisp rewind shimmer [10.50 -> 11.75s]
    for j, m in enumerate([88, 84, 81, 77, 72, 69, 65]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(0.65 * SR)], t_hold1 + j * 0.16, gain=0.12 * (1.0 - 0.08 * j), pan=0.48 - 0.16 * j)

    # Clean studio acoustic chamber reverb (wrap-around seamless!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(37, 0.25), (79, 0.18), (137, 0.12), (211, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 160) * decay
    mix = buf + wet * 0.45

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
