"""Audio synthesizer for waterfall/ — "watch 500 crystal drops cascade in slow motion".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Silky continuous crystalline fountain cascade in serene Eb-major pentatonic (infinite 12.00s seamless loop)!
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


def flow_pad(midi, dur=4.0):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = np.sin(np.pi * t / dur) ** 1.3
    y = 0.82 * np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Serene Eb Major Pentatonic descending waterfall ripples (exact 3 x 4.00s cycle!)
    SCALE = [63, 65, 67, 70, 72, 75, 77, 79, 82, 84, 87, 89]
    rng = np.random.default_rng(9802)

    # Gentle soft rushing brook mist layer (wrap-seamless)
    noise = rng.standard_normal((N, 2)).astype(np.float32)
    mist = np.zeros_like(noise)
    for sh in range(18):
        mist += np.roll(noise, sh, axis=0) / 18.0
    buf += mist * 0.014

    # 3 graceful 4.00s harmonic swells matching the 4.00s drop cascade cycle!
    for cyc, (bm, pad_m) in enumerate([
        (39, [51, 58, 63, 67]),  # Ebmaj9
        (44, [51, 56, 60, 65]),  # Abmaj9
        (46, [53, 58, 62, 67]),  # Bb6/9 -> resolves seamlessly to Eb!
    ]):
        t0 = cyc * 4.0
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.8 * SR)], t0 + 0.05, gain=0.26, pan=0.0)
        for j, pm in enumerate(pad_m):
            add_wrap(buf, flow_pad(pm, dur=4.2), t0, gain=0.050, pan=-0.35 + 0.23 * j)

    # 120 descending crystalline water-drop cascades shimmering cleanly from Tier 1 (high) -> Tier 5 (warm low)!
    for k in range(120):
        tk = (k / 120.0) * dur
        # 5-tier descending arpeggio wave!
        tier = k % 5
        idx_s = min(len(SCALE) - 1, max(0, (len(SCALE) - 1) - tier * 2 - int(rng.integers(0, 2))))
        m = SCALE[idx_s]
        pan = float(rng.uniform(-0.72, 0.72))
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.2 * SR)], tk, gain=0.115, pan=pan)
        if tier >= 3:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.7 * SR)], tk, gain=0.13, pan=pan * 0.7)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(47, 0.29), (101, 0.22), (173, 0.16), (271, 0.11)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 205) * decay
    mix = buf + wet * 0.60

    mix = np.tanh(mix * 1.14) / np.tanh(1.14)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
