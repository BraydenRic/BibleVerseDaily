"""Does it really play the tune? ~/rifeenv/bin/python check_notes.py <m.npz> <sound.wav>"""
import sys

import librosa
import numpy as np

y, sr = librosa.load(sys.argv[2], sr=24000)
m = np.load(sys.argv[1])
f0, _, _ = librosa.pyin(y, fmin=200, fmax=500, sr=sr, frame_length=2048, hop_length=400)
bad = 0
ends = np.r_[m["starts"][1:], m["starts"][-1] + 0.6]
for a, b, f in zip(m["starts"], ends, m["freqs"]):
    i = int((a + b) / 2 * 60)                         # the middle of the note, clear of its neighbours
    g = np.nanmedian(f0[i - 1:i + 2])
    ok = g == g and abs(12 * np.log2(g / f)) < 0.5
    bad += not ok
    print(librosa.hz_to_note(g) if g == g else "?", end=" ")
print("| wrong:", bad, "of", len(m["starts"]))
