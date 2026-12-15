"""Audio synthesizer for dice/ — "1 in 46,656 · watch 6 dice roll all 6s".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Marimba + Glockenspiel + crisp casino-crystal dice tumble ASMR:
- Tactile wooden-crystal clatter snaps during every airborne tumble & 2nd bounce
- Escalating triumphant golden bell chime every time another 6 locks in (1/6 -> 2/6 -> ... -> 5/6!)
- Suspenseful drumroll shimmer on Roll 6 -> glorious 6/6 ALL SIXES JACKPOT fanfare chord!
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


def crystal_clack(rng, pitch_hz=2600.0):
    """Ultra-crisp luxury glass/ivory casino die clack transient!"""
    n = int(0.055 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    click = np.sin(2 * np.pi * pitch_hz * t) * np.exp(-t / 0.008)
    click += 0.5 * np.sin(2 * np.pi * (pitch_hz * 1.62) * t) * np.exp(-t / 0.005)
    body = np.sin(2 * np.pi * 240.0 * t) * np.exp(-t / 0.012) * 0.45
    return (click * 0.65 + body).astype(np.float32)


def chime_pad(midi, dur=2.6):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.03)) * np.exp(-t / (0.45 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.5)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    roll_t0 = d["roll_t0"]
    roll_t1 = d["roll_t1"]
    t_reset0 = float(d["t_reset0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    rng = np.random.default_rng(8868)
    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Ascending triumphant major lock-in chime pitches for 1/6 .. 6/6!
    LOCK_MIDIS = [72, 74, 76, 79, 81, 84]  # C5 -> D5 -> E5 -> G5 -> A5 -> C6!!

    for ri, (t0, t1) in enumerate(zip(roll_t0, roll_t1)):
        t0, t1 = float(t0), float(t1)
        n_active = 6 - ri
        # 1. Tactile dice toss & multi-bounce clack ASMR!
        t_b1 = t0 + 0.72 * (t1 - t0)
        for k in range(n_active):
            pan = -0.55 + 0.22 * k
            # Soft air-toss flick
            mc = pitch_shift(mar4, (64 + k * 2 + ri) - 60)
            add_wrap(buf, mc[:int(0.18 * SR)], t0 + k * 0.018, gain=0.14, pan=pan)
            # First crisp landing clack
            add_wrap(buf, crystal_clack(rng, 2200.0 + k * 210.0), t_b1 + k * 0.014, gain=0.32, pan=pan)
            # Second settle clack right at t1
            add_wrap(buf, crystal_clack(rng, 2600.0 + k * 190.0), t1 - 0.03 + k * 0.010, gain=0.22, pan=pan)

        # Extra dramatic suspense ticking during Roll 6 slow-mo spin!
        if ri == 5:
            for s in range(8):
                ts = t0 + 0.15 + s * 0.14
                g_t = pitch_shift(glock6, (84 + (s % 2) * 2) - 84)
                add_wrap(buf, g_t[:int(0.22 * SR)], ts, gain=0.10 + 0.015 * s, pan=0.35)

        # 2. Triumphant Golden Lock-In Chime when each 6 locks!!
        m_lock = LOCK_MIDIS[ri]
        pan_l = -0.45 + 0.18 * ri
        g = pitch_shift(glock5 if m_lock < 84 else glock6, m_lock - (72 if m_lock < 84 else 84))
        add_wrap(buf, g[:int(1.6 * SR)], t1, gain=0.46, pan=pan_l)
        mb = pitch_shift(mar2, (m_lock - 24) - 36)
        add_wrap(buf, mb[:int(1.2 * SR)], t1, gain=0.34, pan=0.0)

    # 3. 6/6 ALL SIXES JACKPOT FANFARE at t = 8.70s!!
    t_jp = float(roll_t1[5])
    JACKPOT = [60, 64, 67, 72, 76, 79, 84, 88, 91, 96]
    for j, m in enumerate(JACKPOT):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(2.2 * SR)], t_jp + j * 0.038, gain=0.26, pan=-0.65 + 0.14 * j)
        if m >= 60 and m <= 84:
            add_wrap(buf, chime_pad(m, dur=2.2), t_jp + j * 0.025, gain=0.12, pan=-0.45 + 0.11 * j)

    # 4. Crisp playful reset clatter back to frame 0
    for k in range(6):
        add_wrap(buf, crystal_clack(rng, 2400.0 + k * 150.0), t_reset0 + 0.78 + k * 0.028, gain=0.20, pan=-0.45 + 0.18 * k)

    # Luxury velvet-marble game room acoustics (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(33, 0.24), (69, 0.17), (117, 0.12), (183, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 150) * decay
    mix = buf + wet * 0.44

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
