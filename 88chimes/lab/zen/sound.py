"""Audio synthesizer for zen/ — "watch this golden orb rake a zen garden".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + ultra-tranquil Japanese Zen Garden ASMR:
- Silky subtle band-passed crystal-sand raking shimmer breathing continuously as the gold sphere rolls
- Authentic serene Japanese Hirajoshi pentatonic scale (D-Eb-G-A-Bb-D-Eb-G-A) temple bell & koto chimes
- Warm Tibetan singing-bowl bloom when the Zen garden reaches 100% PURE ZEN!
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Authentic Japanese Hirajoshi / Sakura pentatonic scale (tranquil temple garden serenity!)
ZEN_SCALE = [62, 63, 67, 69, 70, 74, 75, 79, 81, 82, 86]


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


def singing_bowl(midi, dur=3.8):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.09)) * np.exp(-t / (0.46 * dur))
    # Subtle hypnotic singing-bowl beat frequency!
    y = (
        0.65 * np.sin(2 * np.pi * freq * t)
        + 0.20 * np.sin(2 * np.pi * (freq * 1.004) * t)
        + 0.15 * np.sin(2 * np.pi * (freq * 2.756) * t) * np.exp(-t / 0.8)
    )
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    t_rake1 = float(d["t_rake1"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    rng = np.random.default_rng(8869)
    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Silky subtle crystalline sand-raking ASMR bed following the orb's circular stereo pan!
    t_all = np.arange(N, dtype=np.float32) / SR
    noise_l = rng.standard_normal(N).astype(np.float32)
    noise_r = rng.standard_normal(N).astype(np.float32)
    # Smooth band-pass sand grain whisper (moving average diff = airy delicate silk!)
    sand_l = np.convolve(np.diff(noise_l, prepend=0.0), np.ones(11, dtype=np.float32) / 11.0, mode="same")
    sand_r = np.convolve(np.diff(noise_r, prepend=0.0), np.ones(11, dtype=np.float32) / 11.0, mode="same")
    rake_env = np.clip((t_all - 0.25) / 0.45, 0.0, 1.0) * np.clip((t_rake1 - t_all) / 0.55, 0.0, 1.0)
    pan_wave = 0.55 * np.sin(2 * np.pi * 6.0 * np.clip((t_all - 0.25) / (t_rake1 - 0.25), 0.0, 1.0))
    buf[:, 0] += sand_l * rake_env * (0.042 * (1.0 - 0.4 * pan_wave))
    buf[:, 1] += sand_r * rake_env * (0.042 * (1.0 + 0.4 * pan_wave))

    # 2. 18 serene Japanese Hirajoshi crystal chimes & warm marimba bamboo drops!
    for k, th in enumerate(hit_t):
        th = float(th)
        m = ZEN_SCALE[(k * 2 + (k // 4)) % len(ZEN_SCALE)]
        pan = 0.52 * np.sin(k * 1.15)
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(1.8 * SR)], th, gain=0.28, pan=pan)
        if k % 2 == 0:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.85 * SR)], th, gain=0.22, pan=-pan * 0.5)

    # 3. Warm Kyoto temple singing-bowl drones + 100% PURE ZEN golden gong bloom!
    for tb, bm in [(0.25, 50), (3.20, 43), (6.10, 45), (t_rake1, 50)]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], tb, gain=0.38, pan=0.0)
        add_wrap(buf, singing_bowl(bm + 12, dur=3.5), tb, gain=0.22, pan=0.0)

    # Full 100% PURE ZEN sacred temple chord bloom at t_rake1!
    for j, m in enumerate([62, 69, 74, 79, 81, 86]):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(2.5 * SR)], t_rake1 + j * 0.065, gain=0.24, pan=-0.48 + 0.19 * j)
        add_wrap(buf, singing_bowl(m, dur=3.0), t_rake1 + j * 0.04, gain=0.11, pan=-0.35 + 0.14 * j)

    # Tranquil Kyoto wooden-temple courtyard reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(43, 0.27), (89, 0.20), (149, 0.14), (229, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 195) * decay
    mix = buf + wet * 0.54

    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
