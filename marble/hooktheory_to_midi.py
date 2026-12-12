"""Turn a Hooktheory TheoryTab melody (scale degree, beat, octave, duration)
into a one-track MIDI file for the marble add-on.

Why: Marble Studio needs a MIDI melody; most pop songs have no free MIDI, but
TheoryTab's public song data has the melody note by note. Usage:
    python3 marble/hooktheory_to_midi.py marble/<song>/notes.json marble/<song>/melody.mid
"""
import json
import sys

import mido

# semitone offsets of the major scale degrees 1..7 from the tonic
MAJOR = {"1": 0, "2": 2, "3": 4, "4": 5, "5": 7, "6": 9, "7": 11}
TONIC_MIDI = {"C": 60, "Db": 61, "D": 62, "Eb": 63, "E": 64, "F": 65, "Gb": 66,
              "G": 67, "Ab": 68, "A": 69, "Bb": 70, "B": 71}
TICKS = 480


def main(src, dst):
    spec = json.load(open(src))
    tonic = TONIC_MIDI[spec["key"].split()[0]]
    events = []
    for sd, beat, octave, duration in spec["notes"]:
        pitch = tonic + MAJOR[sd] + 12 * octave
        start = round((beat - 1) * TICKS)
        events.append((start, 1, pitch))                      # note_on
        events.append((start + round(duration * TICKS) - 1, 0, pitch))  # note_off just before the next note
    events.sort()
    track = mido.MidiTrack()
    track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(spec["bpm"]), time=0))
    track.append(mido.MetaMessage("time_signature", numerator=4, denominator=4, time=0))
    now = 0
    for tick, on, pitch in events:
        msg = "note_on" if on else "note_off"
        track.append(mido.Message(msg, note=pitch, velocity=96 if on else 0, time=tick - now))
        now = tick
    out = mido.MidiFile(ticks_per_beat=TICKS)
    out.tracks.append(track)
    out.save(dst)
    print(f"{dst}: {len(spec['notes'])} notes, {out.length:.2f} s")


if __name__ == "__main__":
    main(*sys.argv[1:3])
