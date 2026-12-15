"""Audio synthesizer for gears/ ("10 gears · wait for the vault to unlock").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + tactile horological brass ratchet ticks:
- Accelerating Swiss clockwork escapement ticks rising smoothly in tempo
- Crisp rising harmonic lock-in chime + metallic brass latch click on every gear engagement (1/10 -> 10/10)
- Heavy golden bolt release + blazing D-Major-9th diamond vault chord at T_UNLOCK!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Ascending triumphant Lydian engagement notes for Gears 1..10!
ENG_NOTES = [62, 64, 66, 69, 71, 74, 76, 78, 81, 86]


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


def brass_tick(freq=2400.0, dur=0.032):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = np.exp(-t / 0.0055)
    y = (0.65 * np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 1.73 * t)) * env
    return y.astype(np.float32)


def vault_pad(freq, dur=2.2):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.025)) * np.exp(-t / (0.42 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.35)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_unlock = float(d["t_unlock"])
    t_close0 = float(d["t_close0"])
    t_eng = d["t_eng"]
    gx = d["gx"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Accelerating precision Swiss clockwork ticks (0.08s -> t_unlock)
    t = 0.08
    k = 0
    while t < t_unlock - 0.04:
        u = t / t_unlock
        dt = 0.22 * ((1.0 - 0.72 * u) ** 1.25)
        add_wrap(buf, brass_tick(2100.0 + 700.0 * u), t, gain=0.14 + 0.06 * u, pan=float(0.32 * np.sin(k * 1.1)))
        if k % 2 == 0:
            m = ENG_NOTES[min(int(u * 8), 8)] - 12
            mt = pitch_shift(mar4, m - 60)
            add_wrap(buf, mt[:int(0.24 * SR)], t, gain=0.14, pan=float(-0.28 * np.sin(k * 1.1)))
        t += max(0.042, dt)
        k += 1

    # 2. All 10 gear engagement lock-ins! Crisp brass clunk + soaring crystal chime rising 1..10!
    for i in range(len(t_eng)):
        te = float(t_eng[i])
        m = ENG_NOTES[i]
        pan = float(np.clip(float(gx[i]) / 1.8, -0.72, 0.72))
        add_wrap(buf, brass_tick(1450.0 + 140.0 * i, dur=0.055), te, gain=0.34, pan=pan)
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g[:int(1.05 * SR)], te, gain=0.36 + 0.02 * i, pan=pan)
        mb = pitch_shift(mar4, m - 12 - 60)
        add_wrap(buf, mb[:int(0.65 * SR)], te, gain=0.26, pan=pan * 0.6)

    # 3. T_UNLOCK: VAULT UNLOCKED!! Deep heavy bolt drop + shimmering D-Major-9th diamond fanfare!
    add_wrap(buf, pitch_shift(mar2, 2)[:int(1.9 * SR)], t_unlock, gain=0.62, pan=0.0)
    add_wrap(buf, brass_tick(980.0, dur=0.08), t_unlock, gain=0.45, pan=0.0)
    for j, m in enumerate([62, 66, 69, 73, 76, 78, 81, 86, 90]):
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g[:int(1.7 * SR)], t_unlock + j * 0.022, gain=0.30, pan=(j - 4.0) * 0.20)
    for freq, amp in [(146.83, 0.16), (293.66, 0.14), (369.99, 0.11), (440.00, 0.10), (554.37, 0.08)]:
        add_wrap(buf, vault_pad(freq, dur=2.2), t_unlock, gain=amp, pan=0.0)

    # 4. Smooth vault iris close mechanical glide (t_close0 -> dur - 0.15)
    for k, m in enumerate([78, 74, 71, 69, 66, 62]):
        tc = t_close0 + k * 0.21
        add_wrap(buf, brass_tick(1600.0 - 110.0 * k), tc, gain=0.18, pan=(2.5 - k) * 0.18)
        mc = pitch_shift(mar4, m - 60)
        add_wrap(buf, mc[:int(0.45 * SR)], tc, gain=0.22, pan=(2.5 - k) * 0.18)

    # Metallic gallery vault reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(29, 0.24), (57, 0.17), (97, 0.12), (157, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 130) * decay
    mix = buf + wet * 0.44

    mix = np.tanh(mix * 1.45) / np.tanh(1.45)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
