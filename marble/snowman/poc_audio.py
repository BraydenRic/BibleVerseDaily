"""Audio + hit list for the 10 s "marble on the same street" proof of concept.

Section: Snowman chorus, Hooktheory beats 6-43 (beat = eighth note in 6/8,
dotted quarter = 70 bpm, so one eighth = 60 / 210 s). The marble hits every
melody note; the last (long) note is the landing at the goal house.
Instruments (General MIDI, rendered by fluidsynth + FluidR3_GM):
music box melody (dreamy / nostalgic), soft piano broken chords, string pad.

    python3 marble/snowman/poc_audio.py
writes poc.mid, poc.wav, hits.json next to this file.
"""
import json
import subprocess
from pathlib import Path

import mido

HERE = Path(__file__).parent
SPEC = json.load(open(HERE / "hooktheory.json"))
EIGHTH = 60.0 / 210.0
TICKS = 480                      # per eighth note here
FIRST, LAST = 6, 43
TONIC = 61                       # Db4
DEG = {"1": 0, "2": 2, "3": 4, "4": 5, "5": 7, "6": 9, "7": 11, "#5": 8}
# chords of this stretch (root pitch class above Db, quality), each 6 eighths from its beat
CHORDS = [(7, 4 + 0, "maj"),     # beat 7: V/vi = F major (F A C)
          (13, 9, "min"),        # vi = Bbm
          (19, 7, "maj"),        # V = Ab
          (25, 0, "maj"),        # I = Db
          (31, 4, "maj"),        # V/vi = F
          (37, 9, "min"),        # vi = Bbm
          (43, 5, "maj7")]       # IV7 = Gbmaj7
QUAL = {"maj": [0, 4, 7], "min": [0, 3, 7], "maj7": [0, 4, 7, 11]}
SF2 = Path.home() / "sf2/x/usr/share/sounds/sf2/FluidR3_GM.sf2"
FLUID = Path.home() / "fsenv/bin/fluidsynth"


def ev(lst, ch, beat, dur, note, vel):
    a = round((beat - FIRST) * TICKS)
    lst.append((a, "note_on", ch, note, vel))
    lst.append((a + round(dur * TICKS) - 2, "note_off", ch, note, 0))


def track(name, program, ch, events):
    t = mido.MidiTrack([mido.MetaMessage("track_name", name=name, time=0),
                        mido.Message("program_change", channel=ch, program=program, time=0)])
    now = 0
    for tick, kind, c, note, vel in sorted(events, key=lambda e: (e[0], e[1] == "note_on")):
        t.append(mido.Message(kind, channel=c, note=note, velocity=vel, time=tick - now))
        now = tick
    return t


melody, piano, pad, hits = [], [], [], []
for sd, beat, octave, dur in SPEC["notes"]:
    if FIRST <= beat <= LAST:
        pitch = TONIC + 12 + DEG[sd] + 12 * octave          # music box an octave up: brighter
        ev(melody, 0, beat, max(dur, 1.5), pitch, 104)
        hits.append({"t": round((beat - FIRST) * EIGHTH, 4), "pitch": pitch, "beat": beat, "dur": dur})
for start, root, qual in CHORDS:
    base = TONIC - 12 + root                                  # around Db3
    notes = [base + i for i in QUAL[qual]]
    for i in range(6):                                        # broken chord on eighths: 1 5 3 5 8 5
        if start + i > LAST + 2:
            break
        pick = [notes[0], notes[2], notes[1], notes[2], notes[0] + 12, notes[2]][i]
        ev(piano, 1, start + i, 1.0, pick, 58)
    for n in notes:
        ev(pad, 2, start, 6.0, n + 12, 42)

mid = mido.MidiFile(ticks_per_beat=TICKS)
tempo = 60_000_000 // 210                                     # microseconds per eighth note
mid.tracks.append(mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=tempo, time=0)]))
mid.tracks.append(track("Music box", 10, 0, melody))
mid.tracks.append(track("Piano", 0, 1, piano))
mid.tracks.append(track("Strings", 48, 2, pad))
mid.save(HERE / "poc.mid")
json.dump({"eighth": EIGHTH, "hits": hits}, open(HERE / "hits.json", "w"), indent=1)
raw = HERE / "poc_raw.wav"
subprocess.run([str(FLUID), "-ni", "-g", "0.8", "-r", "48000", "-F", str(raw), str(SF2), str(HERE / "poc.mid")],
               check=True, capture_output=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000",
                str(HERE / "poc.wav")], check=True)
raw.unlink()
print(f"{len(hits)} hits, last at {hits[-1]['t']:.2f} s; poc.wav written")
