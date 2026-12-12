"""Marble part + audio for the proven-format test on the OFFICIAL Snowman clip
(Instagram library preview, first 30 s, user ear-checked it 2026-12-12).

The real recording plays; the marble hits every sung note (from vocal_notes.py
on the Demucs vocal stem) and each hit adds a soft bell on that note.
Writes <out>/melody.mid (one note per hit, what Marble Studio plays) and
<out>/melody.wav (the clip + bells; Marble Studio imports it aligned because it
shares the MIDI's name and folder).

    python3 marble/official_hits.py <notes.json> <clip> <out_dir>
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import mido
import numpy as np

notes_path, clip, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
MERGE_GAP = 0.13
RATE = 48000
notes = json.load(open(notes_path))["notes"]
hits = []
for n in notes:
    if hits and n["t"] - hits[-1]["t"] < MERGE_GAP:
        continue
    hits.append(n)

# MIDI: one short note per hit at its sung pitch (in the bell register)
TICKS, BPM = 480, 120                      # 1 beat = 0.5 s; times are what matter
tr = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(BPM), time=0),
                     mido.Message("program_change", program=10, time=0)])
now = 0
events = []
for h in hits:
    m = int(round(h["midi"]))
    while m < 72:
        m += 12
    a = round(h["t"] / 0.5 * TICKS)
    events += [(a, "note_on", m), (a + TICKS // 4, "note_off", m)]
for tick, kind, m in sorted(events):
    tr.append(mido.Message(kind, note=m, velocity=100 if kind == "note_on" else 0, time=tick - now))
    now = tick
mid = mido.MidiFile(ticks_per_beat=TICKS)
mid.tracks.append(tr)
mid.save(out / "melody.mid")

# audio: the real clip + quiet bells on every hit
raw = out / "clip.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-ar", str(RATE), "-ac", "2", str(raw)], check=True)
with wave.open(str(raw)) as w:
    song = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).astype(np.float32) / 32768
t = np.arange(int(0.9 * RATE)) / RATE
bells = np.zeros(len(song), np.float32)
for h in hits:
    m = h["midi"]
    while m < 72:
        m += 12
    f = 440 * 2 ** ((m - 69) / 12)
    tone = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in ((1, 1, 0.5), (2, 0.3, 0.25), (4.07, 0.08, 0.12)))
    tone *= np.minimum(1, t / 0.003)
    i = int(h["t"] * RATE)
    bells[i:i + len(tone)] += tone[: max(0, len(bells) - i)]
bells *= 0.15 / max(1e-6, np.abs(bells).max())
mix = song + bells[:, None]
mix *= 0.95 / np.abs(mix).max()
with wave.open(str(out / "mix.wav"), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / "mix.wav"), "-af", "loudnorm=I=-14:TP=-1.5",
                "-ar", str(RATE), str(out / "melody.wav")], check=True)
raw.unlink()
(out / "mix.wav").unlink()
print(f"{len(hits)} hits from {len(notes)} notes, first {hits[0]['t']:.2f} s, last {hits[-1]['t']:.2f} s")
