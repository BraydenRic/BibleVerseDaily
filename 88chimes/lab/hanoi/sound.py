"""Audio synthesizer for hanoi/ — "6 golden rings · Tower of Hanoi · 63 moves".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba:
- Each of the 6 rings has its own musical pitch (largest sapphire ring = deep warm C4 marimba ->
  smallest gold crown ring = sparkling E6 glockenspiel!), creating a natural fractal recursive melody
  across all 63 optimal Hanoi moves culminating in a triumphant Cmaj9 solved chord at Move 63!
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# 6 Disc Pitches (Disc 0 smallest top -> Disc 5 largest bottom): radiant Cmaj9 pentatonic fractal!
DISC_MIDIS = [88, 84, 79, 76, 72, 67]  # E6, C6, G5, E5, C5, G4!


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


def chime_pad(midi, dur=2.5):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.03)) * np.exp(-t / (0.45 * dur))
    y = 0.76 * np.sin(2 * np.pi * freq * t) + 0.24 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.65)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    move_t = d["move_t"]
    move_discs = d["move_discs"]
    move_dsts = d["move_dsts"]
    t_solved = float(d["t_solved"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. All 63 fractal Hanoi ring landings (stereo panned cleanly to Peg 1=-0.6, Peg 2=0.0, Peg 3=+0.6!)
    PEG_PAN = [-0.60, 0.0, 0.60]
    for k in range(63):
        t_land = float(move_t[k + 1])
        di = int(move_discs[k])
        dst = int(move_dsts[k])
        pan = PEG_PAN[dst]
        m = DISC_MIDIS[di]
        # Larger discs resonate deeper with marimba + sub-bass; smaller discs sparkle bright glockenspiel!
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.85 * SR)], t_land, gain=0.22 + 0.04 * di, pan=pan)
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(0.55 * SR)], t_land, gain=0.18 + 0.04 * di, pan=pan * 0.7)
        if di >= 4:
            mb = pitch_shift(mar2, (m - 24) - 36)
            add_wrap(buf, mb[:int(1.2 * SR)], t_land, gain=0.38 if di == 5 else 0.28, pan=pan * 0.4)

    # 2. 63/63 SOLVED! Radiant Cmaj9 Crystal Tower Chord at t_solved (8.85s)!!
    mb_w = pitch_shift(mar2, 48 - 36)
    add_wrap(buf, mb_w[:int(2.2 * SR)], t_solved, gain=0.50, pan=0.0)
    for j, m in enumerate([60, 64, 67, 71, 74, 79, 84, 88]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(2.0 * SR)], t_solved + j * 0.036, gain=0.24, pan=-0.55 + 0.16 * j)
        if m <= 79:
            add_wrap(buf, chime_pad(m, dur=2.1), t_solved, gain=0.11, pan=-0.40 + 0.14 * j)

    # 3. Graceful swooping harp return from Peg 3 -> Peg 1!
    for j, m in enumerate([88, 84, 79, 76, 72, 67]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(0.65 * SR)], t_hold1 + j * 0.14, gain=0.15, pan=0.55 - 0.22 * j)

    # Temple gallery marble hall reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(37, 0.25), (75, 0.18), (131, 0.13), (203, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 165) * decay
    mix = buf + wet * 0.46

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
