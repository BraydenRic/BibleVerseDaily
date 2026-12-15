"""Audio synthesizer for valkyries/ — Wagner Ride of the Valkyries (1856, Public Domain).

Real CC0 VSCO2 Glockenspiel + Marimba + heroic warm French-horn brass harmonic layer!

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>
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


def horn_note(midi, dur=0.75):
    """Warm heroic French-horn harmonic swell (brass-like fundamental + 2nd/3rd/4th partials)."""
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    att = 1.0 - np.exp(-t / 0.045)
    rel = np.exp(-np.maximum(0.0, t - dur * 0.55) / (dur * 0.25))
    y = (
        0.58 * np.sin(2 * np.pi * freq * t)
        + 0.28 * np.sin(2 * np.pi * freq * 2.0 * t) * (1.0 - np.exp(-t / 0.07))
        + 0.14 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.55)
        + 0.06 * np.sin(2 * np.pi * freq * 4.0 * t) * np.exp(-t / 0.30)
    )
    return (y * att * rel).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    ev_t = d["ev_t"]
    ev_midi = d["ev_midi"]
    ev_vel = d["ev_vel"]
    ev_spear = d["ev_spear"]
    t_reveal = float(d["t_reveal"])
    t_hold_end = float(d["t_hold_end"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Driving Wagnerian galloping B-minor ostinato pulse (soft rhythmic undercurrent 0.35 -> 8.15s)
    beat_dt = 0.22
    t_b = 0.35
    b_idx = 0
    OST_NOTES = [47, 54, 59, 54]  # B2, F#3, B3, F#3
    while t_b < t_reveal - 0.10:
        m = OST_NOTES[b_idx % 4]
        mc = pitch_shift(mar2, m - 36)
        acc = 0.22 if (b_idx % 3 == 0) else 0.13
        add_wrap(buf, mc[:int(0.45 * SR)], t_b, gain=acc, pan=-0.22 if (b_idx % 2 == 0) else 0.22)
        t_b += beat_dt
        b_idx += 1

    # 2. Heroic Ride of the Valkyries melody — Glockenspiel chime + Marimba punch + Brass Horn!
    for k in range(len(ev_t)):
        tk = float(ev_t[k])
        m = int(ev_midi[k])
        v = float(ev_vel[k])
        pan = -0.52 if ev_spear[k] < 12 else 0.52
        next_t = float(ev_t[k + 1]) if k + 1 < len(ev_t) else t_reveal + 1.8
        ndur = min(1.45, max(0.32, next_t - tk + 0.18))

        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g[:int(1.6 * SR)], tk, gain=0.28 * v, pan=pan)
        mc = pitch_shift(mar4, (m - 12) - 60)
        add_wrap(buf, mc[:int(0.95 * SR)], tk, gain=0.22 * v, pan=pan * 0.55)
        add_wrap(buf, horn_note(m - 12, dur=ndur), tk, gain=0.145 * v, pan=pan * 0.45)

    # 3. GRAND VALKYRIE B-MINOR REVEAL CHORD at t_reveal (8.18s)!
    mb_f = pitch_shift(mar2, 35 - 36)  # deep B1 thunder
    add_wrap(buf, mb_f[:int(2.6 * SR)], t_reveal, gain=0.52, pan=0.0)
    for j, m in enumerate([59, 62, 66, 71, 74, 78, 83]):
        pan = -0.60 + 0.20 * j
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g[:int(2.3 * SR)], t_reveal + j * 0.032, gain=0.22, pan=pan)
        if m <= 78:
            add_wrap(buf, horn_note(m - 12, dur=2.2), t_reveal, gain=0.088, pan=pan * 0.6)

    # 4. Crisp heroic fade-return tail [10.35 -> 11.75s]
    for j, m in enumerate([78, 74, 71, 66]):
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(0.95 * SR)], t_hold_end + j * 0.26, gain=0.14 * (1.0 - 0.15 * j), pan=0.36 - 0.24 * j)

    # Storm Hall Reverb
    wet = np.zeros_like(buf)
    for d_ms, decay in [(42, 0.28), (91, 0.21), (158, 0.15), (248, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 185) * decay
    mix = buf + wet * 0.52

    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.86 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
