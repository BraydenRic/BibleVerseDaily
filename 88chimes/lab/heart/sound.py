"""Audio synthesizer for heart/ ("send this to your favorite person") — Romantic F-Major-9th Duet!

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Warm stereo duet using real CC0 VSCO2 Glockenspiel + Marimba + velvety harp resonance:
- Phase 1 (0–3.5s): poignant alternating left/right call-and-response (Dm9 -> Bbmaj7)
- Phase 2–3 (4.25–8.15s): soaring intertwined ascending arpeggio weaving the heart upward!
- Phase 4 (8.15s): lush radiant F-Major-9th golden-rose resolution bloom + gentle double heartbeat!
- Seamless circular cathedral reverb for an infinite loop!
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


def warm_harp(freq, dur=2.4):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.006)) * np.exp(-t / (0.38 * dur))
    y = (0.76 * np.sin(2 * np.pi * freq * t)
         + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.25)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.12))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_draw0 = float(d["t_draw0"])
    t_meet = float(d["t_meet"])
    t_unfurl = float(d["t_unfurl"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    def note(t, m, gain=0.28, pan=0.0, warm=True):
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g, t, gain=gain * 0.72, pan=pan)
        add_wrap(buf, warm_harp(f, 2.0), t, gain=gain * 0.78, pan=pan * 0.55)
        if warm:
            add_wrap(buf, pitch_shift(mar4, (m - 12) - 60), t, gain=gain * 0.45, pan=-pan * 0.35)

    # Phase 1 (0.15 -> 3.65 s): Tender alternating stereo duet (Rose left <-> Gold right)
    duet_p1 = [
        (0.15, 69, -0.58), (0.60, 72, +0.58), (1.05, 74, -0.52), (1.50, 76, +0.52),
        (1.95, 72, -0.45), (2.40, 74, +0.45), (2.85, 76, -0.38), (3.30, 79, +0.38),
    ]
    for t, m, p in duet_p1:
        note(t, m, gain=0.25, pan=p)
    # Deep tender bass roots under Phase 1 (Dm -> Bb)
    add_wrap(buf, pitch_shift(mar2, 50 - 36), 0.15, gain=0.30, pan=-0.15)
    add_wrap(buf, warm_harp(440 * 2 ** ((50 - 69) / 12), 2.8), 0.15, gain=0.20, pan=0.0)
    add_wrap(buf, pitch_shift(mar2, 46 - 36), 1.95, gain=0.30, pan=+0.15)
    add_wrap(buf, warm_harp(440 * 2 ** ((46 - 69) / 12), 2.8), 1.95, gain=0.20, pan=0.0)

    # Phase 2 -> 3 (t_draw0 -> t_meet): Twin ascending heart weave (16 sparkling paired notes climbing!)
    weave_l = [65, 69, 72, 74, 72, 74, 77, 79, 74, 77, 81, 84, 77, 81, 84, 86]
    weave_r = [69, 72, 76, 77, 76, 77, 81, 84, 77, 81, 84, 86, 81, 84, 88, 89]
    n_w = len(weave_l)
    for k in range(n_w):
        tk = t_draw0 + (k / n_w) * (t_meet - t_draw0 - 0.12)
        pan_w = 0.52 * (1.0 - 0.72 * (k / n_w))   # stereo converges toward center kiss!
        g_w = 0.22 + 0.12 * (k / n_w)
        note(tk, weave_l[k], gain=g_w, pan=-pan_w)
        note(tk + 0.045, weave_r[k], gain=g_w, pan=+pan_w)
        if k in (0, 4, 8, 12):
            bm = [41, 43, 46, 48][k // 4]   # F2 -> G2 -> Bb2 -> C3 soaring lift!
            add_wrap(buf, pitch_shift(mar2, bm - 36), tk, gain=0.34, pan=0.0)
            add_wrap(buf, warm_harp(440 * 2 ** ((bm - 69) / 12), 2.2), tk, gain=0.22, pan=0.0)

    # Phase 4 (t_meet = 8.15 s): RADIANT F-MAJOR-9TH GOLDEN-ROSE KISS BLOOM!
    bloom_notes = [53, 60, 65, 69, 72, 76, 79, 81, 84, 88, 89]
    for j, bm in enumerate(bloom_notes):
        tj = t_meet + j * 0.032
        pan_j = -0.45 + 0.90 * (j / (len(bloom_notes) - 1))
        note(tj, bm, gain=0.30 if bm >= 69 else 0.24, pan=pan_j, warm=(bm < 76))
    # Deep radiant F2 + C3 bass warmth at the kiss + tender second heartbeat echo at +0.95s
    for bt_off, bg in [(0.0, 0.44), (0.95, 0.28)]:
        add_wrap(buf, pitch_shift(mar2, 41 - 36), t_meet + bt_off, gain=bg, pan=-0.12)
        add_wrap(buf, pitch_shift(mar2, 48 - 36), t_meet + bt_off + 0.02, gain=bg * 0.85, pan=+0.12)
        add_wrap(buf, warm_harp(440 * 2 ** ((41 - 69) / 12), 3.0), t_meet + bt_off, gain=bg * 0.65, pan=0.0)

    # Phase 5 (t_unfurl = 10.35 s): Silky descending stardust glissando leading gracefully back to Dm9 at t=0!
    unfurl_notes = [84, 81, 79, 76, 74, 72]
    for k, um in enumerate(unfurl_notes):
        tk = t_unfurl + k * 0.21
        note(tk, um, gain=0.18 * (1.0 - 0.08 * k), pan=(-1 if k % 2 == 0 else 1) * (0.20 + 0.06 * k), warm=False)

    # Silky circular romantic hall reverb -> 0.0000 loop seam!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(37, 0.24), (67, 0.18), (103, 0.13), (149, 0.09)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.15)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.82 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
