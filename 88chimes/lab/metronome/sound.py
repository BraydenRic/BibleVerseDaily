"""Audio synthesizer for metronome/ — "32 metronomes on a moving board · wait for sync".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

The unmistakable auditory magic of the viral 32-metronome sync video, upgraded to luxury crystal chimes:
- 0.0 -> 2.5s: Chaotic scattered crystalline clockwork chatter (32 independent stereo clicks!)
- 2.5 -> 7.8s: Clicks gradually coalesce into a hypnotic pulsing groove as holdouts snap in!
- 7.8 -> 10.15s: 100% LOCKED SYNC — razor-crisp unified golden chime chord pulse on every synchronized beat!
- 10.15 -> 12.0s: Graceful seamless shimmer returning cleanly to frame 0!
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


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    ev_t = d["ev_t"]
    ev_m = d["ev_m"]
    ev_s = d["ev_s"]
    grid_xy = d["grid_xy"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Crisp tactile short clockwork marimba wood-tick + bright harmonic crystal ping!
    # 8 columns tuned across a lush C-major9 / D-major pentatonic harmonic palette so 32 simultaneous hits = EUPHORIA!
    COL_MIDI = [62, 66, 69, 73, 74, 78, 81, 86]  # D major 9 spanning 2 octaves!

    # Pre-build crisp woody-crystal escapement tick samples for each of the 8 columns
    tick_wood = []
    tick_bell = []
    for c_idx, m in enumerate(COL_MIDI):
        w = pitch_shift(mar4, (m - 12) - 60)[:int(0.085 * SR)]
        w = w * np.exp(-np.arange(len(w)) / (0.022 * SR)).astype(np.float32)
        b = pitch_shift(glock5, m - 72)[:int(0.45 * SR)]
        tick_wood.append(w)
        tick_bell.append(b)

    # Add every single metronome escapement tick!
    for i in range(len(ev_t)):
        t = float(ev_t[i])
        m_i = int(ev_m[i])
        s_val = float(ev_s[i])
        col_i = m_i % 8
        pan = float(np.clip(grid_xy[m_i, 0] / 2.2, -0.78, 0.78))

        # Scale individual gain down slightly as all 32 stack simultaneously so climax is punchy & crystal-clear!
        stack_norm = 1.0 / (1.0 + 3.2 * (s_val ** 2))
        add_wrap(buf, tick_wood[col_i], t, gain=0.14 * stack_norm, pan=pan)
        # Crystal harmonic sparkle blooms brightly as sync rises!
        if (m_i % 2 == 0) or s_val > 0.72:
            add_wrap(buf, tick_bell[col_i], t, gain=(0.045 + 0.085 * (s_val ** 1.8)) * stack_norm, pan=pan)

    # Add resonant grand bass pulse & shimmering chord right on the 100% LOCKED SYNC beats [7.80 .. 10.15s]!
    # Synchronized zero-crossings occur at t = k / 3.0s (exact 180 ticks/min = 3 ticks/sec!)
    SYNC_CHORDS = [
        (7.667, 50, [74, 78, 81, 86]),
        (8.000, 45, [73, 76, 81, 85]),
        (8.333, 50, [74, 78, 81, 86]),
        (8.667, 45, [73, 76, 81, 85]),
        (9.000, 50, [74, 78, 81, 86]),
        (9.333, 45, [73, 76, 81, 85]),
        (9.667, 50, [74, 78, 81, 86]),
        (10.000, 38, [74, 78, 81, 86]),
    ]
    for tb, bm, chord in SYNC_CHORDS:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(0.65 * SR)], tb, gain=0.36, pan=0.0)
        for j, cm in enumerate(chord):
            g = pitch_shift(glock5, cm - 72)
            add_wrap(buf, g[:int(0.80 * SR)], tb, gain=0.11, pan=-0.45 + 0.30 * j)

    # Clean acoustic studio room ambience (tight so ticks stay razor-crisp!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(23, 0.20), (51, 0.14), (89, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 110) * decay
    mix = buf + wet * 0.35

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
