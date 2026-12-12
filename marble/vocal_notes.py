"""Find every sung note (start, length, pitch) and its lyric in a vocal stem.

Why: the user wants the REAL song with real vocals and the marble hitting the
singer's notes, with the words on screen (2026-12-12). Pipeline: Demucs splits
the vocal stem off the song clip; librosa pYIN tracks the pitch; a note starts
where the voice comes in or jumps to a new pitch (and at strong onsets on the
same pitch, i.e. repeated syllables); Whisper word timestamps on the clean
stem give the words, and each word's notes get its syllables.

    ~/rifeenv/bin/python marble/vocal_notes.py <vocals.wav> <out.json>
"""
import json
import re
import sys

import librosa
import numpy as np
import whisper

src, out = sys.argv[1], sys.argv[2]
y, sr = librosa.load(src, sr=22050, mono=True)
HOP = 256
f0, voiced, prob = librosa.pyin(y, fmin=librosa.note_to_hz("C3"), fmax=librosa.note_to_hz("C6"),
                                sr=sr, hop_length=HOP)
times = librosa.times_like(f0, sr=sr, hop_length=HOP)
midi = np.where(voiced, librosa.hz_to_midi(np.nan_to_num(f0, nan=1.0)), np.nan)
onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=HOP)
onsets = set(librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, hop_length=HOP, backtrack=True,
                                        delta=0.25).tolist())

notes = []
cur = None
for i, m in enumerate(midi):
    if np.isnan(m):
        if cur and i - cur["end"] > 3:                    # ~35 ms of silence ends a note
            notes.append(cur)
            cur = None
        continue
    if cur is None:
        cur = {"start": i, "end": i, "pitches": [m]}
        continue
    med = float(np.median(cur["pitches"][-6:]))
    jumped = abs(m - med) > 0.8 and i - cur["start"] > 4           # new pitch
    struck = i in onsets and i - cur["start"] > 8                  # repeated note, new syllable
    if jumped or struck:
        notes.append(cur)
        cur = {"start": i, "end": i, "pitches": [m]}
    else:
        cur["end"] = i
        cur["pitches"].append(m)
if cur:
    notes.append(cur)
MIN_LEN = 0.07
notes = [{"t": round(float(times[n["start"]]), 3),
          "dur": round(float(times[n["end"]] - times[n["start"]]), 3),
          "midi": round(float(np.median(n["pitches"])), 1)}
         for n in notes if times[n["end"]] - times[n["start"]] >= MIN_LEN]

# words from Whisper on the clean stem
model = whisper.load_model("medium")
res = model.transcribe(src, language="en", word_timestamps=True)
words = [{"w": w["word"].strip(), "t0": round(w["start"], 3), "t1": round(w["end"], 3)}
         for seg in res["segments"] for w in seg["words"]]


def syllables(word):
    """Rough English syllable split, good enough for on-screen karaoke."""
    w = re.sub(r"[^a-zA-Z']", "", word).lower()
    parts = re.findall(r"[^aeiouy]*[aeiouy]+(?:[^aeiouy]*$|[^aeiouy](?=[^aeiouy]))?", w) or [w]
    return [p for p in parts if p] or [w]


# give each note the word it falls in; split a word's syllables over its notes
for n in notes:
    n["word"] = None
for wi, w in enumerate(words):
    inside = [n for n in notes if w["t0"] - 0.08 <= n["t"] < w["t1"]]
    if not inside:
        continue
    syl = syllables(w["w"])
    for k, n in enumerate(inside):
        n["word"] = w["w"]
        n["word_index"] = wi
        n["syl"] = syl[min(k, len(syl) - 1)] if k < len(syl) else ""
json.dump({"notes": notes, "words": words}, open(out, "w"), indent=1)
print(f"{len(notes)} notes, {len(words)} words")
for n in notes:
    print(f"{n['t']:6.2f} {n['dur']:5.2f} {librosa.midi_to_note(n['midi']):>4}  {n.get('word') or ''} / {n.get('syl') or ''}")
