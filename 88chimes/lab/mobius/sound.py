"""Audio synthesizer for mobius/ — "1 marble · infinite Möbius strip".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + hypnotic infinite Shepard-like Möbius chime loop:
- 24 crystalline gate pings (12 rising along the Outer side, 12 shimmering mirrored return along the Inner side!)
- Warm cycling harmonic marimba bass pulse + airy luminous resonance (seamless exact loop!)
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Lydian-mystical 24-gate infinite palindrome arpeggio (D Lydian: climbs up on Outer loop, glides through Inner twist!)
GATE_MIDIS = [
    # Loop 1/2 (Outer side: rising radiant D Lydian wonder)
    62, 66, 69, 73, 74, 78, 81, 85, 86, 85, 81, 78,
    # Loop 2/2 (Inner side: inverted emerald-sapphire mirror cascade -> lands seamlessly back on D4!)
    76, 79, 83, 86, 88, 90, 86, 83, 79, 76, 73, 69,
]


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


def glass_drone(midi, dur=2.6):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.08)) * np.exp(-t / (0.45 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. 24 hypnotic crystalline gate chimes + subtle rolling bead sub-echo!
    for k, t in enumerate(hit_t):
        t = float(t)
        m = GATE_MIDIS[k % len(GATE_MIDIS)]
        pan = 0.58 * np.sin(2 * np.pi * k / 12.0)
        is_flip = (k in (0, 12))
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(1.4 * SR)], t, gain=0.44 if is_flip else 0.34, pan=pan)
        # Warm marimba tactile wood-crystal click underneath
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(0.55 * SR)], t, gain=0.22, pan=pan * 0.6)
        # Delicate half-beat ghost echo from trailing jewel beads!
        g_e = pitch_shift(glock6, (m + 12) - 84 if m < 78 else m - 84)
        add_wrap(buf, g_e[:int(0.45 * SR)], t + 0.25, gain=0.11, pan=-pan * 0.5)

    # 2. Flowing warm Möbius bass progression (D -> G -> Em -> A7 -> D seamlessly!)
    BASS = [(0.0, 50), (3.0, 55), (6.0, 52), (9.0, 45)]  # D3 -> G3 -> E3 -> A2!
    for tb, bm in BASS:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.2 * SR)], tb, gain=0.44, pan=0.0)
        add_wrap(buf, glass_drone(bm + 12, dur=3.2), tb, gain=0.20, pan=-0.20)
        add_wrap(buf, glass_drone(bm + 19, dur=3.0), tb, gain=0.14, pan=0.20)

    # Lush infinite crystal gallery reverb (seamless wrap!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(41, 0.26), (83, 0.19), (139, 0.14), (217, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 185) * decay
    mix = buf + wet * 0.52

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
