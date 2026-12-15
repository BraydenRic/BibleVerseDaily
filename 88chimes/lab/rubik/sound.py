"""Audio synthesizer for rubik/ ("watch this crystal cube solve itself").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + crisp tactile quartz-cube mechanical click-locks:
- Each of the 8 solving turns triggers a silky crystal slide + rising tactile quartz lock-in chime!
- At T_SOLVED = 8.15 s: blazing E-Major-9th diamond victory chord as the cube breathes into exploded view!
- Rapid playful 8-click marimba re-scramble loop back to frame 0!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Ascending E-Major / Lydian triumph scale for the 8 solving lock-ins!
SOLVE_NOTES = [64, 66, 68, 71, 73, 75, 78, 80]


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


def cube_click(freq=2600.0, dur=0.026):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = np.exp(-t / 0.0045)
    y = (0.65 * np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 1.62 * t)) * env
    return y.astype(np.float32)


def cube_pad(midi, dur=2.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.03)) * np.exp(-t / (0.42 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.35)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_solved = float(d["t_solved"])
    t_mv_start = d["t_mv_start"]
    t_mv_end = d["t_mv_end"]
    t_sc_start = d["t_sc_start"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. All 8 crisp solving turns: soft slide click on start + rising crystal chime lock-in on finish!
    for m in range(8):
        ts = float(t_mv_start[m])
        te = float(t_mv_end[m])
        note = SOLVE_NOTES[m]
        pan = float(0.45 * np.sin(m * 1.4))

        # Turn start tactile mechanical click + marimba prep
        add_wrap(buf, cube_click(1900.0 + 120.0 * m), ts, gain=0.22, pan=pan)
        add_wrap(buf, pitch_shift(mar4, note - 12 - 60)[:int(0.45 * SR)], ts, gain=0.24, pan=pan)

        # Turn 90° lock-in detent click + radiant crystal glockenspiel chime!
        add_wrap(buf, cube_click(2800.0 + 180.0 * m, dur=0.034), te, gain=0.34, pan=-pan * 0.5)
        g = pitch_shift(glock5 if note < 80 else glock6, note - (72 if note < 80 else 84))
        add_wrap(buf, g[:int(1.2 * SR)], te, gain=0.36 + 0.02 * m, pan=-pan * 0.5)

    # 2. T_SOLVED = 8.15 s: SOLVED!! Radiant E-Major-9th crystal exploded-view chord!
    add_wrap(buf, pitch_shift(mar2, 4)[:int(2.1 * SR)], t_solved, gain=0.62, pan=0.0)
    for j, note in enumerate([64, 68, 71, 75, 78, 80, 83, 88]):
        g = pitch_shift(glock5 if note < 82 else glock6, note - (72 if note < 82 else 84))
        add_wrap(buf, g[:int(1.8 * SR)], t_solved + j * 0.022, gain=0.28, pan=(j - 3.5) * 0.20)
    for m_p, amp in [(52, 0.16), (64, 0.13), (68, 0.10), (71, 0.09), (78, 0.07)]:
        add_wrap(buf, cube_pad(m_p, dur=2.2), t_solved, gain=amp, pan=0.0)

    # 3. Rapid playful 8-turn re-scramble clicks & marimba drops (T_SCRAM0 -> T_SCRAM1)
    for m in range(8):
        tc = float(t_sc_start[m])
        note = SOLVE_NOTES[7 - m]
        pan = float(-0.42 * np.sin(m * 1.5))
        add_wrap(buf, cube_click(2500.0 - 90.0 * m), tc, gain=0.24, pan=pan)
        add_wrap(buf, pitch_shift(mar4, note - 60)[:int(0.28 * SR)], tc, gain=0.22, pan=pan)

    # Crisp architectural gallery reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(29, 0.23), (57, 0.16), (97, 0.11), (157, 0.07)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 130) * decay
    mix = buf + wet * 0.42

    mix = np.tanh(mix * 1.40) / np.tanh(1.40)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
