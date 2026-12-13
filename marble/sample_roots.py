"""Measure the real pitch of every sample in a folder (pYIN) and write roots.json
{file: midi_note}. Why: sample-library file names are often an octave off (every
VSCO 2 CE file sounds an octave above its name), so never trust names.
    ~/rifeenv/bin/python marble/sample_roots.py <folder>
"""
import json
import sys
from pathlib import Path

import librosa
import numpy as np

folder = Path(sys.argv[1])
roots = {}
for f in sorted(folder.glob("*")):
    if f.suffix.lower() not in (".wav", ".flac", ".aif", ".aiff"):
        continue
    y, sr = librosa.load(f, sr=44100, mono=True, duration=1.2)
    onset = int(np.argmax(np.abs(y) > 0.1 * np.abs(y).max()))
    seg = y[onset + int(0.04 * sr): onset + int(0.6 * sr)]
    f0, _, _ = librosa.pyin(seg, fmin=50, fmax=4000, sr=sr, frame_length=4096)
    f0 = f0[~np.isnan(f0)]
    if len(f0) < 5:
        print("no pitch", f.name)
        continue
    midi = float(librosa.hz_to_midi(np.median(f0)))
    roots[f.name] = round(midi, 2)
    print(f"{f.name:55s} {librosa.midi_to_note(round(midi))}  ({midi:.2f})")
json.dump(roots, open(folder / "roots.json", "w"), indent=1)
print(len(roots), "samples ->", folder / "roots.json")
