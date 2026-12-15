"""Audio synthesizer for chess/ — "1 knight · all 64 squares · never repeats".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Marimba + Glockenspiel + crisp luxury marble chess-piece tap ASMR:
- Tactile crisp wooden-marble chess click + climbing Baroque crystal chime on every single L-shaped hop (1..64!)
- Triumphant grandmaster G-major royal chord right on square 64/64 (t=8.85s)!
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Regal G-major climbing grandmaster crystal scale
SCALE = [67, 69, 71, 74, 76, 78, 79, 81, 83, 86, 88, 91]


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


def chess_tap(pitch_hz=1850.0):
    """Crisp luxury weighted marble-wood chess piece placement tap!"""
    n = int(0.045 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    click = np.sin(2 * np.pi * pitch_hz * t) * np.exp(-t / 0.0055) * 0.45
    wood = np.sin(2 * np.pi * 290.0 * t) * np.exp(-t / 0.011) * 0.55
    return (click + wood).astype(np.float32)


def royal_pad(midi, dur=2.6):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.04)) * np.exp(-t / (0.45 * dur))
    y = 0.76 * np.sin(2 * np.pi * freq * t) + 0.24 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.65)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hop_t = d["hop_t"]
    tour_xy = d["tour_xy"]
    t_tour1 = float(d["t_tour1"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. All 64 crisp marble chess-piece hops + climbing musical crystal chime!
    for k in range(64):
        tk = float(hop_t[k + 1])
        pan = float(np.clip(tour_xy[(k + 1) % 64, 0] / 1.8, -0.70, 0.70))
        frac = k / 63.0
        # Crisp marble chess tap on every landing!
        add_wrap(buf, chess_tap(1700.0 + 900.0 * frac), tk, gain=0.34, pan=pan)
        # Musical ascending arpeggio pitch!
        idx_s = min(len(SCALE) - 1, int(frac * (len(SCALE) - 3)) + (k % 3))
        m = SCALE[idx_s]
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.65 * SR)], tk, gain=0.18 + 0.14 * frac, pan=pan)
        if k % 4 == 0:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.45 * SR)], tk, gain=0.18, pan=pan * 0.5)

    # 2. Warm grandmaster bass pillars every 16 moves!
    for idx_b, bm in [(0, 43), (16, 47), (32, 48), (48, 50)]:
        tb = float(hop_t[idx_b])
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.8 * SR)], tb, gain=0.38, pan=0.0)

    # 3. 64/64 PERFECT TOUR VICTORY FANFARE at t_tour1 (8.85s)!!
    mb_w = pitch_shift(mar2, 43 - 36)  # Deep G2 checkmate victory bass!
    add_wrap(buf, mb_w[:int(2.2 * SR)], t_tour1, gain=0.52, pan=0.0)
    WIN_CHORD = [67, 71, 74, 78, 79, 83, 86, 91]  # Radiant Gmaj9!
    for j, m in enumerate(WIN_CHORD):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(2.2 * SR)], t_tour1 + j * 0.036, gain=0.26, pan=-0.58 + 0.16 * j)
        if m <= 83:
            add_wrap(buf, royal_pad(m, dur=2.2), t_tour1, gain=0.11, pan=-0.42 + 0.14 * j)

    # 4. Crisp board-reset sweep chime
    for j, m in enumerate([86, 83, 79, 74, 71, 67]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.6 * SR)], t_hold1 + j * 0.13, gain=0.13 * (1.0 - 0.10 * j), pan=0.45 - 0.18 * j)

    # Luxury mahogany chess club salon reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(33, 0.24), (69, 0.17), (119, 0.12), (187, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 150) * decay
    mix = buf + wet * 0.44

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
