"""Audio synthesizer for rain/ — "listen to crystal raindrops on a gold pond" (Infinite Sleep ASMR Loop).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Every single crystal raindrop impact triggers a delicate pentatonic water-bell chime panned to its
exact pond X coordinate, floating over a silky warm Db-major-9 midnight rain shimmer (0.000000 wrap seam)!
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


def pond_pad(midi, dur=4.0):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = np.sin(np.pi * t / dur) ** 1.4
    y = 0.85 * np.sin(2 * np.pi * freq * t) + 0.15 * np.sin(2 * np.pi * freq * 2.0 * t)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_hit = d["t_hit"]
    hit_x = d["hit_x"]
    is_gold = d["is_gold"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Serene Db Major Pentatonic raindrop chime scale (never a harsh note, pure liquid calm!)
    # Db4(61), Eb4(63), F4(65), Ab4(68), Bb4(70), Db5(73), Eb5(75), F5(77), Ab5(80), Bb5(82), Db6(85), Eb6(87)
    SCALE = [61, 63, 65, 68, 70, 73, 75, 77, 80, 82, 85, 87]
    rng = np.random.default_rng(9602)

    # 1. Gentle continuous soft rain-mist ambience (gentle filtered pink-ish whisper, seamless loop!)
    noise = rng.standard_normal((N, 2)).astype(np.float32)
    # Smooth soft low-pass rain shimmer via circular moving average
    k_win = 14
    mist = np.zeros_like(noise)
    for shift in range(k_win):
        mist += np.roll(noise, shift, axis=0) / k_win
    buf += mist * 0.012

    # 2. 4 slow nocturnal harmonic swells (Dbmaj9 -> Bbm9 -> Gbmaj9 -> Ab6/9 -> seamless!)
    for t0, bm, pad_notes in [
        (0.0, 37, [49, 56, 61, 65]),
        (3.0, 46, [53, 58, 61, 65]),
        (6.0, 42, [54, 58, 61, 65]),
        (9.0, 44, [56, 60, 63, 68]),
    ]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.6 * SR)], t0 + 0.1, gain=0.22, pan=0.0)
        for j, pm in enumerate(pad_notes):
            add_wrap(buf, pond_pad(pm, dur=4.2), t0, gain=0.042, pan=-0.3 + 0.2 * j)

    # 3. Every single one of the 64 crystal raindrops chimes softly right on mirror impact!
    for i in range(len(t_hit)):
        t = float(t_hit[i])
        pan = float(np.clip(hit_x[i] / 2.3, -0.78, 0.78))
        # Gold drops play warm mid-range chimes; cyan drops play airy high droplets!
        if is_gold[i] > 0.5:
            m = SCALE[int(rng.integers(2, 9))]
            mc = pitch_shift(mar4, (m - 12 if m >= 72 else m) - 60)
            add_wrap(buf, mc[:int(0.85 * SR)], t, gain=0.16, pan=pan * 0.7)
            g = pitch_shift(glock5, m - 72)
            add_wrap(buf, g[:int(1.6 * SR)], t, gain=0.14, pan=pan)
        else:
            m = SCALE[int(rng.integers(6, len(SCALE)))]
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            add_wrap(buf, g[:int(1.7 * SR)], t, gain=0.13, pan=pan)

    # Dreamy midnight water-temple reverb (exact seamless wrap!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(53, 0.30), (113, 0.23), (193, 0.17), (307, 0.12)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 230) * decay
    mix = buf + wet * 0.62

    mix = np.tanh(mix * 1.12) / np.tanh(1.12)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.82 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
