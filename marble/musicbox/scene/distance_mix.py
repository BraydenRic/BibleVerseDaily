"""Distance-driven music-box audio: loud and clear only when the camera is close.

User (2026-12-13, on the rough preview): "the loudness of the song needs to change
more based on our distance from it … more muffled at the start and then grow
louder." So the soundtrack follows the camera, frame by frame (listener.csv from
export_listener.py: camera-to-mechanism distance and lid openness):

- level: -16 dB per decade of distance from the inside shot (0.095 m), plus
  -5 dB while the lid is shut (closed wood box);
- muffling: a low-pass whose cutoff rises with the lid (450 Hz shut) and with
  closeness (1.2 kHz at 1.1 m → 9 kHz at 0.12 m, log scale), fully open inside.
  Done as a per-sample crossfade between pre-filtered copies (Butterworth,
  zero-phase), so the cutoff glides without clicks.

    ~/rifeenv/bin/python distance_mix.py <music.wav|mp3> <listener.csv> <out.wav>
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

INSIDE_M = 0.095
DB_PER_DECADE = 16.0
LID_SHUT_DB = 5.0
SHUT_CUTOFF = 450.0
FAR_CUTOFF, NEAR_CUTOFF = 1200.0, 9000.0
FAR_M, NEAR_M = 1.1, 0.12
BANDS = [350, 500, 700, 1000, 1400, 2000, 2800, 4000, 5600, 8000, 11000, 24000]   # 24000 = unfiltered


def load_audio(path: str, sr: int = 48000) -> np.ndarray:
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "in.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ar", str(sr), "-ac", "2", str(wav)], check=True)
        y, _ = sf.read(wav, always_2d=True)
    return y.T.astype(np.float64)


def main() -> None:
    src, csv, out = sys.argv[1:4]
    sr = 48000
    y = load_audio(src, sr)
    table = np.loadtxt(csv, delimiter=",", skiprows=1)
    t_frames, dist, lid = table[:, 0], table[:, 1], table[:, 2]
    n = min(y.shape[1], int((t_frames[-1] + 1 / 60) * sr))
    y = y[:, :n]
    t = np.arange(n) / sr
    d = np.interp(t, t_frames, dist)
    lid_open = np.interp(t, t_frames, lid)

    gain_db = -DB_PER_DECADE * np.log10(np.maximum(d, INSIDE_M) / INSIDE_M) - LID_SHUT_DB * (1 - lid_open)
    closeness = np.clip(np.log(FAR_M / np.maximum(d, NEAR_M)) / np.log(FAR_M / NEAR_M), 0, 1)
    open_cut = np.exp(np.log(FAR_CUTOFF) + closeness * (np.log(NEAR_CUTOFF) - np.log(FAR_CUTOFF)))
    open_cut = np.where(d <= NEAR_M, 24000.0, open_cut)                       # inside the box: no muffling
    cutoff = np.exp(np.log(SHUT_CUTOFF) + lid_open * (np.log(open_cut) - np.log(SHUT_CUTOFF)))

    copies = []
    for f in BANDS:
        if f >= 24000:
            copies.append(y)
        else:
            sos = butter(4, f, btype="low", fs=sr, output="sos")
            copies.append(sosfiltfilt(sos, y, axis=1))
    log_bands = np.log(BANDS)
    pos = np.interp(np.log(cutoff), log_bands, np.arange(len(BANDS)))
    lo = np.floor(pos).astype(int)
    hi = np.minimum(lo + 1, len(BANDS) - 1)
    w = pos - lo
    stack = np.stack(copies)                                                  # bands x 2 x n
    idx = np.arange(n)
    mixed = stack[lo, :, idx].T * (1 - w) + stack[hi, :, idx].T * w
    mixed *= 10 ** (gain_db / 20)
    fade = int(1.6 * sr)                                                      # gentle end
    mixed[:, -fade:] *= np.linspace(1, 0, fade)
    mixed /= max(1.0, np.abs(mixed).max() / 0.89)
    sf.write(out, mixed.T, sr, subtype="PCM_24")
    for sec in (0, 2, 4, 6, 8, 9, 10, 15, 20):
        k = min(n - 1, int(sec * sr))
        print(f"t={sec:>4}s distance {d[k]:.2f} m  level {gain_db[k]:6.1f} dB  cutoff {cutoff[k]:7.0f} Hz")


if __name__ == "__main__":
    main()
