"""Audio synthesizer for chimes88/ — MILESTONE #88 FLAGSHIP: "88 crystal chimes · wait for the final chord".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

EXACTLY 88 real crystal chime strikes climbing a lush 5-octave D-Lydian concert harp cascade,
culminating at 8.20s in the ULTIMATE 88-CHIME GRAND CATHEDRAL CHORD (@88chimes signature sound)!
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


def cathedral_pad(midi, dur=2.8):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.08)) * np.exp(-t / (0.46 * dur))
    y = (
        0.72 * np.sin(2 * np.pi * freq * t)
        + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.9)
        + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.4)
    )
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_strike = d["t_strike"]  # (88,)
    t_climax = float(d["t_climax"])
    t_hold_end = float(d["t_hold_end"])
    theta_k = d["theta_k"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 88-chime ascending harmonic palette (D Major / Lydian concert harp tuning spanning D2 -> D7!)
    # Every step sings in crystal-clear consonant harmony (zero muddy semitone clashes!)
    DEG = [0, 2, 4, 6, 7, 9, 11]  # Lydian / radiant major scale degrees
    POOL = []
    for oct_base in [38, 50, 62, 74, 86]:  # D2, D3, D4, D5, D6
        for deg in DEG:
            POOL.append(oct_base + deg)
    POOL.append(98)  # D7 crown shimmer!

    # 1. ALL 88 INDIVIDUAL CHIME STRIKES!
    for k in range(88):
        tk = float(t_strike[k])
        u = k / 87.0
        # Map k in 0..87 smoothly across our consonant 36-note 5-octave harp pool (with subtle octave shimmer)
        p_idx = min(len(POOL) - 1, int(round(u * (len(POOL) - 1))))
        m = POOL[p_idx]
        # Pan follows the 3-turn golden helix smoothly!
        pan = float(0.62 * np.cos(theta_k[k]))

        if m < 56:
            # Deep majestic bass chimes (marimba 2 + octave glock overtone!)
            mb = pitch_shift(mar2, m - 36)
            add_wrap(buf, mb[:int(1.6 * SR)], tk, gain=0.28, pan=pan * 0.5)
            mc = pitch_shift(mar4, (m + 12) - 60)
            add_wrap(buf, mc[:int(1.1 * SR)], tk, gain=0.22, pan=pan * 0.7)
            g = pitch_shift(glock5, (m + 24) - 72)
            add_wrap(buf, g[:int(1.0 * SR)], tk, gain=0.10, pan=pan)
        elif m < 72:
            # Warm mid-range crystal chimes (marimba 4 + bright glock5 bell!)
            mc = pitch_shift(mar4, m - 60)
            add_wrap(buf, mc[:int(1.1 * SR)], tk, gain=0.22, pan=pan * 0.7)
            g = pitch_shift(glock5, (m + 12) - 72)
            add_wrap(buf, g[:int(1.2 * SR)], tk, gain=0.16, pan=pan)
        else:
            # Sparkling upper crystal chimes (pure VSCO2 glockenspiel!)
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            # Slightly taper gain at very top speed so 88 hits stay silky and never clip
            gain = 0.21 - 0.05 * u
            add_wrap(buf, g[:int(1.4 * SR)], tk, gain=gain, pan=pan)

    # 2. Warm rising harmonic bass anchors at Turn 1, Turn 2, Turn 3 (builds epic tension!)
    for tb, bm, pad_m in [
        (0.30, 38, [50, 57, 62]),      # D foundation
        (2.90, 45, [57, 61, 64, 69]),  # A major rising
        (5.55, 47, [59, 66, 69, 73]),  # Bm9 soaring
    ]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.2 * SR)], tb, gain=0.36, pan=0.0)
        for j, pm in enumerate(pad_m):
            add_wrap(buf, cathedral_pad(pm, dur=2.4), tb + j * 0.05, gain=0.055, pan=-0.3 + 0.2 * j)

    # 3. THE ULTIMATE @88CHIMES GRAND CATHEDRAL CHORD AT t_climax (8.20s)!!
    # D Major 9 / Lydian Cathedral Bloom spanning D2 -> F#7!
    mb_grand = pitch_shift(mar2, 38 - 36)
    add_wrap(buf, mb_grand[:int(3.0 * SR)], t_climax, gain=0.56, pan=0.0)
    mb_oct = pitch_shift(mar2, 50 - 36)
    add_wrap(buf, mb_oct[:int(2.8 * SR)], t_climax + 0.02, gain=0.40, pan=0.0)

    GRAND_CHORD = [50, 57, 62, 66, 69, 73, 74, 78, 81, 85, 86, 90, 93, 98]
    for j, m in enumerate(GRAND_CHORD):
        pan = -0.72 + 1.44 * (j / (len(GRAND_CHORD) - 1.0))
        tj = t_climax + j * 0.024
        if m <= 74:
            add_wrap(buf, cathedral_pad(m, dur=2.9), tj, gain=0.095, pan=pan * 0.6)
        if m >= 62:
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            add_wrap(buf, g[:int(2.6 * SR)], tj, gain=0.22, pan=pan)

    # Shimmering descending jewel tail on smooth loop close [10.65 -> 11.75s]
    for j, m in enumerate([90, 86, 81, 78, 74, 69, 62]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(0.85 * SR)], t_hold_end + j * 0.14, gain=0.12 * (1.0 - 0.10 * j), pan=0.50 - 0.16 * j)

    # Monumental concert-cathedral reverb (exact seamless wrap!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(43, 0.30), (91, 0.23), (157, 0.17), (251, 0.12), (379, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 210) * decay
    mix = buf + wet * 0.58

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
